"""Verify buffered BGACK and HALT from KEL to every FPGA/CPLD receiver on the saved board."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from pad_functions import has_function

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
SIGNALS = (
    ("P32SRC_BGACK", "P4000_KEL__BGACK", "J400.8", "U22", "15", "5", "19", "BGACK", ["U1.106", "U20.7"]),
    ("P32SRC_HLT", "P32SRC_P86", "J400.4", "U21", "4", "16", "1", "HALT", ["U1.131"]),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    controls = json.loads((ROOT / "Verification/bus_controls.json").read_text())
    nets = {"P4_INPUT_OE_N": controls["P4_INPUT_OE_N"]}
    for net, kel_net, contact, ref, inp, out, oe, label, receivers in SIGNALS:
        chip = board.FindFootprintByReference(ref)
        labels = {inp: label + "_5V", out: label + "_3V3", oe: "1OE_N" if oe == "1" else "2OE_N"}
        if "74LVC244A" not in chip.GetValue() or any(
                not has_function(chip.FindPadByNumber(p), name) for p, name in labels.items()):
            raise SystemExit(f"Incorrect channel or enable at {ref}")
        if f"{ref}.{oe}" not in nets["P4_INPUT_OE_N"]:
            raise SystemExit(f"Missing common output enable on {ref}.{oe}")
        nets[kel_net] = [contact, f"{ref}.{inp}"]
        nets[net] = [f"{ref}.{out}", *receivers]

    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"], r["pin"]): (r["net"], r["port"], r["direction"]) for r in manifest["rows"]}
    if (ports.get(("U1", "131")) != ("P32SRC_HLT", "BUS_HALT_N", "input")
            or ports.get(("U20", "7")) != ("P32SRC_BGACK", "kel_bgack_n", "input")):
        raise SystemExit("Incorrect HALT or BGACK assignment in firmware manifest")
    unused = {(r["net"], r["pin"]) for r in manifest["unused_fpga_gpio_input_only"]}
    if ("P32SRC_BGACK", "106") not in unused or ("U1", "106") in ports:
        raise SystemExit("U1.106 reservation differs from manifest")

    gaps, opens = inspect(args.pcb, nets)
    if any(gaps.values()):
        raise SystemExit(f"Open BGACK, HALT or enable path: {gaps}")
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    records = []
    for net, kel_net, contact, ref, inp, out, oe, label, receivers in SIGNALS:
        distances = path_lengths(board, net, nets[net])
        cpld = receivers[1] if len(receivers) > 1 else ""
        records.append((net, contact, f"{ref}.{inp}", f"{ref}.{out}", receivers[0], cpld,
                        previous.get(net, ""), gaps[net], f"{distances[receivers[0]]:.3f}",
                        f"{distances[cpld]:.3f}" if cpld else ""))
        print(f"{label}: {contact} to {ref}.{inp}; {ref}.{out} to " +
              ", ".join(f"{pin} ({distances[pin]:.3f} mm)" for pin in receivers))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "KEL", "Wejscie_bufora", "Wyjscie_bufora", "FPGA", "CPLD",
                            "Przerwy_baza", "Przerwy_PCB", "Dlugosc_do_FPGA_mm", "Dlugosc_do_CPLD_mm"))
            table.writerows(records)
    print(f"2 KEL paths, 3 receiver pads and 2 buffer enables verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
