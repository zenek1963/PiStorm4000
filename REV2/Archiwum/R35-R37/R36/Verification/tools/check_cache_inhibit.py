"""Verify the cache-inhibit input and output, their enables and FPGA I/O assignments."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from pad_functions import has_function

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
# Net, FPGA port, direction, 3.3 V terminals and KEL-side terminals in signal order.
CHANNELS = (
    ("P4_CIIN_N_3V3", "BUS_CIIN_N", "input", ("U23.3", "U1.142"),
     "P4000_KEL__CIIN", ("J400.132", "U23.17")),
    ("P4_CIOUT_N_3V3", "MC_CIOUT_N_OUT", "output", ("U1.141", "U7.5"),
     "P4000_KEL__CIOUT", ("U7.4", "J400.101")),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    enables = json.loads((ROOT / "Verification/bus_controls.json").read_text())
    nets = {n: enables[n] for n in ("P4_INPUT_OE_N", "P4_CTRL_BANK_OE_N")}
    board = pcbnew.LoadBoard(str(args.pcb))
    parts = (("U23", "74LVC244A", "19", "2OE_N", "P4_INPUT_OE_N"),
             ("U7", "74CBTD3384", "1", "1OE_N", "P4_CTRL_BANK_OE_N"))
    for ref, part, pad, label, name in parts:
        chip = board.FindFootprintByReference(ref)
        if (part not in chip.GetValue() or not has_function(chip.FindPadByNumber(pad), label)
                or f"{ref}.{pad}" not in nets[name]):
            raise SystemExit(f"Incorrect part or enable at {ref}.{pad}")
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {r["pin"]: r for r in manifest["rows"] if r["ref"] == "U1"}
    for net, port, direction, logic, kel_net, external in CHANNELS:
        nets[net], nets[kel_net] = logic, external
        pin = next(p.split(".")[1] for p in logic if p.startswith("U1."))
        row = ports[pin]
        expected = ((port, "", "") if direction == "input" else ("", port, "CTRL_PAD_OE[1]"))
        if (row["net"] != net or row["direction"] != direction or row["port"] != port
                or (row["in_pin"], row["out_pin"], row["oe_pin"]) != expected):
            raise SystemExit(f"Wrong FPGA direction or port assignment at U1.{pin}")
    gaps, opens = inspect(args.pcb, nets)
    if any(gaps.values()):
        raise SystemExit(f"Open cache-inhibit or enable path: {gaps}")
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    records = []
    for net, port, direction, logic, kel_net, external in CHANNELS:
        length = path_lengths(board, net, logic)[logic[1]]
        signal_path = (*external, *logic) if direction == "input" else (*logic, *external)
        records.append((net, port, direction, *signal_path, previous.get(net, ""), gaps[net],
                        gaps[kel_net], f"{length:.3f}"))
        print(f"{port}: {' -> '.join(signal_path)}; 3.3 V side {length:.3f} mm")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Port_FPGA", "Kierunek_FPGA", "Zrodlo", "Wejscie_U23_lub_U7",
                            "Wyjscie_U23_lub_U7", "Odbiornik", "Przerwy_baza", "Przerwy_PCB",
                            "Przerwy_po_stronie_KEL", "Dlugosc_3V3_mm"))
            table.writerows(records)
    print(f"2 cache-inhibit paths, 2 enables and both FPGA directions verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
