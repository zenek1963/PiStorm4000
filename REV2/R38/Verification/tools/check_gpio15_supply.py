"""Verify Pi GPIO15, the switched input supply, and the capacitor ground returns."""
import argparse
import csv
import json
import heapq
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import pcbnew

from check_bus_controls import inspect


ROOT = Path(__file__).resolve().parents[2]
GPIO = "P32SRC_GPIO15"
SWITCHED = "P32SRC_NetC19_1"
ENDPOINTS = {
    GPIO: ["J2.10", "U1.79"],
    SWITCHED: ["Q1.3", "C19.1", "C21.1", "C328.1", "C601.1",
               "U12.9", "U12.10", "U13.7", "U29.2", "U29.3"],
}


def supply_path(items, first, last, min_width):
    """Measure a path restricted to wide tracks. Count transitions at plated vias."""
    graph = defaultdict(list)
    layer_nodes = defaultdict(set)
    via_positions = set()
    for track in items:
        if isinstance(track, pcbnew.PCB_VIA):
            via_positions.add(tuple(track.GetPosition()))
        elif track.GetWidth() >= pcbnew.FromMM(min_width):
            a = (*track.GetStart(), track.GetLayer())
            b = (*track.GetEnd(), track.GetLayer())
            layer_nodes[a[:2]].add(a)
            layer_nodes[b[:2]].add(b)
            for start, end in ((a, b), (b, a)):
                graph[start].append((end, track.GetLength(), 0))
    for pos in via_positions:
        for a, b in combinations(layer_nodes[pos], 2):
            graph[a].append((b, 0, 1))
            graph[b].append((a, 0, 1))
    start = (*first.GetPosition(), pcbnew.F_Cu)
    goal = (*last.GetPosition(), pcbnew.F_Cu)
    best = {start: (0, 0)}
    queue = [(0, 0, start)]
    while queue:
        nm, transitions, node = heapq.heappop(queue)
        if node == goal:
            return nm / 1e6, transitions
        if best[node] != (nm, transitions):
            continue
        for other, distance, changes in graph[node]:
            cost = (nm + distance, transitions + changes)
            if other not in best or cost < best[other]:
                best[other] = cost
                heapq.heappush(queue, (*cost, other))
    raise SystemExit(f"No continuous power path of width {min_width} mm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Optional reference board")
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--paths", type=Path, help="Write measured wide power traces")
    args = parser.parse_args()
    gaps, opens = inspect(args.pcb, ENDPOINTS)
    if any(gaps.values()):
        raise SystemExit(f"Disconnected target copper: {gaps}")
    previous = inspect(args.baseline, ENDPOINTS)[0] if args.baseline else {}
    board = pcbnew.LoadBoard(str(args.pcb))
    con = board.GetConnectivity()
    con.RecalculateRatsnest()

    def pin(terminal):
        ref, number = terminal.split(".")
        return board.FindFootprintByReference(ref).FindPadByNumber(number)

    def verify_return(net, source, terminals):
        start = pin(source)
        if start.GetNetname() != net:
            raise SystemExit(f"Unexpected reference net on {source}")
        linked = {item.m_Uuid.AsString() for item in con.GetConnectedItems(start)}
        for terminal in terminals:
            pad = pin(terminal)
            if pad.GetNetname() != net or pad.m_Uuid.AsString() not in linked:
                raise SystemExit(f"{terminal} disconnected from {source} ({net})")

    verify_return("P32SRC_+5", "R379.2", ["Q1.2"])
    verify_return("P32SRC_GND", "J400.2", ["C19.2", "C21.2", "C328.2", "C601.2"])

    manifest_file = ROOT / "Design/evidence/v198/firmware/PIN_MANIFEST.json"
    manifest = json.loads(manifest_file.read_text())
    rows = [r for r in manifest["rows"] if r["net"] == GPIO]
    expected = {"ref": "U1", "pin": "79", "port": "PI_D[7]", "direction": "inout",
                "in_pin": "PI_D_IN[7]", "out_pin": "PI_D_OUT[7]", "oe_pin": "PI_D_OE[7]"}
    if len(rows) != 1 or any(rows[0][key] != value for key, value in expected.items()):
        raise SystemExit("GPIO15 differs from the FPGA periphery pin assignment")

    copper = {net: [] for net in ENDPOINTS}
    for track in board.GetTracks():
        if track.GetNetname() in copper:
            copper[track.GetNetname()].append(track)
    paths = []
    for a, b, width in [("Q1.3", "C19.1", .90), ("C19.1", "C601.1", .90),
                        ("C21.1", "C601.1", .75)]:
        length, changes = supply_path(copper[SWITCHED], pin(a), pin(b), width)
        paths.append((a, b, f"{width:.2f}", f"{length:.3f}", changes))
    if args.paths:
        with args.paths.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Od", "Do", "Minimalna_szerokosc_mm", "Dlugosc_sciezek_mm", "Zmiany_warstwy"))
            writer.writerows(paths)
    results = []
    for net, terminals in ENDPOINTS.items():
        vias = sum(isinstance(t, pcbnew.PCB_VIA) for t in copper[net])
        segs = [t for t in copper[net] if not isinstance(t, pcbnew.PCB_VIA)]
        length = sum(t.GetLength() for t in segs) / 1e6
        results.append((net, ", ".join(terminals), previous.get(net, ""), gaps[net],
                        len(segs), vias, f"{length:.3f}"))
        print(f"{net}: {len(terminals)} pads, full continuity, {length:.3f} mm of planar copper")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("Siec", "Pady", "Przerwy_baseline", "Przerwy_current", "Segmenty",
                             "Przelotki", "Suma_dlugosci_segmentow_mm"))
            writer.writerows(results)
    print(f"Q1 source feed, four capacitor returns and PI_D[7] mapping verified; {opens} board opens")


if __name__ == "__main__":
    main()
