"""Check INT2 and INT6 on the saved board and exercise the two U21 buffer channels."""
import argparse
import csv
import json
from itertools import product
from pathlib import Path

import pcbnew
from pad_functions import has_function

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
# Interrupt number, J400 contact, U21 input and output, FPGA package pin.
CHANNELS = ((2, 82, 13, 7, 132), (6, 43, 15, 5, 134))


def check_buffer(board):
    """Drive the KEL contacts and read the U1 pads through group 2 of the 74LVC244."""
    con = board.GetConnectivity()
    con.RecalculateRatsnest()

    def connected_pad(ref, pin, peer):
        pad = board.FindFootprintByReference(ref).FindPadByNumber(str(pin))
        pins = [item.GetNumber() for item in con.GetConnectedItems(pad)
                if isinstance(item, pcbnew.PAD) and item.GetParentFootprint().GetReference() == peer]
        if len(pins) != 1:
            raise ValueError(f"{ref}.{pin} leads to {pins} on {peer}")
        return int(pins[0])

    # The IC's physical 2A2/2Y2 and 2A3/2Y3 channels. Both are gated by pin 19.
    paths = [(connected_pad("U21", source, "J400"), connected_pad("U21", output, "U1"))
             for source, output in ((13, 7), (15, 5))]
    rows = []
    for enable_n, int2_n, int6_n in product((0, 1), repeat=3):
        at_kel = {82: int2_n, 43: int6_n}
        at_fpga = {pin: str(at_kel[contact]) if enable_n == 0 else "Z" for contact, pin in paths}
        result = (at_fpga[132], at_fpga[134])
        expected = ("Z", "Z") if enable_n else (str(int2_n), str(int6_n))
        if result != expected:
            raise SystemExit(f"Wrong U21 output for {(enable_n, int2_n, int6_n)}: {result}")
        rows.append((enable_n, int2_n, int6_n, *result))
    return rows


def write_csv(path, header, rows):
    if path:
        with path.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(header)
            table.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--logic-csv", type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    buffer = board.FindFootprintByReference("U21")
    if "74LVC244A" not in buffer.GetValue() or not has_function(buffer.FindPadByNumber("19"), "2OE_N"):
        raise SystemExit("U21 does not match the model")
    controls = json.loads((ROOT / "Verification/bus_controls.json").read_text())
    nets = {"P4_INPUT_OE_N": controls["P4_INPUT_OE_N"]}
    if "U21.19" not in nets["P4_INPUT_OE_N"]:
        raise SystemExit("U21 group 2 enable is missing")
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    unused = {(row["pin"], row["net"]) for row in manifest["unused_fpga_gpio_input_only"]}
    active = {row["pin"] for row in manifest["rows"] if row["ref"] == "U1"}
    for irq, contact, inp, out, pin in CHANNELS:
        net = f"P32SRC_INT{irq}"
        nets[net] = [f"U21.{out}", f"U1.{pin}"]
        nets[f"P4000_KEL__INT{irq}"] = [f"J400.{contact}", f"U21.{inp}"]
        if (str(pin), net) not in unused or str(pin) in active:
            raise SystemExit(f"Manifest input reservation differs for U1.{pin}")
        for pad, label in ((inp, f"INT{irq}_5V"), (out, f"INT{irq}_3V3")):
            if not has_function(buffer.FindPadByNumber(str(pad)), label):
                raise SystemExit(f"Incorrect U21 channel for pin {pad}")

    gaps, opens = inspect(args.pcb, nets)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected interrupt or enable copper: {gaps}")
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    records = []
    for irq, contact, inp, out, pin in CHANNELS:
        net = f"P32SRC_INT{irq}"
        source, receiver = nets[net]
        length = path_lengths(board, net, nets[net])[receiver]
        records.append((net, f"J400.{contact}", f"U21.{inp}", source, receiver, previous.get(net, ""),
                        gaps[net], f"{length:.3f}"))
        print(f"INT{irq}: J400.{contact} to U21.{inp}; {source} to {receiver}: {length:.3f} mm")
    write_csv(args.csv, ("Siec", "KEL", "Wejscie_U21", "Wyjscie_U21", "Wejscie_FPGA", "Przerwy_baza",
                        "Przerwy_PCB", "Dlugosc_U21_FPGA_mm"), records)
    logic = check_buffer(board)
    write_csv(args.logic_csv, ("U21_2OE_N", "INT2_KEL", "INT6_KEL", "U21_na_U1_132", "U21_na_U1_134"), logic)
    print(f"2 signal paths and common /OE verified; {len(logic)} buffer model cases; {opens} whole-board opens")


if __name__ == "__main__":
    main()
