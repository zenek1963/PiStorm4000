"""Check the KEL and EXT terminals and their copper using KiCad 10 pcbnew."""

import argparse
from collections import defaultdict
from pathlib import Path

import pcbnew


ROOT = Path(__file__).resolve().parents[2]
GROUND = "P32SRC_GND"
SUPPLY = "P32SRC_VCC"
EXT_SIGNALS = {
    "1": "P4_HOLD_REQ",
    "2": "P4_NEW_CYCLE_PERMIT",
    "3": "P4_QUIESCENT_ACK",
    "4": "P4_FPGA_READY",
    "5": "P4_FPGA_POWER_GOOD",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=ROOT / "Hardware/Pistorm4000.kicad_pcb")
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    connectivity = board.GetConnectivity()
    connectivity.RecalculateRatsnest()
    pads = {}
    pads_by_net = defaultdict(set)
    tracks_by_net = defaultdict(set)
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            if pad.GetNumber():
                pads[(footprint.GetReference(), pad.GetNumber())] = pad
                pads_by_net[pad.GetNetname()].add(pad.m_Uuid.AsString())
    for track in board.GetTracks():
        tracks_by_net[track.GetNetname()].add(track.m_Uuid.AsString())

    kel = {}
    ground_pins = set()
    for (ref, _), pad in pads.items():
        if ref != "J400":
            continue
        net = pad.GetNetname()
        if net == GROUND:
            ground_pins.add(pad.m_Uuid.AsString())
        elif net and not net.startswith("unconnected-"):
            kel[net] = pad

    def connected(pad):
        return {pad.m_Uuid.AsString()} | {
            item.m_Uuid.AsString() for item in connectivity.GetConnectedItems(pad)
        }

    def complete(pad):
        net = pad.GetNetname()
        return (pads_by_net[net] | tracks_by_net[net]) <= connected(pad)

    errors = []
    complete_kel = 0
    single_pad = sum(len(pads_by_net[net]) == 1 for net in kel)
    for net, pad in sorted(kel.items()):
        if complete(pad):
            complete_kel += 1
        else:
            errors.append(f"KEL open: {net}")
    if len(kel) != 137 or single_pad != 16:
        errors.append("Unexpected number of KEL nets")

    ext = {pin: pad for (ref, pin), pad in pads.items() if ref == "EXT"}
    if set(ext) != {str(pin) for pin in range(1, 11)}:
        raise SystemExit("EXT pin count or numbering differs from the schematic")
    for pin, net in EXT_SIGNALS.items():
        if ext[pin].GetNetname() != net or len(pads_by_net[net]) != 4 or not complete(ext[pin]):
            errors.append(f"EXT.{pin} open or incorrect net: {net}")
    if len(ground_pins) != 45 or ext["9"].GetNetname() != GROUND or not ground_pins <= connected(ext["9"]):
        errors.append("EXT.9 or KEL ground pins disconnected")
    if ext["10"].GetNetname() != SUPPLY or pads[("U12", "1")].m_Uuid.AsString() not in connected(ext["10"]):
        errors.append("EXT.10 disconnected from U12 3.3 V output")
    for pin in ("6", "7", "8"):
        net = ext[pin].GetNetname()
        if net != f"unconnected-(EXT-PIN{pin}-Pad{pin})" or len(pads_by_net[net]) != 1 or tracks_by_net[net]:
            errors.append(f"EXT.{pin} must be NC")
    print(f"KEL: {complete_kel}/{len(kel)} nets without gaps; {single_pad} have one pad in the netlist")
    print(f"Board airwires: {connectivity.GetUnconnectedCount(False)}")
    if errors:
        raise SystemExit("\n".join(errors))
    print("EXT: 5/5 signals, ground and 3.3 V connected; pins 6–8 NC")


if __name__ == "__main__":
    main()
