"""Verify every U1/U20 supply and ground pin against a physical source on the saved PCB."""

import argparse
import csv
from pathlib import Path

import pcbnew


ROOT = Path(__file__).resolve().parents[2]
# Efinix T8 pinout, T8Q144 worksheet. AMD DS056, TQ100 package.
PIN_GROUPS = {
    "U1": {
        "GND": [1, 5, 9, 37, 44, 50, 64, 94, 104, 108, 120, 121, 126, 127, 129, 133],
        "VCCIO": [12, 21, 23, 51, 52, 62, 63, 88, 91, 95, 122, 143],
        "VCC": [13, 22, 49, 57, 85, 96, 125, 128, 130],
        "VCCA": [2, 73, 107],
    },
    "U20": {
        "GND": [21, 31, 44, 62, 69, 75, 84, 100],
        "VCCINT": [5, 57, 98],
        "VCCIO": [26, 38, 51, 88],
    },
}
SOURCES = {
    "P32SRC_GND": ("J400.2",),
    "P32SRC_VCC": ("U12.1", "U12.2"),
    "P32SRC_VCC_1.2": ("U13.1", "U13.2"),
}
RAILS = {
    "GND": "P32SRC_GND",
    "VCCIO": "P32SRC_VCC",
    "VCCINT": "P32SRC_VCC",
    "VCC": "P32SRC_VCC_1.2",
    "VCCA": "P32SRC_VCC_1.2",
}


def measure(path):
    board = pcbnew.LoadBoard(str(path))
    con = board.GetConnectivity()
    con.RecalculateRatsnest()
    pads = {f"{foot.GetReference()}.{pad.GetNumber()}": pad
            for foot in board.GetFootprints() for pad in foot.Pads() if pad.GetNumber()}
    groups = {}
    for net, refs in SOURCES.items():
        anchor = pads[refs[0]]
        connected = {item.m_Uuid.AsString() for item in con.GetConnectedItems(anchor)}
        connected.add(anchor.m_Uuid.AsString())
        if not all(pads[r].GetNetname() == net and pads[r].m_Uuid.AsString() in connected for r in refs):
            raise ValueError(f"Incorrect or disconnected source {refs}")
        groups[net] = connected

    results = {}
    for chip, functions in PIN_GROUPS.items():
        for function, pins in functions.items():
            net = RAILS[function]
            for pin in pins:
                ref = f"{chip}.{pin}"
                pad = pads[ref]
                if pad.GetNetname() != net:
                    raise ValueError(f"{ref} ({function}) expected {net}, found {pad.GetNetname()}")
                results[ref] = (function, net, ", ".join(SOURCES[net]), pad.m_Uuid.AsString() in groups[net])
    board_pins = {name for name, pad in pads.items()
                  if name.split(".")[0] in PIN_GROUPS and pad.GetNetname() in SOURCES}
    if set(results) != board_pins:
        raise ValueError(f"Unexpected supply pad assignments: {set(results) ^ board_pins}")
    return results, con.GetUnconnectedCount(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="R13 board for the optional comparison")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    measured, opens = measure(args.pcb)
    previous = measure(args.baseline)[0] if args.baseline else {}
    rows = []
    for key in sorted(measured, key=lambda ref: (ref.split(".")[0], int(ref.split(".")[1]))):
        function, net, sources, passed = measured[key]
        old = ("TAK" if previous[key][3] else "NIE") if previous else ""
        rows.append((key, function, net, sources, old, "TAK" if passed else "NIE"))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Pad", "Funkcja", "Siec", "Punkt_odniesienia", "Ciaglosc_baseline", "Ciaglosc_current"))
            writer.writerows(rows)
    failed = [row[0] for row in rows if row[-1] == "NIE"]
    print(f"Supply and ground pins connected: {len(rows) - len(failed)}/{len(rows)}")
    print(f"Whole-board unconnected items: {opens}")
    if failed:
        raise SystemExit("Open pins: " + ", ".join(failed))


if __name__ == "__main__":
    main()
