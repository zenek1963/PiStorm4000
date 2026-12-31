"""Verify both voltage-sense paths in the saved KiCad board, including the core divider."""
import argparse
import csv
from pathlib import Path

import pcbnew

from check_bus_controls import inspect


ROOT = Path(__file__).resolve().parents[2]
IO = "P4_IO_SENSE_KELVIN"
CORE = "P4_CORE_SENSE_KELVIN"
DIVIDER = "P4_SENSE_1V2"
SENSE_PADS = {
    IO: ["R369.2", "U27.1"],
    CORE: ["R368.2", "R361.1"],
    DIVIDER: ["R361.2", "R362.1", "U26.1"],
}
TAPS = {
    "R369.1": ("U12.1", "P32SRC_VCC"),
    "R368.1": ("U13.1", "P32SRC_VCC_1.2"),
    "R362.2": ("J400.2", "P32SRC_GND"),
}
PARTS = {
    "R369": "0R Kelvin sense",
    "R368": "0R Kelvin sense",
    "R361": "105R 0.1% 25ppm",
    "R362": "1k 0.1% 25ppm",
    "U26": "TPS3703A4110DSER",
    "U27": "TPS3703A4330DSER",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Optional baseline PCB")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, SENSE_PADS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper on the voltage-sense paths: {gaps}")
    before = inspect(args.baseline, SENSE_PADS)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    con = board.GetConnectivity()
    con.RecalculateRatsnest()
    for ref, value in PARTS.items():
        fp = board.FindFootprintByReference(ref)
        if fp is None or fp.IsDNP() or fp.GetValue() != value:
            raise SystemExit(f"{ref}: expected {value} populated")

    def pad(terminal):
        ref, pin = terminal.split(".")
        return board.FindFootprintByReference(ref).FindPadByNumber(pin)

    for terminal, (anchor, rail) in TAPS.items():
        start, end = pad(anchor), pad(terminal)
        links = {item.m_Uuid.AsString() for item in con.GetConnectedItems(start)}
        if {end.GetNetname(), start.GetNetname()} != {rail} or end.m_Uuid.AsString() not in links:
            raise SystemExit(f"{terminal}: missing {rail} feed from {anchor}")

    copper = {net: [] for net in SENSE_PADS}
    for track in board.GetTracks():
        if track.GetNetname() in copper:
            copper[track.GetNetname()].append(track)
    rows = []
    for net, terminals in SENSE_PADS.items():
        vias = sum(isinstance(t, pcbnew.PCB_VIA) for t in copper[net])
        tracks = [t for t in copper[net] if not isinstance(t, pcbnew.PCB_VIA)]
        length = sum(t.GetLength() for t in tracks) / 1e6
        rows.append((net, ", ".join(terminals), before.get(net, ""), gaps[net],
                     len(tracks), vias, f"{length:.3f}"))
        print(f"{net}: {len(terminals)} pads connected, {length:.3f} mm of planar copper, {vias} vias")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Siec", "Pady", "Przerwy_baseline", "Przerwy_current",
                             "Segmenty", "Przelotki", "Suma_dlugosci_segmentow_mm"))
            writer.writerows(rows)
    print(f"Supply taps and divider ground connected; whole board: {opens} opens")


if __name__ == "__main__":
    main()
