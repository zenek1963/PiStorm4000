"""Verify the R/W and SIZ pins from FPGA to both sides of U6 and the KEL contacts."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
# FPGA net, FPGA port, drive pins, KEL net and switched pins.
CHANNELS = (
    ("P32SRC_RW", "MC_RW_OUT", ("U1.97", "U6.2"), "P32SRC_P93", ("U6.3", "J400.5")),
    ("P32SRC_SIZ0", "MC_SIZE_OUT[0]", ("U1.100", "U6.9"), "P32SRC_P90", ("U6.8", "J400.121")),
    ("P32SRC_SIZ1", "MC_SIZE_OUT[1]", ("U1.101", "U6.10"), "P32SRC_P89", ("U6.11", "J400.129")),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    expected = {}
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"] + "." + r["pin"], r["port"], r["net"], r["direction"]) for r in manifest["rows"]}
    for net, port, drive, kel_net, switched in CHANNELS:
        if (drive[0], port, net, "output") not in ports:
            raise SystemExit(f"FPGA pin assignment mismatch: {drive[0]} {port}")
        expected[net] = drive
        expected[kel_net] = switched
    gaps, opens = inspect(args.pcb, expected)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper: {gaps}")
    previous = inspect(args.baseline, expected)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    records = []
    for net, port, drive, kel_net, switched in CHANNELS:
        length = path_lengths(board, net, drive)[drive[1]]
        records.append((net, port, *drive, *switched, kel_net, previous.get(net, ""), gaps[net], gaps[kel_net], f"{length:.3f}"))
        print(f"{port}: {drive[0]} to {drive[1]}, {length:.3f} mm; output {switched[0]} to {switched[1]}")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Port_FPGA", "Pad_FPGA", "U6_od_FPGA", "U6_do_KEL", "KEL",
                            "Siec_KEL", "Przerwy_baza", "Przerwy_PCB", "Przerwy_po_stronie_KEL", "Dlugosc_FPGA_U6_mm"))
            table.writerows(records)
    print(f"R/W, SIZ0 and SIZ1 verified on both sides of U6; {opens} whole-board opens")


if __name__ == "__main__":
    main()
