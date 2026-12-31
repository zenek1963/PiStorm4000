"""Verify the single-pad KEL lines and the CPLD diagnostic output on the PCB."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew
from reference_designators import R32_TO_R33


ROOT = Path(__file__).resolve().parents[2]
KEL_SIGNALS = {
    13: "EXT90", 16: "_RAMSLOT", 31: "_EMUL", 55: "_WAIT", 66: "_SCSI", 100: "_ECS",
    104: "_DBEN", 110: "_FPURST", 112: "EXTCPU", 113: "_EBCLR", 116: "_IPEND",
    126: "CLK90_EXP", 134: "_FPUCS", 136: "_OCS", 147: "_CBR", 159: "_BG30",
}
EXPECTED = {"P4000_KEL_" + suffix: ("J400", str(pin), "passive") for pin, suffix in KEL_SIGNALS.items()}
EXPECTED["P4_CPLD_FAULT"] = ("U20", "36", "output")
EXPECTED["unconnected-(J3-12V_NC-Pad4)"] = ("J3", "4", "passive")


def read_nets(schematic, xml_path):
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(xml_path), str(schematic)], check=True)
    nets = {}
    for net in ET.parse(xml_path).findall("./nets/net"):
        name = net.attrib["name"]
        if name in nets:
            raise ValueError(f"Duplicate net name {name}")
        nets[name] = {node.attrib["ref"] + "." + node.attrib["pin"]: dict(node.attrib) for node in net}
    return nets


def check_pins(nets, board):
    pads = defaultdict(list)
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            pads[pad.GetNetname()].append((footprint.GetReference(), pad.GetNumber()))
    routed = {item.GetNetname() for item in board.GetTracks()}
    zoned = {zone.GetNetname() for zone in board.Zones() if not zone.GetIsRuleArea()}
    rows = []
    for name, (ref, pin, pin_type) in EXPECTED.items():
        key = f"{ref}.{pin}"
        if set(nets.get(name, {})) != {key} or pads[name] != [(ref, pin)]:
            raise ValueError(f"{name} must have exactly one endpoint, {key}, in schematic and PCB")
        node = nets[name][key]
        if node["pintype"] != pin_type + "+no_connect":
            raise ValueError(f"Missing explicit no-connect on {key}")
        if name in routed or name in zoned:
            raise ValueError(f"Found a track, via or assigned copper zone on {name}")
        rows.append((ref, pin, name, pin_type, node["pintype"], 1, 0, 0))
    return rows


def compare_baseline(current, baseline):
    normalized = {}
    for net, nodes in baseline.items():
        for old, new in R32_TO_R33.items():
            net = net.replace(f"unconnected-({old}-", f"unconnected-({new}-")
        renamed_nodes = {}
        for node in nodes.values():
            node = dict(node)
            node["ref"] = R32_TO_R33.get(node["ref"], node["ref"])
            renamed_nodes[node["ref"] + "." + node["pin"]] = node
        normalized[net] = renamed_nodes
    if normalized != current:
        raise ValueError("Schematic pin types or assignments changed beyond the four reference designators")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hardware", type=Path, default=ROOT / "Hardware")
    parser.add_argument("--baseline", type=Path, help="Prior schematic for full netlist comparison")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        xml = Path(work) / "netlist.xml"
        nets = read_nets(args.hardware / "Pistorm4000.kicad_sch", xml)
        rows = check_pins(nets, pcbnew.LoadBoard(str(args.hardware / "Pistorm4000.kicad_pcb")))
        if args.baseline:
            compare_baseline(nets, read_nets(args.baseline, xml))
            print(f"Baseline and current net names and pin assignments match across {len(nets)} schematic nets.")
    if args.csv:
        with args.csv.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Element", "Pin", "Sygnal", "Typ_pinu", "Oznaczenie_schematu",
                             "Pady_w_sieci", "Sciezki_i_przelotki", "Strefy_miedzi"))
            writer.writerows(rows)
    print(f"{len(rows)} named single-pad nets have explicit no-connect markers, no tracks, vias or zones.")


if __name__ == "__main__":
    main()
