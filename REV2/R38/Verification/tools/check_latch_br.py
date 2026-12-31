"""Verify the address-latch strobe and both sides of the bus-request buffer."""
import argparse
import csv
import heapq
from collections import defaultdict
from pathlib import Path

import pcbnew

from check_bus_controls import inspect


ROOT = Path(__file__).resolve().parents[2]
LATCH = "P32SRC_ADDR_LE"
REQUEST = "P32SRC_BR"
KEL_REQUEST = "P32SRC_P111"
NETS = {
    LATCH: ["U1.89", "U8.11", "U9.11", "U10.11", "U11.11"],
    REQUEST: ["U22.7", "U1.112", "U20.6"],
    KEL_REQUEST: ["J400.25", "U22.13"],
}


def path_lengths(board, net, pins):
    """Shortest track-centreline paths from the first pad. Via barrel lengths are excluded."""
    edges = defaultdict(list)

    def connect(first, second, length):
        edges[first].append((second, length))
        edges[second].append((first, length))

    for track in board.GetTracks():
        if track.GetNetname() != net:
            continue
        x, y = track.GetStart()
        if isinstance(track, pcbnew.PCB_VIA):
            for layer in track.GetLayerSet().Seq():
                if pcbnew.IsCopperLayer(layer) and layer != pcbnew.F_Cu:
                    connect((x, y, pcbnew.F_Cu), (x, y, layer), 0)
        else:
            layer = track.GetLayer()
            connect((x, y, layer), (*track.GetEnd(), layer), track.GetLength())

    def node(pin):
        ref, number = pin.split(".")
        pad = board.FindFootprintByReference(ref).FindPadByNumber(number)
        return (*pad.GetPosition(), pcbnew.F_Cu)

    source = node(pins[0])
    lengths = {source: 0}
    queue = [(0, source)]
    while queue:
        distance, here = heapq.heappop(queue)
        if lengths[here] < distance:
            continue
        for other, length in edges[here]:
            candidate = distance + length
            if candidate < lengths.get(other, float("inf")):
                lengths[other] = candidate
                heapq.heappush(queue, (candidate, other))
    return {pin: lengths[node(pin)] / 1e6 for pin in pins[1:]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Optional reference board")
    parser.add_argument("--csv", type=Path, help="Write pad sets and connectivity results")
    parser.add_argument("--lengths", type=Path, help="Write all four strobe path lengths")
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, NETS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper: {gaps}")
    previous = inspect(args.baseline, NETS)[0] if args.baseline else {}
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Siec", "Pady", "Przerwy_baseline", "Przerwy_current"))
            for net, pads in NETS.items():
                writer.writerow((net, ", ".join(pads), previous.get(net, ""), gaps[net]))
    lengths = path_lengths(pcbnew.LoadBoard(str(args.pcb)), LATCH, NETS[LATCH])
    if args.lengths:
        with args.lengths.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Od", "Do", "Dlugosc_sciezek_mm_bez_przelotek"))
            for pin, length in lengths.items():
                writer.writerow(("U1.89", pin, f"{length:.3f}"))
    for pin, length in lengths.items():
        print(f"U1.89 to {pin}: {length:.3f} mm")
    print(f"LE and BR continuity confirmed. Whole-board opens: {opens}")


if __name__ == "__main__":
    main()
