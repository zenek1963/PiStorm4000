"""Generate the Rev.2 JLCPCB machine lists from actual placement and project sourcing."""
import csv
from collections import defaultdict
from pathlib import Path

import pcbnew as k

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "Produkcja/Montaz"
DEST.mkdir(parents=True, exist_ok=True)
board = k.LoadBoard(str(ROOT / "Hardware/Pistorm4000.kicad_pcb"))
with (Path(__file__).parent / "assembly_sources.csv").open(newline="") as stream:
    catalog = {row["Ref"]: row for row in csv.DictReader(stream)}

def write(name, headers, rows):
    with (DEST / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)

def center(footprint, data):
    if data["Datum"].startswith("Verified symmetric"):
        pads = list(footprint.Pads())
        assert len(pads) == 2 and pads[0].GetSize() == pads[1].GetSize()
        coords = [pad.GetPosition() for pad in pads]
        return tuple(sum(getattr(p, axis) for p in coords) / 2e6 for axis in ("x", "y"))
    # Fabrication outlines from the project package audit. Use placed, rotated
    # geometry. The symmetric Fab stroke leaves the centre of its bounds unchanged.
    ids = set(data["ShapeIDs"].split(","))
    selected = [g.GetBoundingBox() for g in footprint.GraphicalItems()
                if g.GetLayer() == k.F_Fab and g.m_Uuid.AsString() in ids]
    assert len(selected) == len(ids), footprint.GetReference()
    x = (min(b.GetLeft() for b in selected) + max(b.GetRight() for b in selected)) / 2e6
    y = (min(b.GetTop() for b in selected) + max(b.GetBottom() for b in selected)) / 2e6
    return (x, y)

manual = {"J1": "HTSW-105-07-G-D", "J3": "171825-4", "J400": "8817-200-170S-F",
          "JTAG1": "", "JTAG2": ""}
bom = defaultdict(list)
cpl, inventory = [], []
for f in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
    ref, val = f.GetReference(), f.GetValue()
    pkg = f.GetFPIDAsString().split(":", 1)[1]
    attr = f.GetAttributes()
    side = "Bottom" if f.IsFlipped() else "Top"
    mpn, lcsc = "", ""
    if attr & k.FP_DNP:
        method = "DNP"
    elif attr & k.FP_EXCLUDE_FROM_BOM:
        method = "Mechanical"
    elif attr & k.FP_THROUGH_HOLE:
        method, mpn = "THT manual", manual[ref]
    else:
        d = catalog[ref]
        assert attr & k.FP_SMD and not attr & k.FP_EXCLUDE_FROM_POS_FILES
        assert (val, pkg, side) == (d["Value"], d["Package"], "Top"), ref
        method, mpn, lcsc = "SMT", d["MPN"], d["LCSC"]
        bom[(val, pkg, mpn, lcsc)].append(ref)
        x, y = center(f, d)
        origin = f.GetPosition()
        expected = (24.13, -1.27) if ref == "J2" else (0, 0)
        assert max(abs(x - origin.x / 1e6 - expected[0]), abs(y - origin.y / 1e6 - expected[1])) < 0.011, ref
        cpl.append([ref, f"{x:.4f}", f"{-y:.4f}", side, f"{f.GetOrientationDegrees() % 360:.3f}"])
    inventory.append([ref, val, pkg, side, method, mpn, lcsc])
assert {r[0] for r in cpl} == set(catalog)
assert {r[0] for r in inventory if r[4] == "THT manual"} == set(manual)
assert [r[0] for r in inventory if r[4] == "DNP"] == ["R345"]
write("BOM_JLCPCB_R37.csv", ["Comment","Designator","Footprint","Manufacturer Part Number","LCSC Part #"],
      ([v, ",".join(refs), p, m, c] for (v,p,m,c), refs in sorted(bom.items())))
write("CPL_JLCPCB_R37.csv", ["Designator","Mid X","Mid Y","Layer","Rotation"], cpl)
write("BOM_ALL_R37.csv", ["Designator","Comment","Footprint","Side","Assembly","MPN","LCSC Part #"], inventory)
print(f"{len(cpl)} SMT placements, {len(bom)} BOM groups, {len(manual)} hand-fitted connectors")
