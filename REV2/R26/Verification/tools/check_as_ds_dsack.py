"""Verify the strobes, asynchronous acknowledgements and CPLD sense paths on the refilled board."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew

from check_bus_controls import inspect
from check_latch_br import path_lengths


ROOT = Path(__file__).resolve().parents[2]
PADS = {
    "P32SRC_AS": ["U1.99", "U6.6"],
    "P32SRC_DS": ["U1.98", "U6.5"],
    "P32SRC_DSACK0": ["U22.18", "U1.103", "U20.16"],
    "P32SRC_DSACK1": ["U22.16", "U1.105", "U20.12"],
    "P32SRC_P91": ["U6.7", "J400.133", "U23.13"],
    "P32SRC_P92": ["U6.4", "J400.97", "U23.15"],
    "P4000_KEL__DSACK0": ["J400.91", "U22.2"],
    "P32SRC_P97": ["J400.1", "U22.4"],
    "P4_AS_SENSE_3V3": ["U23.7", "U20.40"],
    "P4_DS_SENSE_3V3": ["U23.5", "U20.41"],
}
PORTS = {
    "U1.99": "MC_AS_N_OUT", "U1.98": "MC_DS_N_OUT",
    "U1.103": "BUS_DSACK_N[0]", "U1.105": "BUS_DSACK_N[1]",
    "U20.16": "kel_dsack0_n", "U20.12": "kel_dsack1_n",
    "U20.40": "kel_as_n", "U20.41": "kel_ds_n",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, PADS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper: {gaps}")
    rows = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())["rows"]
    ports = {row["ref"] + "." + row["pin"]: (row["port"], row["net"]) for row in rows}
    for net, pads in PADS.items():
        for pin in pads:
            if pin in PORTS and ports.get(pin) != (PORTS[pin], net):
                raise SystemExit(f"Incorrect firmware mapping for {pin} on {net}")
    previous = inspect(args.baseline, PADS)[0] if args.baseline else {}
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Pady", "Przerwy_baza", "Przerwy_PCB"))
            for net, pads in PADS.items():
                table.writerow((net, ", ".join(pads), previous.get(net, ""), gaps[net]))
    board = pcbnew.LoadBoard(str(args.pcb))
    for net in ("P32SRC_AS", "P32SRC_DS"):
        source, destination = PADS[net]
        length = path_lengths(board, net, PADS[net])[destination]
        print(f"{net} {source} to {destination}: {length:.3f} mm (track centreline)")
    print(f"10 control nets and 8 firmware pins verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
