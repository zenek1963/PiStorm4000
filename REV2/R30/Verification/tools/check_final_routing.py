"""Verify the supply switch, 1.8 V intermediate rail and buffered bus-cycle permit."""
import argparse
import csv
import json
from pathlib import Path

import pcbnew

from check_bus_controls import inspect


ROOT = Path(__file__).resolve().parents[2]
GATE = "P32SRC_NetQ1_1"
SUPPLY = "P4_CORE_PRE1V8"
PERMIT = "P4_PERMIT_RAW"
PADS = {
    GATE: ("R2.1", "Q1.1", "Q2.3"),
    SUPPLY: ("L1.2", "C602.1", "U29.6", "C329.1", "U13.9", "U13.10"),
    PERMIT: ("U20.20", "R344.1", "U24.5"),
    "P4_CORE_BUCK_SW": ("U29.7", "L1.1"),
    "P4_NEW_CYCLE_PERMIT": ("U24.6", "U1.137", "R342.1", "EXT.2"),
    "P32SRC_NetQ2_1": ("R19.1", "Q2.1"),
}


def pad(board, terminal):
    ref, number = terminal.split(".")
    return board.FindFootprintByReference(ref).FindPadByNumber(number)


def check_power_path(board):
    # All six power pads are on F.Cu. Join wide traces through pad copper and
    # plated vias, including traces which terminate off-centre inside a pad.
    graph = {}
    def connect(first, second):
        graph.setdefault(first, set()).add(second)
        graph.setdefault(second, set()).add(first)

    copper = [t for t in board.GetTracks() if t.GetNetname() == SUPPLY]
    vias = {tuple(t.GetPosition()) for t in copper if isinstance(t, pcbnew.PCB_VIA)}
    pads = {ref: pad(board, ref) for ref in PADS[SUPPLY]}
    for t in copper:
        if isinstance(t, pcbnew.PCB_VIA) or t.GetWidth() < pcbnew.FromMM(0.35):
            continue
        layer = t.GetLayer()
        start, end = t.GetStart(), t.GetEnd()
        connect((layer, *start), (layer, *end))
        for point in (start, end):
            node = (layer, *point)
            if tuple(point) in vias:
                connect(node, ("via", *point))
            for ref, terminal in pads.items():
                if terminal.IsOnLayer(layer) and terminal.HitTest(point):
                    connect(node, ref)
    reached = {"L1.2"}
    todo = list(reached)
    while todo:
        for neighbour in graph.get(todo.pop(), ()):
            if neighbour not in reached:
                reached.add(neighbour)
                todo.append(neighbour)
    for ref in ("C602.1", "C329.1", "U13.9", "U13.10"):
        if ref not in reached:
            raise SystemExit(f"No continuous 0.35 mm or wider supply path from L1.2 to {ref}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    current, opens = inspect(args.pcb, PADS)
    if any(current.values()) or opens:
        raise SystemExit(f"Remaining gaps by target or adjacent net: {current}; whole board: {opens}")
    previous = inspect(args.baseline, PADS)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    for terminal, net in {"R2.2": "P32SRC_+5", "Q1.2": "P32SRC_+5", "Q1.3": "P32SRC_NetC19_1",
                          "R344.2": "P32SRC_GND", "Q2.2": "P32SRC_GND", "U24.4": "P4_INPUT_OE_N",
                          "U13.1": "P32SRC_VCC_1.2", "U13.2": "P32SRC_VCC_1.2"}.items():
        if pad(board, terminal).GetNetname() != net:
            raise SystemExit(f"Incorrect connection at {terminal}")
    manifest = json.loads((ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    ports = {(r["ref"], r["pin"]): (r["net"], r["port"], r["direction"]) for r in manifest["rows"]}
    if (ports["U20", "20"] != (PERMIT, "fpga_new_cycle_permit", "output")
            or ports["U1", "137"] != ("P4_NEW_CYCLE_PERMIT", "NEW_CYCLE_PERMIT", "input")):
        raise SystemExit("Incorrect CPLD or FPGA cycle-permit assignment")
    check_power_path(board)
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file)
            table.writerow(("Siec", "Pady", "Przerwy_baza", "Przerwy_PCB"))
            for net, pads in PADS.items():
                table.writerow((net, ", ".join(pads), previous.get(net, ""), current[net]))
    print("Q1 gate, 1.8 V intermediate supply, U24 raw and buffered permit verified; "
          "load path >=0.35 mm; whole-board opens: 0")


if __name__ == "__main__":
    main()
