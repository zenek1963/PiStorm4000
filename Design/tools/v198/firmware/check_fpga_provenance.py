"""Test rejection of mixed Efinity builds with temporary non-programmable fixtures."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile

from build_vendor import (FPGA_CONFIGURATION, FPGA_PART, PROJECT, ROOT,
                          fpga_evidence, fpga_inputs, require_outputs, verify_fpga_result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=ROOT)
    parser.add_argument("--pcb", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    design = args.design.resolve()
    board_sha, inputs = fpga_inputs(design)
    if board_sha != sha256(args.pcb.read_bytes()).hexdigest():
        raise ValueError("Stale input manifest")
    spec = importlib.util.spec_from_file_location("cold_bundle_under_test", design / "host/boot_media/cold_bundle.py")
    boot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(boot)
    rejected = []
    with tempfile.TemporaryDirectory(prefix="p4000-nonprogrammable-verifier-") as temporary:
        root = Path(temporary)
        snapshot = root / "run"
        for relative in inputs:
            target = snapshot / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(design / relative, target)
        project = snapshot / "rtl/board_v198"
        out = project / "outflow"
        out.mkdir()
        # These bytes are intentionally not vendor images; this test proves
        # integrity and source attribution only, not bitstream validity.
        outputs = [out / (PROJECT + ext) for ext in (".bit", ".hex", ".bin", ".timing.rpt", ".place.rpt")]
        outputs.append(project / (PROJECT + ".peri.xml"))
        for path in outputs:
            path.write_bytes(b"NON-PROGRAMMABLE test fixture " + path.suffix.encode())
        periphery = project / "periphery_generation_result.json"
        periphery.write_text(json.dumps({"result": "VENDOR_PERIPHERY_CHECK_PASS", "source_pcb_sha256": board_sha,
                                        "bitstream_generated": False}))
        logs = [snapshot / (name + ".log") for name in ("periphery", "compile", "export_spi_binary")]
        for path in logs:
            path.write_bytes(b"synthetic verifier transcript, not a vendor invocation")
        receipt = snapshot / "implementation.json"
        data = dict(target="fpga", part=FPGA_PART, configuration=FPGA_CONFIGURATION,
                    pcb_sha256=board_sha, fpga_input_sha256=inputs,
                    implementation_outputs_sha256=require_outputs(outputs),
                    efinity_evidence_sha256=fpga_evidence(snapshot))
        receipt.write_text(json.dumps(data))
        verify_fpga_result(design, snapshot, args.pcb)
        assert boot.read_implementation(snapshot, design) == outputs[2].read_bytes()

        def must_reject(label):
            for checker in (lambda: verify_fpga_result(design, snapshot, args.pcb),
                            lambda: boot.read_implementation(snapshot, design)):
                try:
                    checker()
                except (ValueError, RuntimeError, FileNotFoundError, KeyError):
                    pass
                else:
                    raise AssertionError("Accepted modified Efinity result: " + label)
            rejected.append(label)

        for path in [*outputs, *logs, periphery,
                     snapshot / "evidence/v198/firmware/PIN_MANIFEST.json",
                     snapshot / "tools/v198/firmware/generate_efinity_periphery.py",
                     snapshot / "tools/v198/firmware/build_vendor.py",
                     project / (PROJECT + ".xml"),
                     project / (PROJECT + "_fpga_top.v"),
                     project / (PROJECT + "_internal.sdc")]:
            previous = path.read_bytes()
            path.write_bytes(previous + b"\n ")
            must_reject("changed " + path.relative_to(snapshot).as_posix())
            path.write_bytes(previous)
        for field in ("target", "part", "configuration", "pcb_sha256", "fpga_input_sha256",
                      "efinity_evidence_sha256", "implementation_outputs_sha256"):
            changed = dict(data)
            del changed[field]
            receipt.write_text(json.dumps(changed))
            must_reject("missing " + field)
            receipt.write_text(json.dumps(data))
        # A missing saved source cannot be replaced by the matching live one.
        source = project / (PROJECT + "_fpga_top.v")
        previous = source.read_bytes()
        source.unlink()
        must_reject("missing frozen RTL")
        source.write_bytes(previous)
        wrong = root / "different.kicad_pcb"
        wrong.write_bytes(b"another native board")
        try:
            verify_fpga_result(design, snapshot, wrong)
        except ValueError:
            rejected.append("different native PCB")
        else:
            raise AssertionError("Accepted another native PCB")

        # Exercise real include closure. Add an include only to a throwaway
        # project and show that its header contributes to the source identity.
        closure = root / "include-project"
        for relative in inputs:
            target = closure / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(design / relative, target)
        # This separate closure fixture intentionally edits its RTL. Remove
        # only its throwaway numerical budget, so that the next checks test
        # include resolution rather than the earlier stale-budget guard.
        closure_contract = closure / "evidence/v208/timing/TIMING_CONTRACT.json"
        if closure_contract.exists():
            closure_contract.unlink()
        top = closure / "rtl/board_v198" / (PROJECT + "_fpga_top.v")
        top.write_text('`include "fixture.vh"\n' + top.read_text())
        header = top.parent / "fixture.vh"
        header.write_text("`define FIXTURE_VALUE 1\n")
        _, first = fpga_inputs(closure)
        assert "rtl/board_v198/fixture.vh" in first
        header.write_text("`define FIXTURE_VALUE 2\n")
        assert fpga_inputs(closure)[1] != first
        rejected.append("transitive include edit changes source identity")
        header.unlink()
        try:
            fpga_inputs(closure)
        except ValueError:
            rejected.append("missing transitive include")
        else:
            raise AssertionError("Accepted missing include")
        header.write_text("`define FIXTURE_VALUE 1\n")
        target = closure / "rtl/board_v198" / (PROJECT + ".xml")
        target.write_text(target.read_text().replace('name="C4"', 'name="C3"'))
        try:
            fpga_inputs(closure)
        except ValueError:
            rejected.append("wrong FPGA speed grade")
        else:
            raise AssertionError("Accepted incompatible project target")
    result = dict(source_pcb_sha256=board_sha, source_file_count=len(inputs),
                  checks_passed=len(rejected), checks=rejected,
                  synthetic_positive_case_passed=True,
                  real_boot_bundle_verifier_exercised=True,
                  vendor_implementation_run=False, programming_image_created=False,
                  fixtures_removed=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(len(rejected), "Efinity integrity/closure checks passed; no vendor image generated")


if __name__ == "__main__":
    main()
