"""Verify the XML export, component references and footprint assignments."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import pcbnew
from reference_designators import R32_TO_R33


ROOT = Path(__file__).resolve().parents[2]


def export_xml(schematic, output, legacy=False):
    run = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                          "-o", str(output), str(schematic)], capture_output=True, text=True, check=True)
    diagnostics = (run.stdout + run.stderr).strip()
    if diagnostics and not (legacy and diagnostics ==
                            "Warning: schematic has annotation errors, please use the schematic editor to fix them"):
        raise ValueError(f"Unexpected XML export message: {diagnostics}")
    return ET.parse(output).getroot()


def annotations(root, aliases):
    parts = {}
    for component in root.findall("components/comp"):
        ref = component.attrib["ref"]
        ref = aliases.get(ref, ref)
        if ref in parts:
            raise ValueError(f"Duplicate reference {ref}")
        parts[ref] = (component.findtext("tstamps"), component.findtext("value"),
                      component.findtext("footprint"), component.find("libsource").attrib["part"])
    nets = {}
    for net in root.findall("nets/net"):
        name = net.attrib["name"]
        for old, new in aliases.items():
            name = name.replace(f"unconnected-({old}-", f"unconnected-({new}-")
        nodes = []
        for node in net.findall("node"):
            attrs = dict(node.attrib)
            attrs["ref"] = aliases.get(attrs["ref"], attrs["ref"])
            nodes.append(tuple(sorted(attrs.items())))
        if name in nets:
            raise ValueError(f"Duplicate net {name}")
        nets[name] = (net.get("class"), sorted(nodes))
    return parts, nets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hardware", type=Path, default=ROOT / "Hardware")
    parser.add_argument("--baseline", type=Path, help="Prior schematic for a pin-by-pin comparison")
    parser.add_argument("--output", type=Path, help="Save the verified XML with a portable source path")
    args = parser.parse_args()
    sch = (args.hardware / "Pistorm4000.kicad_sch").resolve()
    board = pcbnew.LoadBoard(str(sch.with_suffix(".kicad_pcb")))
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "current.xml"
        xml = export_xml(sch, path)
        parts, nets = annotations(xml, {})
        footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
        if set(footprints) != set(parts) or set(parts).intersection(R32_TO_R33):
            raise ValueError("PCB and schematic reference lists differ or contain R32 designators")
        if not set(R32_TO_R33.values()) <= set(parts):
            raise ValueError("Missing new reference designator")
        full_paths = {c.attrib["ref"]: c.find("sheetpath").attrib["tstamps"].rstrip("/") + "/" + c.findtext("tstamps")
                      for c in xml.findall("components/comp")}
        for ref, (_, value, footprint, _) in parts.items():
            fp = footprints[ref]
            if fp.GetPath().AsString() != full_paths[ref]:
                raise ValueError(f"{ref} does not link to its schematic symbol instance")
            if (fp.GetValue(), fp.GetFPIDAsString()) != (value, footprint):
                raise ValueError(f"Value or footprint differs at {ref}")
        if args.baseline:
            old = export_xml(args.baseline.resolve(), Path(work) / "previous.xml", legacy=True)
            if annotations(old, R32_TO_R33) != (parts, nets):
                raise ValueError("Reference mapping changed component identity, pad assignment or connectivity")
        if args.output:
            content = path.read_text()
            source = xml.find("design/source")
            field = f"<source>{source.text}</source>"
            if content.count(field) != 1 or Path(source.text).name != sch.name:
                raise ValueError("Unexpected XML source metadata")
            args.output.write_text(content.replace(field, f"<source>Hardware/{sch.name}</source>"))
    print(f"XML export: no diagnostics; {len(parts)} unique component references; {len(nets)} nets; "
          f"{sum(len(nodes) for _, nodes in nets.values())} pin assignments.")
    if args.baseline:
        print("Compared both schematics: component identities and net assignments match.")


if __name__ == "__main__":
    main()
