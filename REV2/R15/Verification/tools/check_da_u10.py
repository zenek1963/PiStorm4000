"""Check the eight U10 lanes from FPGA through the latch and data switch to CN651."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew
from check_bus_controls import inspect
from check_latch_br import path_lengths

ROOT = Path(__file__).resolve().parents[2]
# SN74LVC573 D0..D7 in package order. For each, the physical DA number
# and the two corresponding SN74CBTD3384 data-switch pads (DA side, KEL side).
CHANNELS = [(8, 5, 4), (9, 6, 7), (5, 20, 21), (4, 19, 18),
            (3, 16, 17), (2, 15, 14), (10, 9, 8), (11, 10, 11)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    for ref, part in (("U10", "SN74LVC573APWR_TI"), ("U4", "SN74CBTD3384CPWR_TI")):
        if footprints[ref].GetValue() != part:
            raise ValueError(f"{ref}: expected {part}")

    def pad(ref, pin):
        return footprints[ref].FindPadByNumber(str(pin))

    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    assignments = {p["port"]: p for p in manifest["rows"] if p["ref"] == "U1"}
    with (ROOT / "Verification/KEL/V211_kolejnosc_64_bitow.csv").open() as stream:
        cn651 = {(r["CN651_A4000D_RevB"][0], int(r["fizyczny_bit_DA_FPGA"])): r
                 for r in csv.DictReader(stream)}
    copper = board.GetConnectivity()
    copper.RecalculateRatsnest()
    nets = {}
    rows = []
    for channel, (bit, switch_in, switch_out) in enumerate(CHANNELS):
        source = assignments[f"DA[{bit}]"]
        net = f"P32SRC_DA{bit}"
        if source["direction"] != "inout" or source["net"] != net:
            raise ValueError(f"FPGA pin mapping differs for {net}")
        d, q = 2 + channel, 19 - channel
        fpga = "U1." + source["pin"]
        nets[net] = [fpga, f"U10.{d}", f"U4.{switch_in}"]
        ends = []
        for kind, ref, pin in (("A", "U10", q), ("D", "U4", switch_out)):
            row = cn651[kind, bit]
            start, end = pad(ref, pin), pad("J400", row["J400"])
            if (start.GetNetname() != end.GetNetname() or
                    not any(item.m_Uuid == end.m_Uuid for item in copper.GetConnectedItems(start))):
                raise ValueError(f"{net}: {ref}.{pin} does not reach CN651 {row['CN651_A4000D_RevB']}")
            ends.extend((row["CN651_A4000D_RevB"], row["J400"]))
        lengths = path_lengths(board, net, nets[net])
        rows.append((net, fpga, d, q, switch_in, switch_out, *ends,
                     f"{lengths[f'U10.{d}']:.3f}", f"{lengths[f'U4.{switch_in}']:.3f}"))
    gaps, total = inspect(args.pcb, nets)
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    if any(gaps.values()):
        raise SystemExit(f"Disconnected DA copper: {gaps}")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Siec", "FPGA", "U10_D_pin", "U10_Q_pin", "U4_od_DA", "U4_do_KEL",
                             "Adres_CN651", "J400_pin_adres", "Dane_CN651", "J400_pin_dane",
                             "Dlugosc_U1_U10_mm", "Dlugosc_U1_U4_mm", "Przerwy_baza", "Przerwy_PCB"))
            for row in rows:
                writer.writerow((*row, previous.get(row[0], ""), gaps[row[0]]))
    print(f"U10: 8/8 complete DA nets, 16/16 external address/data paths. Board opens: {total}")


if __name__ == "__main__":
    main()
