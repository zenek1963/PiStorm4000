"""Recheck dangling copper and compare cleaned signal paths against the previous PCB."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew


ROOT = Path(__file__).resolve().parents[2]


def inspect_board(board):
    connectivity = board.GetConnectivity()
    connectivity.RecalculateRatsnest()
    nets = defaultdict(dict)
    flagged = defaultdict(Counter)
    for track in board.GetTracks():
        net = track.GetNetname()
        uid = track.m_Uuid.AsString()
        nets[net][uid] = track
        if connectivity.TestTrackEndpointDangling(track, True):
            kind = "via" if isinstance(track, pcbnew.PCB_VIA) else "track"
            flagged[net][kind] += 1
    return nets, flagged, connectivity.GetUnconnectedCount(False)


def pins_by_net(board):
    result = defaultdict(dict)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            result[pad.GetNetname()][f"{fp.GetReference()}.{pad.GetNumber()}"] = pad
    return result


def segment_length(items):
    return sum(t.GetLength() for t in items if not isinstance(t, pcbnew.PCB_VIA))


def compare(before, after, current_tracks):
    old_tracks, previous_flags, previous_opens = inspect_board(before)
    if previous_opens:
        raise ValueError(f"Comparison PCB has {previous_opens} open connections")
    old_pins, new_pins = pins_by_net(before), pins_by_net(after)
    connectivity = after.GetConnectivity()
    rows = []
    for net, flags in sorted(previous_flags.items()):
        old, new = old_tracks[net], current_tracks[net]
        pins = new_pins[net]
        if pins.keys() != old_pins[net].keys() or not pins:
            raise ValueError(f"Pad assignment changed on {net}")
        source = next(iter(pins.values()))
        linked = {source.m_Uuid.AsString()}
        linked.update(item.m_Uuid.AsString() for item in connectivity.GetConnectedItems(source))
        if not new.keys() <= linked or any(p.m_Uuid.AsString() not in linked for p in pins.values()):
            raise ValueError(f"Isolated pad or copper on {net}")
        discarded = old.keys() - new.keys()
        vias = sum(isinstance(old[uid], pcbnew.PCB_VIA) for uid in discarded)
        moved = sum(tuple(old[uid].GetStart()) != tuple(new[uid].GetStart())
                    or tuple(old[uid].GetEnd()) != tuple(new[uid].GetEnd())
                    for uid in old.keys() & new.keys())
        length = segment_length(old.values()) - segment_length(new.values())
        rows.append((net, ", ".join(sorted(pins)), len(pins), flags["track"], flags["via"],
                     0, 0, len(discarded) - vias, vias, moved, f"{length / 1e6:.3f}"))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Previous KiCad PCB to compare")
    parser.add_argument("--csv", type=Path, help="Write the per-net comparison")
    args = parser.parse_args()
    if args.csv and not args.baseline:
        parser.error("--csv requires --baseline")
    board = pcbnew.LoadBoard(str(args.pcb))
    tracks, flagged, opens = inspect_board(board)
    counts = sum(flagged.values(), Counter())
    if counts or opens:
        raise SystemExit(f"Dangling track findings: {counts['track']}, dangling vias: {counts['via']}, opens: {opens}")
    print("All copper checked: zero dangling track or via findings and zero opens.")
    if args.baseline:
        previous = pcbnew.LoadBoard(str(args.baseline))
        rows = compare(previous, board, tracks)
        if args.csv:
            with args.csv.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(("Siec", "Pady", "Liczba_padow", "Koncowki_przed", "Przelotki_DRC_przed",
                                 "Koncowki_po", "Przelotki_DRC_po", "Usuniete_segmenty", "Usuniete_przelotki",
                                 "Skorygowane_segmenty", "Ubytek_dlugosci_mm"))
                writer.writerows(rows)
        print(f"Verified continuous copper and {sum(row[2] for row in rows)} pads on {len(rows)} cleaned nets.")


if __name__ == "__main__":
    main()
