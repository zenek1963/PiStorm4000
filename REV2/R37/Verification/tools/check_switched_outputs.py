"""Check both sides of a bus switch against the pad map and FPGA manifest."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]



def verify_channels(channels, switch, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    expected = {}
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"] + "." + r["pin"], r["port"], r["net"], r["direction"]) for r in manifest["rows"]}
    for net, port, drive, kel_net, switched in channels:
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
    for net, port, drive, kel_net, switched in channels:
        length = path_lengths(board, net, drive)[drive[1]]
        records.append((net, port, *drive, *switched, kel_net, previous.get(net, ""), gaps[net], gaps[kel_net], f"{length:.3f}"))
        print(f"{port}: {drive[0]} to {drive[1]}, {length:.3f} mm; output {switched[0]} to {switched[1]}")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Port_FPGA", "Pad_FPGA", f"{switch}_od_FPGA", f"{switch}_do_KEL", "KEL",
                            "Siec_KEL", "Przerwy_baza", "Przerwy_PCB", "Przerwy_po_stronie_KEL", f"Dlugosc_FPGA_{switch}_mm"))
            table.writerows(records)
    print(f"{len(channels)} FPGA outputs verified on both sides of {switch}; {opens} whole-board opens")
