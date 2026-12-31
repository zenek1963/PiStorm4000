"""Validate footprint-to-symbol links using the complete instance paths exported by KiCad."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import tempfile
from uuid import UUID

import pcbnew
from check_reference_designators import ROOT, export_xml


def read_links(xml, pcb_path):
    board = pcbnew.LoadBoard(str(pcb_path))
    parts = {}
    paths = set()
    for comp in xml.findall("components/comp"):
        ref = comp.attrib["ref"]
        stamp = str(UUID(comp.findtext("tstamps")))
        sheet = comp.find("sheetpath").attrib["tstamps"]
        path = sheet.rstrip("/") + "/" + stamp
        if ref in parts or path in paths:
            raise ValueError(f"Ambiguous schematic reference or instance path at {ref}")
        paths.add(path)
        parts[ref] = (path, comp.findtext("value"), comp.findtext("footprint"))

    nets = defaultdict(dict)
    for net in xml.findall("nets/net"):
        for node in net.findall("node"):
            ref, pin = node.attrib["ref"], node.attrib["pin"]
            if ref not in parts or pin in nets[ref]:
                raise ValueError(f"Unexpected or duplicate netlist pin {ref}.{pin}")
            nets[ref][pin] = net.attrib["name"]

    links = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in parts or ref in links:
            raise ValueError(f"Unknown or duplicate PCB reference {ref}")
        expected, value, package = parts[ref]
        if (fp.GetValue(), fp.GetFPIDAsString()) != (value, package):
            raise ValueError(f"Value or library footprint differs at {ref}")
        pads = defaultdict(set)
        for pad in fp.Pads():
            number, net = pad.GetNumber(), pad.GetNetname()
            if number:
                pads[number].add(net)
            elif net:
                raise ValueError(f"Unnumbered pad on electrical net {net} at {ref}")
        if pads != {pin: {net} for pin, net in nets[ref].items()}:
            raise ValueError(f"PCB and schematic pin-to-net maps differ at {ref}")
        target = board.FindFootprintByPath(pcbnew.KIID_PATH(expected))
        native_match = target is not None and target.m_Uuid == fp.m_Uuid
        links[ref] = (fp.m_Uuid.AsString(), fp.GetPath().AsString(), expected, native_match)
    if links.keys() != parts.keys() or len({v[0] for v in links.values()}) != len(links):
        raise ValueError("Schematic and PCB parts do not have a one-to-one mapping")
    return links


def path_status(actual, expected):
    if actual == expected:
        return "zgodne"
    if not actual:
        return "brak"
    if actual.split("/")[-1] == expected.split("/")[-1]:
        return "prefiks_arkusza"
    return "inny_uuid_symbolu"


def verify(links):
    failures = [ref for ref, (_, actual, expected, found) in links.items() if actual != expected or not found]
    if failures:
        raise ValueError(f"Full footprint/symbol path mismatch at {', '.join(sorted(failures))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hardware", type=Path, default=ROOT / "Hardware")
    parser.add_argument("--baseline", type=Path, help="Previous PCB with the same component references and circuit")
    parser.add_argument("--csv", type=Path, help="Record previous and current paths of every footprint")
    args = parser.parse_args()
    if args.csv and not args.baseline:
        parser.error("--csv requires --baseline")
    sch = (args.hardware / "Pistorm4000.kicad_sch").resolve()
    with tempfile.TemporaryDirectory() as work:
        xml = export_xml(sch, Path(work) / "links.xml")
        current = read_links(xml, sch.with_suffix(".kicad_pcb"))
        verify(current)
        if args.baseline:
            previous = read_links(xml, args.baseline)
            rows = []
            for ref in sorted(current):
                uid, actual, expected, found = current[ref]
                old_uid, old, target, old_found = previous[ref]
                if (old_uid, target) != (uid, expected):
                    raise ValueError(f"Footprint identity changed at {ref}")
                rows.append((ref, uid, old, actual, expected, int(old_found), int(found), path_status(old, expected)))
            if args.csv:
                with args.csv.open("w", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(("Element", "UUID_footprintu", "Sciezka_przed", "Sciezka_po",
                                     "Sciezka_z_netlisty", "Znaleziony_przed", "Znaleziony_po", "Stan_przed"))
                    writer.writerows(rows)
            print("Baseline path counts:", dict(Counter(r[-1] for r in rows)))
    print(f"{len(current)}/{len(current)} unique footprints match full symbol instance paths, values, library IDs and pin nets.")


if __name__ == "__main__":
    main()
