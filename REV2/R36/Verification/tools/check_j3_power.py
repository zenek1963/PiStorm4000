"""Check the FDD input on saved, zone-filled PCB copper using KiCad 10."""
from pathlib import Path
import pcbnew as k

board = k.LoadBoard(str(Path(__file__).resolve().parents[2] / "Hardware/Pistorm4000.kicad_pcb"))
header = board.FindFootprintByReference("J3")
pi = board.FindFootprintByReference("J2")
con = board.GetConnectivity()
con.RecalculateRatsnest()
assert con.GetUnconnectedCount(False) == 0
assert not header.IsFlipped() and header.GetAttributes() & k.FP_THROUGH_HOLE
assert any(isinstance(g, k.PCB_TEXT) and g.GetLayer() == k.F_SilkS and
           g.GetText() == "MOLEX Pi4/5" for g in header.GraphicalItems())
for number, net, pi_pins, planes in [
    ("1", "P32SRC_+5", ("2", "4"), {"In3.Cu"}),
    ("2", "P32SRC_GND", ("6", "9", "14", "20", "25", "30", "34", "39"), {"In1.Cu", "In4.Cu"}),
    ("3", "P32SRC_GND", ("6", "9", "14", "20", "25", "30", "34", "39"), {"In1.Cu", "In4.Cu"}),
]:
    pad = header.FindPadByNumber(number)
    assert pad.GetNetname() == net and pad.GetLocalZoneConnection() == k.ZONE_CONNECTION_FULL
    joined = {obj.m_Uuid.AsString() for obj in con.GetConnectedItems(pad)}
    assert all(pi.FindPadByNumber(n).m_Uuid.AsString() in joined for n in pi_pins)
    filled = {board.GetLayerName(layer) for z in board.Zones() if z.GetNetname() == net
              for layer in z.GetLayerSet().Seq() if z.GetFilledPolysList(layer).Contains(pad.GetPosition())}
    assert filled == planes
unused = header.FindPadByNumber("4")
assert unused.GetNetname() == "unconnected-(J3-12V_NC-Pad4)"
assert all(obj.m_Uuid == unused.m_Uuid for obj in con.GetConnectedItems(unused))
print("J3.1 to both Pi +5 V pins through In3.Cu; both ground pins to In1.Cu/In4.Cu; J3.4 isolated.")
