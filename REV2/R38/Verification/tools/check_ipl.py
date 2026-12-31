"""Verify the interrupt level channels from KEL through U21 to the FPGA and from FPGA to Pi."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from pad_functions import has_function

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
# KEL net and pin, U21 input and output, FPGA input and output, Pi header pin.
CHANNELS = (
    ("P32SRC_P83", 120, 6, 14, 118, 16, 27),
    ("P32SRC_P82", 124, 8, 12, 117, 17, 28),
    ("P32SRC_P81", 128, 11, 9, 116, 76, 3),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    buffer = board.FindFootprintByReference("U21")
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"], r["pin"], r["port"], r["net"], r["direction"]) for r in manifest["rows"]}
    nets = {}
    for bit, (kel_net, kel, inp, out, receiver, driver, header) in enumerate(CHANNELS):
        net, gpio = f"P32SRC_IPL{bit}", f"P32SRC_GPIO{bit}"
        nets[kel_net] = [f"J400.{kel}", f"U21.{inp}"]
        nets[net] = [f"U21.{out}", f"U1.{receiver}"]
        nets[gpio] = [f"U1.{driver}", f"J2.{header}"]
        required = {("U1", str(receiver), f"BUS_IPL_N[{bit}]", net, "input"),
                    ("U1", str(driver), f"PI_IPL_N[{bit}]", gpio, "output")}
        if not required <= ports:
            raise SystemExit(f"FPGA pin assignment mismatch on IPL{bit}")
        for pin, label in ((inp, f"IPL{bit}_5V"), (out, f"IPL{bit}_3V3")):
            if not has_function(buffer.FindPadByNumber(str(pin)), label):
                raise SystemExit(f"Incorrect U21 channel for pin {pin}")
    gaps, opens = inspect(args.pcb, nets)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected IPL paths: {gaps}")
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    records = []
    for bit, (kel_net, *_) in enumerate(CHANNELS):
        net, gpio = f"P32SRC_IPL{bit}", f"P32SRC_GPIO{bit}"
        source, receiver = nets[net]
        length = path_lengths(board, net, nets[net])[receiver]
        records.append((net, *nets[kel_net], source, receiver, *nets[gpio],
                        previous.get(net, ""), gaps[net], f"{length:.3f}"))
        print(f"IPL{bit}: {nets[kel_net][0]} via U21 to {receiver}; Pi output {nets[gpio][1]}; {length:.3f} mm from {source} to {receiver}")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "KEL", "Wejscie_U21", "Wyjscie_U21", "Wejscie_FPGA", "Wyjscie_FPGA",
                            "J2", "Przerwy_baza", "Przerwy_PCB", "Dlugosc_U21_FPGA_mm"))
            table.writerows(records)
    print(f"9 IPL nets and 6 FPGA pins verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
