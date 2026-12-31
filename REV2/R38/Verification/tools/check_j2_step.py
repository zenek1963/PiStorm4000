"""Measure the assembled socket against all 40 Pi pins and four standoffs."""
import json
from pathlib import Path
import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]

def shape(component):
    return component.obj.located(component.loc)

def main():
    pi = cq.Assembly.load(str(ROOT / '3D/Pi3Aplus_HPI1_13mm.step'))
    socket = cq.Assembly.load(str(ROOT / 'Hardware/Pistorm4000.3dshapes/GPIO_HCTL_PM254_2x20.step'))
    # Both bodies share HPI1 as the assembled reference. J2 is 29 mm to its right.
    housing = shape(socket.objects['Housing']).translate(cq.Vector(29, 0, 0))
    header = shape(pi.objects['factory_header_15'])
    board = shape(pi.objects['PCB_1']).BoundingBox()
    pins = [shape(part) for part in pi.children if part.name.startswith('pin_')]
    posts = [shape(part).BoundingBox() for part in pi.children if part.name.startswith('M2p5_standoff_')]
    centres = {(round(29 + (col - 9.5) * 2.54, 3), row) for col in range(20) for row in (-1.27, 1.27)}
    mouth = housing.BoundingBox().zmax
    insertions = []
    assert len(pins) == len(centres) == 40
    for pin in pins:
        box = pin.BoundingBox()
        centre = (round((box.xmax + box.xmin) / 2, 3), round((box.ymax + box.ymin) / 2, 3))
        centres.remove(centre)
        insertions.append(round(mouth - box.zmin, 3))
        assert pin.intersect(housing).Volume() < 1e-6
    assert not centres and set(insertions) == {4.60}
    gap = round(header.distance(housing), 3)
    assert gap == 1.41
    assert len(posts) == 4 and abs(board.zmin - 13) < 1e-5
    assert all(abs(p.zmax - board.zmin) < 1e-5 and abs(p.zmin) < 1e-5 for p in posts)
    report = {
        'anchor_PCB_mm': [122.5, 9.5], 'spacer_count': len(posts), 'spacer_height_mm': 13,
        'pi_component_face_mm': round(board.zmin, 3), 'J2_mouth_height_mm': round(mouth, 3),
        'pin_engagement_mm': min(insertions), 'aligned_contacts': len(pins),
        'pin_overlap_with_J2_plastic_mm3': 0, 'header_plastic_gap_mm': gap, 'hardware_test': False,
    }
    (ROOT / 'Kontrola/Zlozenie_Pi_R38.json').write_text(json.dumps(report, indent=2) + '\n')
    print(report)

if __name__ == '__main__':
    main()
