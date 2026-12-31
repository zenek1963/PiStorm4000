"""Verify both buffer channels from KEL to the FPGA and CPLD, and measure the clock tree."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import pcbnew

from check_bus_controls import inspect

ROOT = Path(__file__).resolve().parents[2]
CLOCK = "P32SRC_CPU_CLK"
NETS = {
    "P4000_KEL_CPUCLK_EXP": ["J400.135", "U30.1"],
    CLOCK: ["U30.6", "U1.124", "U20.22"],
    "P32SRC_P94": ["J400.29", "U22.8"],
    "P32SRC_BERR": ["U22.12", "U1.102", "U20.14"],
}


def clock_tree(board):
    """Trace centreline length and traversed vias on the physical tree, excluding barrel length."""
    traces = [track for track in board.GetTracks() if track.GetNetname() == CLOCK]
    vias = {tuple(track.GetStart()) for track in traces if isinstance(track, pcbnew.PCB_VIA)}
    graph = defaultdict(list)

    def vertex(point, layer):
        position = tuple(point)
        return (*position, -1 if position in vias else layer)

    for track in traces:
        if isinstance(track, pcbnew.PCB_VIA):
            if track.GetViaType() != pcbnew.VIATYPE_THROUGH:
                raise ValueError("Check clock layer transitions for a non-through via")
            continue
        a = vertex(track.GetStart(), track.GetLayer())
        b = vertex(track.GetEnd(), track.GetLayer())
        graph[a].append((b, track.GetLength()))
        graph[b].append((a, track.GetLength()))

    def pad_node(name):
        ref, pin = name.split(".")
        pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
        return vertex(pad.GetPosition(), pcbnew.F_Cu)

    source, *receivers = NETS[CLOCK]
    terminals = {pad_node(pin) for pin in NETS[CLOCK]}
    if {node for node, edges in graph.items() if len(edges) == 1} != terminals:
        raise ValueError("Unexpected clock stub or unterminated receiver")
    root = pad_node(source)
    lengths = {root: (0, 0)}
    pending = [(root, None)]
    while pending:
        node, parent = pending.pop()
        length, count = lengths[node]
        for neighbour, segment in graph[node]:
            if neighbour == parent:
                continue
            if neighbour in lengths:
                raise ValueError("Clock tree contains a loop")
            lengths[neighbour] = (length + segment, count + (neighbour[:2] in vias))
            pending.append((neighbour, node))
    if len(lengths) != len(graph):
        raise ValueError("Isolated clock copper")
    return [(source, pin, *lengths[pad_node(pin)]) for pin in receivers]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--lengths", type=Path)
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, NETS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected copper: {gaps}")
    previous = inspect(args.baseline, NETS)[0] if args.baseline else {}
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Siec", "Pady", "Przerwy_baza", "Przerwy_PCB"))
            for net, pads in NETS.items():
                writer.writerow((net, ", ".join(pads), previous.get(net, ""), gaps[net]))

    board = pcbnew.LoadBoard(str(args.pcb))
    measured = [(src, dst, f"{length / 1e6:.3f}", vias)
                for src, dst, length, vias in clock_tree(board)]
    if args.lengths:
        with args.lengths.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Od", "Do", "Dlugosc_sciezek_mm_bez_przelotek", "Przelotki_na_drodze"))
            writer.writerows(measured)
    for src, dst, length, vias in measured:
        print(f"{src} to {dst}: {length} mm, {vias} vias")
    print(f"Both buffered channels have full continuity. Whole-board opens: {opens}")


if __name__ == "__main__":
    main()
