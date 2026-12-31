"""Verify all 64 physical A4000D Rev.B bus nets in a filled KiCad PCB."""
import argparse
import csv
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    connectivity = board.GetConnectivity()
    connectivity.RecalculateRatsnest()
    footprints = {item.GetReference(): item for item in board.GetFootprints()}
    contacts = {p.GetNumber(): p for p in footprints["J400"].Pads() if p.GetNumber()}
    pads_by_net = {}
    for footprint in footprints.values():
        for pad in footprint.Pads():
            if pad.GetNumber():
                pads_by_net.setdefault(pad.GetNetname(), {})[pad.m_Uuid.AsString()] = (
                    footprint.GetReference() + "." + pad.GetNumber()
                )

    with (ROOT / "Verification/KEL/V211_kolejnosc_64_bitow.csv").open() as stream:
        mapping = list(csv.DictReader(stream))
    expected = {f"{kind}_{i}" for kind in ("A", "D") for i in range(32)}
    signals = [row["CN651_A4000D_RevB"] for row in mapping]
    net_names = [contacts[row["J400"]].GetNetname() for row in mapping]
    if len(mapping) != 64 or set(signals) != expected or len(set(net_names)) != 64:
        raise SystemExit("Invalid physical KEL bus map")

    connected = {"A": 0, "D": 0}
    for row in mapping:
        contact = contacts[row["J400"]]
        net = contact.GetNetname()
        actual = {item.m_Uuid.AsString() for item in connectivity.GetConnectedItems(contact)
                  if item.GetClass() == "PAD"}
        actual.add(contact.m_Uuid.AsString())
        terminals = pads_by_net[net]
        missing = sorted(terminals[uid] for uid in terminals.keys() - actual)
        signal = row["CN651_A4000D_RevB"]
        if len(terminals) < 2 or missing:
            print(f"{signal}  J400.{row['J400']}  {net}  missing {', '.join(missing)}")
        else:
            connected[signal[0]] += 1
    print(f"A0–A31  {connected['A']}/32    D0–D31  {connected['D']}/32")
    print(f"Board airwires  {connectivity.GetUnconnectedCount(False)}")
    if connected != {"A": 32, "D": 32}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
