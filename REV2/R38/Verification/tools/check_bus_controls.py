"""Check the exact pad map and copper continuity of the bus enables and POWER_GOOD."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from reference_designators import R32_TO_R33

import pcbnew


ROOT = Path(__file__).resolve().parents[2]


def inspect(path, expected):
    board = pcbnew.LoadBoard(str(path))
    topology = board.GetConnectivity()
    topology.RecalculateRatsnest()
    items = defaultdict(dict)
    terminals = defaultdict(set)
    aliases = R32_TO_R33 if board.GetTitleBlock().GetRevision() == "REV.2 R32" else {}
    for footprint in board.GetFootprints():
        reference = aliases.get(footprint.GetReference(), footprint.GetReference())
        for pad in footprint.Pads():
            net = pad.GetNetname()
            if net in expected:
                terminals[net].add(f"{reference}.{pad.GetNumber()}")
                items[net][pad.m_Uuid.AsString()] = pad
    for track in board.GetTracks():
        net = track.GetNetname()
        if net in expected:
            items[net][track.m_Uuid.AsString()] = track

    counts = {}
    for net, pads in expected.items():
        if terminals[net] != set(pads):
            raise ValueError(f"{net}: pad map differs by {terminals[net] ^ set(pads)}")
        remaining = items[net].copy()
        clusters = 0
        while remaining:
            _, seed = remaining.popitem()
            for item in topology.GetConnectedItems(seed):
                remaining.pop(item.m_Uuid.AsString(), None)
            clusters += 1
        counts[net] = clusters - 1
    return counts, topology.GetUnconnectedCount(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Optional baseline PCB")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    expected = json.loads((ROOT / "Verification/bus_controls.json").read_text())
    current, opens = inspect(args.pcb, expected)
    previous = inspect(args.baseline, expected)[0] if args.baseline else {}
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Siec", "Liczba_padow", "Przerwy_baseline", "Przerwy_current", "Pady"))
            for net, pads in expected.items():
                writer.writerow((net, len(pads), previous.get(net, ""), current[net], ", ".join(pads)))
    failures = {net: count for net, count in current.items() if count}
    print(f"{len(expected)} control nets, {sum(map(len, expected.values()))} pads, {opens} whole-board opens")
    if failures:
        raise SystemExit(f"Unconnected control copper: {failures}")


if __name__ == "__main__":
    main()
