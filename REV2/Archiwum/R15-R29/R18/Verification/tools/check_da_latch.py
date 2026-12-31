"""Check every lane of a selected address latch, including its data-switch branch and CN651 contacts."""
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
CHANNELS = {
    "U11": [(31, "U2", 10, 11), (30, "U2", 9, 8), (23, "U2", 16, 17), (22, "U2", 15, 14),
            (20, "U3", 9, 8), (21, "U3", 10, 11), (13, "U3", 16, 17), (12, "U3", 15, 14)],
    "U8": [(29, "U2", 6, 7), (28, "U2", 5, 4), (24, "U2", 19, 18), (25, "U2", 20, 21),
           (19, "U3", 6, 7), (18, "U3", 5, 4), (14, "U3", 19, 18), (15, "U3", 20, 21)],
    "U9": [(27, "U2", 2, 3), (26, "U2", 23, 22), (17, "U3", 2, 3), (16, "U3", 23, 22),
           (7, "U4", 2, 3), (6, "U4", 23, 22), (0, "U5", 5, 4), (1, "U5", 2, 3)],
    "U10": [(8, "U4", 5, 4), (9, "U4", 6, 7), (5, "U4", 20, 21), (4, "U4", 19, 18),
            (3, "U4", 16, 17), (2, "U4", 15, 14), (10, "U4", 9, 8), (11, "U4", 10, 11)],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--latch", choices=CHANNELS, default="U10")
    args = parser.parse_args()
    latch = args.latch
    channels = CHANNELS[latch]
    board = pcbnew.LoadBoard(str(args.pcb))
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    parts = {switch: "SN74CBTD3384CPWR_TI" for _, switch, _, _ in channels}
    parts[latch] = "SN74LVC573APWR_TI"
    for ref, part in parts.items():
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
    # Check latch enable, output enable, GND and VCC on the saved board.
    for pin_number, ref, peer, net in ((11, "U1", 89, "P32SRC_ADDR_LE"),
                                       (1, "Q32", 3, "P4_ADDR_BANK_OE_N"),
                                       (10, "J400", 2, "P32SRC_GND"),
                                       (20, "U12", 1, "P32SRC_VCC")):
        terminal, source = pad(latch, pin_number), pad(ref, peer)
        if terminal.GetNetname() != net or source.GetNetname() != net or not any(
                item.m_Uuid == source.m_Uuid for item in copper.GetConnectedItems(terminal)):
            raise ValueError(f"{latch}.{pin_number}: missing {net} connection to {ref}.{peer}")
    nets = {}
    rows = []
    for channel, (bit, switch, switch_in, switch_out) in enumerate(channels):
        source = assignments[f"DA[{bit}]"]
        net = f"P32SRC_DA{bit}"
        expected_io = (f"DA_IN[{bit}]", f"DA_OUT[{bit}]", f"DA_OE[{bit}]")
        actual_io = (source["in_pin"], source["out_pin"], source["oe_pin"])
        if source["direction"] != "inout" or source["net"] != net or actual_io != expected_io:
            raise ValueError(f"FPGA pin mapping differs for {net}")
        d, q = 2 + channel, 19 - channel
        fpga = "U1." + source["pin"]
        nets[net] = [fpga, f"{latch}.{d}", f"{switch}.{switch_in}"]
        ends = []
        for kind, ref, pin in (("A", latch, q), ("D", switch, switch_out)):
            row = cn651[kind, bit]
            if latch == "U9" and kind == "A" and row["CN651_A4000D_RevB"] != f"A_{7 - channel}":
                raise ValueError(f"{net}: unexpected low-byte address mapping")
            if latch == "U8" and kind == "A" and row["CN651_A4000D_RevB"] != f"A_{12 + channel}":
                raise ValueError(f"{net}: unexpected U8 address mapping")
            if latch == "U11" and kind == "A" and row["CN651_A4000D_RevB"] != f"A_{31 - channel}":
                raise ValueError(f"{net}: unexpected U11 address mapping")
            start, end = pad(ref, pin), pad("J400", row["J400"])
            if (start.GetNetname() != end.GetNetname() or
                    not any(item.m_Uuid == end.m_Uuid for item in copper.GetConnectedItems(start))):
                raise ValueError(f"{net}: {ref}.{pin} does not reach CN651 {row['CN651_A4000D_RevB']}")
            ends.extend((row["CN651_A4000D_RevB"], row["J400"]))
        lengths = path_lengths(board, net, nets[net])
        rows.append((net, fpga, d, q, *((switch,) if latch != "U10" else ()), switch_in, switch_out, *ends,
                     f"{lengths[f'{latch}.{d}']:.3f}", f"{lengths[f'{switch}.{switch_in}']:.3f}"))
    gaps, total = inspect(args.pcb, nets)
    previous = inspect(args.baseline, nets)[0] if args.baseline else {}
    if any(gaps.values()):
        raise SystemExit(f"Disconnected DA copper: {gaps}")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            switch_columns = ("Przelacznik", "Pin_od_DA", "Pin_do_KEL") if latch != "U10" else ("U4_od_DA", "U4_do_KEL")
            writer.writerow(("Siec", "FPGA", f"{latch}_D_pin", f"{latch}_Q_pin", *switch_columns,
                             "Adres_CN651", "J400_pin_adres", "Dane_CN651", "J400_pin_dane",
                             f"Dlugosc_U1_{latch}_mm", "Dlugosc_U1_switch_mm" if latch != "U10" else "Dlugosc_U1_U4_mm", "Przerwy_baza", "Przerwy_PCB"))
            for row in rows:
                writer.writerow((*row, previous.get(row[0], ""), gaps[row[0]]))
    print(f"{latch}: 8/8 complete DA nets, 16/16 external address/data paths. Board opens: {total}")


if __name__ == "__main__":
    main()
