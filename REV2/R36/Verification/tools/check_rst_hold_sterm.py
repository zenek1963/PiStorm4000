"""Verify the reset, hold and synchronous termination paths on the saved board."""
import argparse
import csv
from pathlib import Path

import pcbnew

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
PADS = {
    "P32SRC_RST": ["U21.18", "U1.119", "U20.18"],
    "P4_HOLD_RAW": ["U20.19", "U24.2", "R343.1"],
    "P4_STERM_3V3": ["U30.4", "U1.110", "U20.11"],
    "P4000_KEL__CPURST": ["J400.109", "U21.2"],
    "P4000_KEL__STERM": ["J400.21", "U30.3"],
    "P4_HOLD_REQ": ["U24.3", "U1.135", "J1.1", "R341.1"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, PADS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper: {gaps}")
    previous = inspect(args.baseline, PADS)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    resistor = board.FindFootprintByReference("R343")
    ground = board.FindFootprintByReference("J400").FindPadByNumber("2")
    terminal = resistor.FindPadByNumber("2")
    if (resistor.GetValue() != "1k" or resistor.IsDNP() or terminal.GetNetname() != "P32SRC_GND"
            or not any(item.m_Uuid == ground.m_Uuid for item in board.GetConnectivity().GetConnectedItems(terminal))):
        raise SystemExit("HOLD pulldown or its ground connection is missing")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Siec", "Pady", "Przerwy_baseline", "Przerwy_current"))
            for net, pads in PADS.items():
                writer.writerow((net, ", ".join(pads), previous.get(net, ""), gaps[net]))
    for net in ("P32SRC_RST", "P4_STERM_3V3"):
        routes = path_lengths(board, net, PADS[net])
        for pin, length in routes.items():
            print(f"{net} {PADS[net][0]} to {pin}: {length:.3f} mm (track centreline)")
    print(f"RST, HOLD and STERM: 6 nets verified including both sides of the buffers; {opens} board opens")


if __name__ == "__main__":
    main()
