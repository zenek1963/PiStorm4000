"""Measure the ground, +5 V, +3.3 V and +1.2 V distribution on a saved, zone-filled KiCad board."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from reference_designators import R32_TO_R33

import pcbnew


ROOT = Path(__file__).resolve().parents[2]
GND = "P32SRC_GND"
PLUS5 = "P32SRC_+5"
IO_SUPPLY = "P32SRC_VCC"
CORE_SUPPLY = "P32SRC_VCC_1.2"
REFERENCES = {
    GND: ("J400.2",),
    PLUS5: ("R379.2",),
    IO_SUPPLY: ("U12.1", "U12.2"),
    CORE_SUPPLY: ("U13.1", "U13.2"),
}
LEGACY_PADS = {GND: 237, PLUS5: 104, IO_SUPPLY: 86, CORE_SUPPLY: 35}
HEADER_PINS = {GND: {6, 9, 14, 20, 25, 30, 34, 39}, PLUS5: {2, 4}}


def expected_pads(board):
    counts = LEGACY_PADS.copy()
    if board.FindFootprintByReference("J3"):
        counts[GND] += 2
        counts[PLUS5] += 1
    return counts

def inspect(path):
    board = pcbnew.LoadBoard(str(path))
    con = board.GetConnectivity()
    con.RecalculateRatsnest()
    pads = {}
    rails = defaultdict(list)
    aliases = R32_TO_R33 if board.GetTitleBlock().GetRevision() == "REV.2 R32" else {}
    for footprint in board.GetFootprints():
        reference = aliases.get(footprint.GetReference(), footprint.GetReference())
        for pad in footprint.Pads():
            if pad.GetNumber():
                ref = f"{reference}.{pad.GetNumber()}"
                pads[ref] = pad
                rails[pad.GetNetname()].append(ref)

    def connected(pad):
        return {pad.m_Uuid.AsString()} | {
            item.m_Uuid.AsString() for item in con.GetConnectedItems(pad)
        }

    results = {}
    detached = {}
    for net, sources in REFERENCES.items():
        source = sources[0]
        if len(rails[net]) != expected_pads(board)[net] or any(pads[ref].GetNetname() != net for ref in sources):
            raise ValueError(f"{net}: check the pin map and source {source}")
        joined = connected(pads[source])
        if any(pads[ref].m_Uuid.AsString() not in joined for ref in sources):
            raise ValueError(f"{net}: source pads are disconnected")
        for ref in rails[net]:
            results[ref] = (net, ", ".join(sources), pads[ref].m_Uuid.AsString() in joined)
        detached[net] = [track.m_Uuid.AsString() for track in board.GetTracks()
                         if track.GetNetname() == net and track.m_Uuid.AsString() not in joined]
        gpio = {int(ref.split(".")[1]) for ref in rails[net] if ref.startswith("J2.")}
        if gpio != HEADER_PINS.get(net, set()):
            raise ValueError(f"Unexpected Raspberry Pi header pin map for {net}: {gpio}")

    if sum(p.startswith("J400.") for p in rails[GND]) != 45:
        raise ValueError("Check KEL ground pin count")
    feeds = {}
    for net, refs in rails.items():
        if not net.startswith("KEL_5V_PIN"):
            continue
        pin = int(net.removeprefix("KEL_5V_PIN"))
        contact = f"J400.{pin}"
        resistor_pins = [r for r in refs if r.endswith(".1") and r.startswith("R")]
        if len(refs) != 2 or contact not in refs or len(resistor_pins) != 1:
            raise ValueError(f"{net}: unexpected feed endpoints {refs}")
        incoming = resistor_pins[0]
        resistor = incoming.split(".")[0]
        outgoing = resistor + ".2"
        if pads[incoming].GetParentFootprint().GetValue() != "0R27" or pads[outgoing].GetNetname() != PLUS5:
            raise ValueError(f"{resistor}: check the series resistor and bus connection")
        incoming_ok = pads[incoming].m_Uuid.AsString() in connected(pads[contact])
        feeds[pin] = (incoming, outgoing, incoming_ok and results[outgoing][2])
    if len(feeds) != 24:
        raise ValueError("Check the 24 individual KEL +5 V contacts")
    return results, feeds, detached, con.GetUnconnectedCount(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    parser.add_argument("--baseline", type=Path, help="Optional reference board for comparison")
    parser.add_argument("--csv", type=Path, help="Write the GND and +5 V per-pad report")
    parser.add_argument("--regulator-csv", type=Path, help="Write the +3.3 V and +1.2 V per-pad report")
    parser.add_argument("--feeds", type=Path, help="Write the individual +5 V KEL feeds")
    args = parser.parse_args()
    measured, feeds, detached, opens = inspect(args.pcb)
    baseline = inspect(args.baseline)[0] if args.baseline else {}
    for destination, nets in ((args.csv, (GND, PLUS5)), (args.regulator_csv, (IO_SUPPLY, CORE_SUPPLY))):
        if destination is None:
            continue
        with destination.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Pad", "Siec", "Punkt_odniesienia", "Ciaglosc_poprzednia", "Ciaglosc_biezaca"))
            for ref in sorted(measured, key=lambda r: (r.split(".")[0], int(r.split(".")[1]))):
                net, source, ok = measured[ref]
                if net not in nets:
                    continue
                previous = ("TAK" if baseline[ref][2] else "NIE") if ref in baseline else ""
                writer.writerow((ref, net, source, previous, "TAK" if ok else "NIE"))
    if args.feeds:
        with args.feeds.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("Styk_J400", "Pad_od_KEL", "Pad_do_szyny_5V", "Obie_strony_polaczone"))
            for pin, (incoming, outgoing, ok) in sorted(feeds.items()):
                writer.writerow((pin, incoming, outgoing, "TAK" if ok else "NIE"))
    for rail in REFERENCES:
        total = sum(net == rail for net, _, _ in measured.values())
        count = sum(net == rail and ok for net, _, ok in measured.values())
        print(f"{rail}: {count}/{total} pads; {len(detached[rail])} disconnected copper items")
    print(f"KEL +5 V resistor feeds: {sum(v[2] for v in feeds.values())}/24")
    print(f"Whole-board unconnected items: {opens}")
    if not all(v[2] for v in measured.values()) or not all(v[2] for v in feeds.values()) or any(detached.values()):
        raise SystemExit("Board power distribution is incomplete")


if __name__ == "__main__":
    main()
