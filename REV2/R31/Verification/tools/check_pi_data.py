"""Check both ends and all copper of the Pi's 16-bit bus against the FPGA port map."""
import argparse
import csv
from pathlib import Path

from check_bus_controls import inspect

ROOT = Path(__file__).resolve().parents[2]
# Physical pins on the Raspberry Pi 40-pin header, in PI_D[0] through PI_D[15] order.
PI_HEADER = (24, 21, 19, 23, 32, 33, 8, 10, 36, 11, 12, 35, 38, 40, 15, 16)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    manifest = ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.csv"
    with manifest.open(newline="") as stream:
        data = [row for row in csv.DictReader(stream)
                if row["ref"] == "U1" and row["port"].startswith("PI_D[")]
    ports = {row["port"]: row for row in data}
    if len(ports) != len(data) or len(ports) != len(PI_HEADER):
        raise SystemExit("Expected 16 unique PI_D pads on U1")
    endpoints = {}
    pinout = []
    for bit, pi_pin in enumerate(PI_HEADER):
        port = f"PI_D[{bit}]"
        row = ports[port]
        net = f"P32SRC_GPIO{8 + bit}"
        expected = (net, "inout", f"PI_D_IN[{bit}]", f"PI_D_OUT[{bit}]", f"PI_D_OE[{bit}]")
        if tuple(row[key] for key in ("net", "direction", "in_pin", "out_pin", "oe_pin")) != expected:
            raise SystemExit(f"FPGA pin assignment mismatch on {port}")
        header = f"JGPIO.{pi_pin}"
        fpga = f"U1.{row['pin']}"
        endpoints[net] = [header, fpga]
        if bit == 9:
            endpoints[net].append("R3.1")
        pinout.append((bit, net, header, fpga))

    gaps, opens = inspect(args.pcb, endpoints)
    if any(gaps.values()):
        raise SystemExit(f"Open Pi data nets: {gaps}")
    previous = inspect(args.baseline, endpoints)[0] if args.baseline else {}
    if args.csv:
        with args.csv.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Bit_PI_D", "Siec", "Zlacze", "FPGA", "Przerwy_baza", "Przerwy_PCB"))
            for bit, net, header, fpga in pinout:
                writer.writerow((bit, net, header, fpga, previous.get(net, ""), gaps[net]))
    print(f"PI_D[15:0]: 16/16 connected, 16 bidirectional pin assignments verified; board opens: {opens}")


if __name__ == "__main__":
    main()
