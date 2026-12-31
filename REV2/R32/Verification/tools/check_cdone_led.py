"""Verify the FPGA configuration indicator and core supply indicator on the routed PCB."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew

from check_bus_controls import inspect


ROOT = Path(__file__).resolve().parents[2]
CDONE = "P32SRC_CDONE"
CORE_LED = "P32SRC_NetLED_1.2_1"
SIGNALS = {
    CDONE: ("U1.34", "R7.1", "R10.2"),
    "P32SRC_NetQ6_1": ("R10.1", "Q6.1"),
    "P32SRC_NetLED_FPGA_1": ("Q6.3", "LED_FPGA.1"),
    "P32SRC_NetLED_FPGA_2": ("LED_FPGA.2", "RN10.8"),
    CORE_LED: ("Q3.3", "LED_1.2.1"),
    "P32SRC_NetQ3_1": ("R5.1", "Q3.1"),
    "P32SRC_NetLED_1.2_2": ("LED_1.2.2", "RN10.5"),
}
SUPPLY_CONNECTIONS = {
    "P32SRC_VCC": ("R7.2",),
    "P32SRC_VCC_1.2": ("R5.2",),
    "P32SRC_GND": ("Q3.2", "Q6.2"),
    "P32SRC_+5": ("RN10.1", "RN10.4"),
}
PARTS = {"U1": "T8Q144C4", "Q3": "BC847B", "Q6": "BC847B", "R5": "10k",
         "R7": "10k", "R10": "10k", "RN10": "1k x4"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    if manifest["configuration_pins"]["CDONE"] != 34:
        raise SystemExit("Configuration pin for CDONE differs from the PCB")
    for ref, value in PARTS.items():
        fp = board.FindFootprintByReference(ref)
        if not fp or fp.GetValue() != value:
            raise SystemExit(f"Expected {value} at {ref}")
    for net, terminals in SUPPLY_CONNECTIONS.items():
        for name in terminals:
            ref, pin = name.rsplit(".", 1)
            pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
            if not pad or pad.GetNetname() != net:
                raise SystemExit(f"{name} must connect to {net}")
    gaps, opens = inspect(args.pcb, SIGNALS)
    if any(gaps.values()):
        raise SystemExit(f"Indicator circuit contains open copper: {gaps}")
    previous = inspect(args.baseline, SIGNALS)[0] if args.baseline else {}
    rows = []
    for net, terminals in SIGNALS.items():
        copper = [item for item in board.GetTracks() if item.GetNetname() == net]
        vias = sum(isinstance(item, pcbnew.PCB_VIA) for item in copper)
        length = sum(item.GetLength() for item in copper if not isinstance(item, pcbnew.PCB_VIA))
        rows.append((net, ", ".join(terminals), len(copper) - vias, vias, f"{length / 1e6:.3f}",
                     previous.get(net, ""), gaps[net]))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Pady", "Segmenty", "Przelotki", "Suma_dlugosci_sciezek_mm",
                            "Przerwy_baza", "Przerwy_PCB"))
            table.writerows(rows)
    print(f"CDONE U1.34, both indicator circuits and their supply pin assignments verified; {opens} whole-board opens")


if __name__ == "__main__":
    main()
