#!/usr/bin/env python3
"""Build in a fresh directory and retain only results produced by that invocation."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
import re
import shlex
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
PROJECT = "p4000_v198"
CPLD = PROJECT + "_cpld"
ISE_PART = "xc95144xl-10-tq100"
FPGA_PART = "T8Q144C4"
FPGA_CONFIGURATION = "T8Q144-passive-x1"


def external_timing_status(design):
    module_path = design / "tools/v208/firmware/timing_contract.py"
    spec = importlib.util.spec_from_file_location("p4000_timing_contract", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.status(design)


def fpga_inputs(design):
    """Identify the exact Efinity project, periphery and transitive source inputs.

    A receipt describes bytes consumed in the frozen run, not just whatever
    happened to be in the live project when compilation finished.
    """
    design = design.resolve()
    project = design / "rtl/board_v198"
    manifest = design / "evidence/v198/firmware/PIN_MANIFEST.json"
    board = json.loads(manifest.read_text())
    xml = project / (PROJECT + ".xml")
    tree = ET.parse(xml)
    ns = {"e": "http://www.efinixinc.com/enf_proj"}
    root = tree.getroot()
    def one(path, attribute):
        matches = root.findall(path, ns)
        if len(matches) != 1 or attribute not in matches[0].attrib:
            raise ValueError("Missing or ambiguous Efinity project field: " + path)
        return matches[0].get(attribute)
    if (root.get("name") != PROJECT or board["fpga_part"] != FPGA_PART or
        one("e:device_info/e:family", "name") != "Trion" or
        one("e:device_info/e:device", "name") != "T8Q144" or
        one("e:device_info/e:timing_model", "name") != "C4" or
        one("e:design_info/e:top_module", "name") != "p4000_v198_fpga_top"):
        raise ValueError("Efinity project target differs from the board contract")
    parameters = root.findall("e:bitstream_generation/e:param", ns)
    params = {item.get("name"): item.get("value") for item in parameters}
    if (len(params) != len(parameters) or any(params.get(k) != v for k, v in
        {"mode": "passive", "width": "1", "generate_bit": "on", "generate_hex": "on"}.items())):
        raise ValueError("Efinity configuration mode is not passive SPI x1 with BIT/HEX output")
    sources = [xml, manifest, design / "tools/v198/firmware/generate_efinity_periphery.py",
               design / "tools/v198/firmware/build_vendor.py",
               design / "tools/v208/firmware/timing_contract.py"]
    timing = external_timing_status(design)
    contract_path = design / timing["path"]
    if contract_path.is_file():
        sources.append(contract_path)
        contract = json.loads(contract_path.read_text())
        sources += [design / relative for relative in contract["design_input_sha256"]]
    declared = []
    for tag in ("design_file", "sdc_file"):
        entries = root.findall(".//e:" + tag, ns)
        if not entries:
            raise ValueError("Empty Efinity " + tag + " declaration")
        for item in entries:
            source = (project / item.attrib["name"]).resolve()
            source.relative_to((design / "rtl").resolve())
            if not source.is_file():
                raise ValueError("Missing Efinity input: " + str(source))
            declared.append(source)
    if len(declared) != len(set(declared)):
        raise ValueError("Repeated Efinity source declaration")
    sources += declared
    pending = declared[:]
    visited = {p.resolve() for p in sources}
    while pending:
        owner = pending.pop()
        if owner.suffix.lower() in (".v", ".vh"):
            directives = re.findall(r'^\s*`include\s+(.+?)\s*$', owner.read_text(), re.M)
            for directive in directives:
                match = re.fullmatch(r'"([^"\n]+)"(?:\s*//.*)?', directive)
                if not match:
                    raise ValueError("Unresolved Efinity include in " + str(owner))
                candidates = {(folder / match[1]).resolve() for folder in (owner.parent, project)}
                present = [p for p in candidates if p.is_file()]
                if len(present) != 1:
                    raise ValueError("Missing or ambiguous Efinity include: " + match[1])
                child = present[0]
                child.relative_to((design / "rtl").resolve())
                if child not in visited:
                    visited.add(child); sources.append(child); pending.append(child)
        elif owner.suffix.lower() in (".sdc", ".tcl"):
            # This board uses a self-contained SDC. A Tcl source/exec/read
            # dependency needs an explicit closure implementation first.
            uncommented = "\n".join(line for line in owner.read_text().splitlines()
                                     if not line.lstrip().startswith("#"))
            if re.search(r'(?:^|[;\n\[])\s*(?:source|exec|open|read_sdc)\b', uncommented):
                raise ValueError("External Tcl/SDC dependency is not frozen: " + str(owner))
    return board["pcb_sha256"], {p.resolve().relative_to(design).as_posix():
                                sha256(p.read_bytes()).hexdigest() for p in sources}


def fpga_evidence(run_dir):
    project = run_dir / "rtl/board_v198"
    paths = [project / (PROJECT + ".peri.xml"), project / "periphery_generation_result.json"]
    require_outputs(paths)
    paths += [run_dir / (name + ".log") for name in ("periphery", "compile", "export_spi_binary")]
    return {p.relative_to(run_dir).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def verify_fpga_result(design, run_dir, pcb=None):
    """Validate an Efinity run before its raw SPI bytes enter a boot bundle."""
    receipt = json.loads((run_dir / "implementation.json").read_text())
    board_sha, current = fpga_inputs(design)
    if (receipt.get("target") != "fpga" or receipt.get("part") != FPGA_PART or
        receipt.get("configuration") != FPGA_CONFIGURATION or
        receipt.get("pcb_sha256") != board_sha or receipt.get("fpga_input_sha256") != current):
        raise ValueError("Efinity result differs from this PCB/logic revision")
    if pcb is not None and board_sha != sha256(pcb.read_bytes()).hexdigest():
        raise ValueError("Efinity result does not belong to this native PCB")
    frozen_sha, frozen = fpga_inputs(run_dir)
    if (frozen_sha, frozen) != (board_sha, current):
        raise ValueError("Stored Efinity input snapshot changed")
    project = run_dir / "rtl/board_v198"
    out = project / "outflow"
    expected = [out / (PROJECT + ext) for ext in (".bit", ".hex", ".bin", ".timing.rpt", ".place.rpt")]
    expected.append(project / (PROJECT + ".peri.xml"))
    if receipt.get("implementation_outputs_sha256") != require_outputs(expected):
        raise ValueError("Missing or modified Efinity programming or timing artifact")
    if receipt.get("efinity_evidence_sha256") != fpga_evidence(run_dir):
        raise ValueError("Missing or modified Efinity stage evidence")
    periphery = json.loads((project / "periphery_generation_result.json").read_text())
    if (periphery.get("result") != "VENDOR_PERIPHERY_CHECK_PASS" or
        periphery.get("source_pcb_sha256") != board_sha):
        raise ValueError("Efinity periphery belongs to a different board or did not pass")
    return {"part": FPGA_PART, "source_pcb_sha256": board_sha,
            "raw_spi_binary": str(out / (PROJECT + ".bin")),
            "review_timing_report": str(out / (PROJECT + ".timing.rpt")),
            "native_pcb_checked": pcb is not None, "timing_closure_reviewed": False,
            "board_programmed": False, "external_timing": external_timing_status(design),
            "production_release_eligible": False}


def tool_paths(target):
    names = ["efx_run.py"] if target == "fpga" else ["xst", "ngdbuild", "cpldfit", "taengine", "hprep6"]
    result = {name: shutil.which(name) for name in names}
    if target == "fpga":
        home = os.getenv("EFINITY_HOME")
        if home and not result["efx_run.py"]:
            script = Path(home) / "scripts" / "efx_run.py"
            if script.is_file():
                result["efx_run.py"] = str(script)
        if not os.getenv("EFXPT_HOME"):
            raise SystemExit("BLOCKED: initialize Efinity; EFXPT_HOME is unset")
    missing = [k for k, v in result.items() if not v]
    if missing:
        raise SystemExit("BLOCKED: missing implementation tools: " + ", ".join(missing))
    return result


def require_outputs(paths):
    absent = [str(p) for p in paths if not p.is_file() or p.stat().st_size == 0]
    if absent:
        raise RuntimeError("Expected vendor output absent or empty: " + ", ".join(absent))
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in paths}


def cpld_inputs(rtl_root, manifest):
    """Hash the exact source snapshot consumed by the project and check its fitted pin contract."""
    project = rtl_root / "board_v198"
    prj = project / (CPLD + ".prj")
    xst = project / (CPLD + ".xst")
    ucf = project / (CPLD + ".ucf")
    sources = [prj, xst, ucf]
    for line in prj.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith(("#", "--")):
            continue
        fields = shlex.split(line)
        if len(fields) != 3 or fields[0].lower() not in ("verilog", "vhdl"):
            raise ValueError("Unexpected ISE project declaration: "+line)
        source = (project / fields[2]).resolve()
        source.relative_to(rtl_root.resolve())
        sources.append(source)
    if (len(sources)<=3 or len(sources)!=len(set(sources)) or
        not re.search(r"^-ifn\s+"+re.escape(prj.name)+r"\s*$",xst.read_text(),re.M) or
        not re.search(r"^-p\s+"+re.escape(ISE_PART)+r"\s*$",xst.read_text(),re.M)):
        raise ValueError("ISE source list, selected device or XST input project differs")
    # Include local Verilog headers transitively. A macro or ambiguous include is
    # insufficient to identify the source bytes consumed by XST.
    pending = [p for p in sources if p.suffix.lower() in (".v",".vh")]
    visited = {p.resolve() for p in sources}
    while pending:
        owner = pending.pop()
        for directive in re.findall(r'^\s*`include\s+(.+?)\s*$', owner.read_text(), re.M):
            match = re.fullmatch(r'"([^"]+)"(?:\s*//.*)?', directive)
            if not match: raise ValueError("Unresolved ISE include in "+str(owner))
            paths = {(directory/match[1]).resolve() for directory in (owner.parent,project)}
            present = [p for p in paths if p.is_file()]
            if len(present)!=1: raise ValueError("Missing or ambiguous ISE include: "+match[1])
            child=present[0]
            child.relative_to(rtl_root.resolve())
            if child not in visited:
                visited.add(child);sources.append(child);pending.append(child)
    board = json.loads(manifest.read_text())
    pairs = re.findall(r'^\s*NET\s+"([^"]+)"\s+LOC\s*=\s*"P(\d+)"\s*;', ucf.read_text(), re.M | re.I)
    expected = [(r["port"], str(r["pin"])) for r in board["rows"] if r["ref"]=="U20"]
    if (not expected or sorted(pairs)!=sorted(expected) or len(set(pin for _,pin in pairs))!=len(pairs) or
        board["cpld_part"]!="XC95144XL-10TQG100C"):
        raise ValueError("CPLD UCF pad or part disagrees with the board pin manifest")
    result = {"rtl/"+p.resolve().relative_to(rtl_root.resolve()).as_posix():sha256(p.read_bytes()).hexdigest() for p in sources}
    result["evidence/v198/firmware/PIN_MANIFEST.json"] = sha256(manifest.read_bytes()).hexdigest()
    return board["pcb_sha256"], result


def cpld_evidence(run_dir):
    project=run_dir/"rtl/board_v198"
    paths=[run_dir/"xst.syr", project/(CPLD+".ngc"), project/(CPLD+".ngd")]
    paths.extend(run_dir/(name+".log") for name in ("xst","ngdbuild","cpldfit","taengine","hprep6"))
    # Some successful commands are silent. The netlists and synthesis report
    # must contain data; command logs must exist and remain byte-identical.
    require_outputs(paths[:3])
    return {p.relative_to(run_dir).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}


def verify_cpld_result(design, run_dir, pcb):
    """Resolve only artifacts associated with these live sources, UCF and native PCB."""
    receipt = json.loads((run_dir/"implementation.json").read_text())
    manifest = design/"evidence/v198/firmware/PIN_MANIFEST.json"
    board_sha, current = cpld_inputs(design/"rtl", manifest)
    if (board_sha!=sha256(pcb.read_bytes()).hexdigest() or receipt.get("target")!="cpld" or
        receipt.get("part")!=ISE_PART or receipt.get("pcb_sha256")!=board_sha or
        receipt.get("cpld_input_sha256")!=current):
        raise ValueError("The ISE result does not belong to this PCB and CPLD source revision")
    # Cross-check the retained implementation inputs too, independent of the current source tree.
    frozen_sha, frozen = cpld_inputs(run_dir/"rtl", run_dir/"PIN_MANIFEST.json")
    if frozen_sha!=board_sha or frozen!=current:
        raise ValueError("Stored ISE input snapshot changed")
    project=run_dir/"rtl/board_v198"
    outputs=require_outputs([project/(CPLD+ext) for ext in (".vm6", ".tim", ".jed")])
    if receipt.get("implementation_outputs_sha256")!=outputs:
        raise ValueError("Missing or modified ISE programming or timing artifact")
    if receipt.get("ise_evidence_sha256")!=cpld_evidence(run_dir):
        raise ValueError("Missing or modified ISE stage evidence")
    return {"part":ISE_PART,"source_pcb_sha256":board_sha,"jedec":str(project/(CPLD+".jed")),
            "review_timing_report":str(project/(CPLD+".tim")),
            "timing_closure_reviewed":False,"board_programmed":False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["fpga", "cpld"])
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/v198/firmware/vendor_build")
    parser.add_argument("--require-timing-closure", action="store_true",
                        help="Refuse a release-qualified build unless external timing is complete")
    args = parser.parse_args()
    timing = external_timing_status(ROOT)
    if args.require_timing_closure and not timing["complete"]:
        raise SystemExit("BLOCKED: " + timing["reason"] + "; engineering implementation is not production timing sign-off")
    tools = tool_paths(args.target)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=args.target + "-", dir=output))
    # Copy only source inputs. Old ngd/vm6/jed, outflow and partial vendor
    # files in a project's rtl directory must not satisfy a new implementation.
    for ext in ("*.v", "*.vh", "*.vhd", "*.xml", "*.sdc", "*.prj", "*.xst", "*.ucf"):
        for src in (ROOT / "rtl").rglob(ext):
            parts = src.relative_to(ROOT / "rtl").parts
            if "outflow" in parts or "work_syn" in parts or src.name.endswith(".peri.xml"):
                continue
            dst = run_dir / "rtl" / src.relative_to(ROOT / "rtl")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    project = run_dir / "rtl/board_v198"

    def run(name, cmd):
        with (run_dir / (name + ".log")).open("w") as log:
            subprocess.run([str(x) for x in cmd], cwd=project, check=True, stdout=log, stderr=subprocess.STDOUT)

    fpga_input_hashes = {}
    if args.target == "fpga":
        board_sha, fpga_input_hashes = fpga_inputs(ROOT)
        for relative in fpga_input_hashes:
            destination = run_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        if fpga_inputs(run_dir) != (board_sha, fpga_input_hashes):
            raise RuntimeError("Efinity inputs changed while freezing the build snapshot")
        # The frozen generator resolves ROOT to run_dir and therefore reads the
        # same frozen manifest as the source receipt and the final verifier.
        run("periphery", [sys.executable, run_dir / "tools/v198/firmware/generate_efinity_periphery.py",
                          "--output", project])
        run("compile", [sys.executable, tools["efx_run.py"], PROJECT + ".xml", "--flow", "compile"])
        out = project / "outflow"
        exporter = Path(os.environ.get("EFINITY_HOME",""))/"pgm/bin/efx_pgm/export_bitstream.py"
        if not exporter.is_file():
            raise RuntimeError("Official Efinity passive HEX to raw BIN exporter is unavailable")
        run("export_spi_binary",[sys.executable,exporter.resolve(),"hex_to_bin",out/(PROJECT+".hex"),out/(PROJECT+".bin")])
        expected = [out / (PROJECT + ext) for ext in (".bit", ".hex", ".bin", ".timing.rpt", ".place.rpt")]
        expected.append(project / (PROJECT + ".peri.xml"))
    else:
        cpld_manifest = run_dir / "PIN_MANIFEST.json"
        shutil.copyfile(ROOT / "evidence/v198/firmware/PIN_MANIFEST.json", cpld_manifest)
        board_sha, ise_inputs = cpld_inputs(run_dir / "rtl", cpld_manifest)
        run("xst", [tools["xst"], "-ifn", CPLD + ".xst", "-ofn", str(run_dir / "xst.syr")])
        run("ngdbuild", [tools["ngdbuild"], "-uc", CPLD + ".ucf", "-p", ISE_PART, CPLD + ".ngc", CPLD + ".ngd"])
        run("cpldfit", [tools["cpldfit"], CPLD + ".ngd", "-p", ISE_PART, "-loc", "on", "-optimize", "speed",
                        "-unused", "float", "-terminate", "float"])
        run("taengine", [tools["taengine"], "-f", CPLD + ".vm6", "-detail", "-iopath", "-l", CPLD + ".tim"])
        run("hprep6", [tools["hprep6"], "-i", CPLD + ".vm6", "-n", "198"])
        expected = [project / (CPLD + ext) for ext in (".vm6", ".tim", ".jed")]
    files = require_outputs(expected)
    receipt = {"target": args.target, "implementation_outputs_sha256": files,
               "timing_closure_reviewed": False, "board_programmed": False,
               "external_timing": timing, "production_release_eligible": False}
    if external_timing_status(ROOT) != timing:
        raise RuntimeError("External timing contract changed during implementation")
    if args.target == "fpga":
        if (fpga_inputs(ROOT) != (board_sha, fpga_input_hashes) or
            fpga_inputs(run_dir) != (board_sha, fpga_input_hashes)):
            raise RuntimeError("Efinity source tree changed during implementation")
        receipt.update(part=FPGA_PART, configuration=FPGA_CONFIGURATION, pcb_sha256=board_sha,
                       fpga_input_sha256=fpga_input_hashes,
                       efinity_evidence_sha256=fpga_evidence(run_dir),
                       build_driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                       efinity_entrypoint_sha256={name: sha256(Path(path).read_bytes()).hexdigest()
                           for name, path in {**tools, "export_bitstream.py": exporter}.items()})
    else:
        live_sha, live_inputs = cpld_inputs(ROOT / "rtl", ROOT / "evidence/v198/firmware/PIN_MANIFEST.json")
        if (live_sha, live_inputs) != (board_sha, ise_inputs):
            raise RuntimeError("ISE source tree changed during implementation; result not attributed to current PCB")
        receipt.update(part=ISE_PART, pcb_sha256=board_sha, cpld_input_sha256=ise_inputs,
                       ise_evidence_sha256=cpld_evidence(run_dir),
                       build_driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                       ise_tool_sha256={name:sha256(Path(path).read_bytes()).hexdigest()
                                        for name,path in tools.items()})
    (run_dir / "implementation.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Implementation artifacts and timing report created in", run_dir)


if __name__ == "__main__":
    main()
