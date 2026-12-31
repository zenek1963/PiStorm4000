"""Generate the nominal HCTL socket envelope, mounted without pickup cap, in mm."""
from pathlib import Path
import cadquery as cq

root = Path(__file__).resolve().parents[2]
path = root / 'Hardware/Pistorm4000.3dshapes/GPIO_HCTL_PM254_2x20.step'
columns = [(n - 9.5) * 2.54 for n in range(20)]
openings = [(x, y) for x in columns for y in (-1.27, 1.27)]
# Recesses represent entry locations only. Spring profiles are not dimensioned.
body = (cq.Workplane('XY').rect(51.20, 5.00).extrude(8.50)
        .faces('>Z').workplane().pushPoints(openings).rect(1.05, 1.05)
        .cutBlind(-6.5).translate((0, 0, .60)))
assembly = cq.Assembly(name='HCTL_PM254_2_20_S_8p5')
assembly.add(body, name='Housing', color=cq.Color(.12, .12, .13))
for col, x in enumerate(columns):
    for side in (-1, 1):
        outline = [(side * y, z) for y, z in
                   [(1.27, 1.0), (1.27, .38), (1.65, 0), (3.55, 0),
                    (3.55, .40), (1.81, .40), (1.67, .54), (1.67, 1.0)]]
        tail = cq.Workplane('YZ', origin=(x-.32, 0, 0)).polyline(outline).close().extrude(.64)
        assembly.add(tail, name=f'Tail_{col}_{side}', color=cq.Color(.73, .72, .68))
assembly.save(str(path))
box = cq.importers.importStep(str(path)).val().BoundingBox()
for actual, target in [(box.zmin, 0), (box.zmax, 9.10), (box.xlen, 51.20), (box.ylen, 7.10)]:
    assert abs(actual-target) < .001
