"""Verify the Pi control nets, their branches and the intended FPGA pin directions."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from check_bus_controls import inspect

ROOT = Path(__file__).resolve().parents[2]
# BCM GPIO, 40-pin header number, T8 pin, FPGA port, direction, branch.
CONTROLS = [
    (2, 3, 76, "PI_IPL_N[2]", "output", None),
    (3, 5, 77, "", "unused_input", None),
    (5, 29, 14, "PI_RESET_REQUEST", "input", None),
    (7, 26, 3, "PI_WR", "input", "D1.2"),
    (24, 18, 31, "PI_A[0]", "input", "R13.2"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    rows = [r for r in manifest["rows"] if r["ref"] == "U1"]
    unused = manifest["unused_fpga_gpio_input_only"]
    endpoints = {}
    report = []
    for gpio, header, fpga, port, direction, branch in CONTROLS:
        net = f"P32SRC_GPIO{gpio}"
        pads = [f"JGPIO.{header}", f"U1.{fpga}"]
        endpoints[net] = pads + ([branch] if branch else [])
        matches = [r for r in rows if r["pin"] == str(fpga) or r["net"] == net]
        spare = [r for r in unused if r["pin"] == str(fpga) or r["net"] == net]
        if direction == "unused_input":
            if matches or [(r["pin"], r["net"]) for r in spare] != [(str(fpga), net)]:
                raise SystemExit(f"{net}: FPGA pin must remain unused and input-only")
        else:
            expected = (str(fpga), net, port, direction, port if direction == "input" else "",
                        port if direction == "output" else "", "")
            keys = ("pin", "net", "port", "direction", "in_pin", "out_pin", "oe_pin")
            if spare or [tuple(r[k] for k in keys) for r in matches] != [expected]:
                raise SystemExit(f"{net}: FPGA pin mapping or direction mismatch")
        report.append((net, *pads, branch or "", port, direction))

    gaps, opens = inspect(args.pcb, endpoints)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected target copper: {gaps}")
    before = inspect(args.baseline, endpoints)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    for ref, value, reference_nets in (
        ("D1", "BAT54C", {"1": "P32SRC_GPIO6", "2": "P32SRC_GPIO7", "3": "P32SRC_CRESET"}),
        ("R13", "1k", {"1": "P32SRC_GND", "2": "P32SRC_GPIO24"}),
    ):
        part = board.FindFootprintByReference(ref)
        if part is None or part.IsDNP() or part.GetValue() != value:
            raise SystemExit(f"{ref}: unexpected component or assembly option")
        if {p.GetNumber(): p.GetNetname() for p in part.Pads()} != reference_nets:
            raise SystemExit(f"{ref}: wrong branch assignments")
    if args.csv:
        with args.csv.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Siec", "Zlacze", "FPGA", "Odgalezienie", "Port_FPGA", "Kierunek_FPGA",
                             "Przerwy_baza", "Przerwy_PCB"))
            for row in report:
                writer.writerow((*row, before.get(row[0], ""), gaps[row[0]]))
    print(f"5/5 Pi control nets connected, 12 pads verified, GPIO3 reserved on U1.77; board opens: {opens}")


if __name__ == "__main__":
    main()
