"""Verify the relocated U8.18 via and check all through drills against SMT lands."""
from pathlib import Path

import pcbnew as k

pcb = Path(__file__).resolve().parents[2] / "Hardware/Pistorm4000.kicad_pcb"
board = k.LoadBoard(str(pcb))
pads = [(pad, pad.GetBoundingBox()) for fp in board.GetFootprints() for pad in fp.Pads()
        if pad.GetAttribute() == k.PAD_ATTRIB_SMD]
vias = [track for track in board.GetTracks() if isinstance(track, k.PCB_VIA)]
for via in vias:
    center = via.GetPosition()
    radius = via.GetDrillValue() // 2
    circle = k.SHAPE_CIRCLE(center, radius)
    for pad, box in pads:
        if not (box.GetLeft() - radius <= center.x <= box.GetRight() + radius
                and box.GetTop() - radius <= center.y <= box.GetBottom() + radius):
            continue
        for layer in (k.F_Cu, k.B_Cu):
            if via.IsOnLayer(layer) and pad.IsOnLayer(layer):
                assert not pad.GetEffectiveShape(layer).Collide(circle, 0), (
                    via.m_Uuid.AsString(), pad.GetParentFootprint().GetReference(), pad.GetNumber())

via = next(v for v in vias if v.m_Uuid.AsString() == "0a7716f9-9007-4273-8567-df641e5c422d")
pad = board.FindFootprintByReference("U8").FindPadByNumber("18")
assert via.GetNetname() == pad.GetNetname() == "P32SRC_PS23"
assert via.GetPosition() == k.VECTOR2I(k.FromMM(91.35), k.FromMM(78.35))
assert pad.GetBoundingBox().GetTop() < via.GetPosition().y < pad.GetBoundingBox().GetBottom()
center_to_pad = via.GetPosition().x - pad.GetBoundingBox().GetRight()
assert center_to_pad - via.GetWidth(k.F_Cu) // 2 == k.FromMM(1.25)
assert center_to_pad - via.GetDrillValue() // 2 == k.FromMM(1.375)
connected = board.GetConnectivity().GetConnectedItems(pad)
assert any(item.m_Uuid == via.m_Uuid for item in connected)
print(f"{len(vias)} via bores checked. Zero SMT-pad intersections. U8.18 to via copper 1.250 mm.")
