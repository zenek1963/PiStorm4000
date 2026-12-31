"""Check the read-modify-write output and every branch of reset feedback on the saved board."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from pad_functions import has_function

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
RMC = "P4_RMC_N_3V3"
SENSE = "P4_RESET_SENSE_3V3"
TERMINALS = {
    RMC: ["U1.140", "U7.2"],
    "P4000_KEL__RMC": ["U7.3", "J400.108"],
    "P4000_KEL__RESET": ["J400.117", "U22.17", "Q42.3"],
    SENSE: ["U22.3", "U1.111", "U20.17"],
    "P32SRC_GPIO4": ["U1.75", "J2.7"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    enables = json.loads((ROOT / "Verification/bus_controls.json").read_text())
    nets = dict(TERMINALS)
    board = pcbnew.LoadBoard(str(args.pcb))
    for ref, part, pad, label, name in (("U22", "74LVC244A", "19", "2OE_N", "P4_INPUT_OE_N"),
                                         ("U7", "74CBTD3384", "1", "1OE_N", "P4_CTRL_BANK_OE_N")):
        chip = board.FindFootprintByReference(ref)
        nets[name] = enables[name]
        if (part not in chip.GetValue() or not has_function(chip.FindPadByNumber(pad), label)
                or f"{ref}.{pad}" not in nets[name]):
            raise SystemExit(f"Incorrect part or enable at {ref}.{pad}")
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"], r["pin"]): r for r in manifest["rows"]}
    for pin, net, port, direction, oe in (
        ("140", RMC, "MC_RMC_N_OUT", "output", "CTRL_PAD_OE[0]"),
        ("111", SENSE, "BUS_RESET_SENSE_N", "input", ""),
        ("75", "P32SRC_GPIO4", "PI_RESET_SENSE_N", "output", ""),
    ):
        row = ports["U1", pin]
        if (row["net"] != net or row["port"] != port or row["direction"] != direction or row["oe_pin"] != oe
                or row["in_pin" if direction == "input" else "out_pin"] != port):
            raise SystemExit(f"Incorrect firmware assignment at U1.{pin}")
    if ("U20", "17") in ports:
        raise SystemExit("U20.17 usage changed: review the CPLD reset-sense branch")
    gaps, opens = inspect(args.pcb, nets)
    if any(gaps.values()):
        raise SystemExit(f"Open RMC, reset feedback or enable path: {gaps}")
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    records = []
    for net in (RMC, SENSE):
        pins = TERMINALS[net]
        lengths = path_lengths(board, net, pins)
        records.append((net, pins[0], pins[1], pins[2] if len(pins) == 3 else "",
                        f"{lengths[pins[1]]:.3f}", f"{lengths[pins[2]]:.3f}" if len(pins) == 3 else "",
                        previous.get(net, ""), gaps[net]))
        for target in pins[1:]:
            print(f"{net}: {pins[0]} to {target}: {lengths[target]:.3f} mm")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Zrodlo_3V3", "Odbiornik_1", "Odbiornik_2", "Dlugosc_1_mm",
                            "Dlugosc_2_mm", "Przerwy_baza", "Przerwy_PCB"))
            table.writerows(records)
    print(f"RMC to KEL 108, RESET from KEL 117 to FPGA/CPLD, GPIO4 feedback and both enables verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
