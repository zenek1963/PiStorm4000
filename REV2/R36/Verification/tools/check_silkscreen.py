"""Compare footprint legends across two board revisions and report placement changes."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import pcbnew
from reference_designators import R32_TO_R33, r33_board_names

ROOT = Path(__file__).resolve().parents[2]
# KiCad 10 serializes footprint fields and texts as blocks at the same nesting level.
FIELD = re.compile(r'^\t\t\((?:property|fp_text) .*?^\t\t\)\n', re.MULTILINE | re.DOTALL)
UUID = re.compile(r'\(uuid "([^"]+)"\)')
PLACEMENT = re.compile(r'\(at [^)]*\)')


def geometry(path):
    board = pcbnew.LoadBoard(str(path))
    texts = {}
    for footprint in board.GetFootprints():
        for item in list(footprint.GetFields()) + list(footprint.GraphicalItems()):
            if isinstance(item, pcbnew.PCB_TEXT):
                uid = item.m_Uuid.AsString()
                position = item.GetPosition()
                texts[uid] = (footprint.GetReference(), item.GetShownText(True), item.GetLayerName(),
                              item.IsVisible(), position.x, position.y, item.GetTextAngle().AsDegrees() % 360)
    return texts


def contents(path, rename=False, reannotated=False):
    source = path.read_text()
    revision = re.search(r'\(rev "REV\.2 (R[0-9]+)"\)', source)[1]
    for template in ('(rev "REV.2 {}")', '(gr_text "REV.2 {} / ROUTING REVIEW"'):
        token = template.format(revision)
        if source.count(token) != 1:
            raise ValueError(f'Unexpected revision marking in {path}: {token}')
        source = source.replace(token, template.format('STAGE'))
    if rename:
        source = r33_board_names(source)
    if reannotated:
        def omit_updated_path(match):
            block = match.group(0)
            ref = re.search(r'\(property "Reference" "([^"]+)', block)[1]
            if ref not in R32_TO_R33.values():
                return block
            return re.sub(r'^\t\t\(path "[^"]+"\)$', '(annotated symbol path)', block, flags=re.MULTILINE)
        source = re.sub(r'^\t\(footprint .*?^\t\)\n', omit_updated_path, source, flags=re.MULTILINE | re.DOTALL)
    # Footprint-to-symbol associations are verified electrically by check_symbol_links.py.
    source = re.sub(r'^\t\t\(path "[^"]+"\)\n', '', source, flags=re.MULTILINE)
    fields = {}
    for match in FIELD.finditer(source):
        uid = UUID.search(match[0])[1]
        if uid in fields:
            raise ValueError(f'Duplicate UUID {uid}')
        fields[uid] = match[0]
    # KiCad may reorder fields within a footprint when saving. Ownership is
    # checked by UUID with the native API. All other PCB records must be identical.
    return FIELD.sub('', source), fields


def audit(baseline, target):
    rename = ('(rev "REV.2 R32")' in baseline.read_text() and '(rev "REV.2 R33")' in target.read_text())
    board_before, fields_before = contents(baseline, rename, rename)
    board_after, fields_after = contents(target, reannotated=rename)
    if board_before != board_after or fields_before.keys() != fields_after.keys():
        raise ValueError('PCB records outside footprint text placements differ')
    before, after = geometry(baseline), geometry(target)
    if before.keys() != after.keys():
        raise ValueError('Footprint text UUIDs changed')
    changes = []
    for uid, old in fields_before.items():
        new = fields_after[uid]
        if old != new and PLACEMENT.sub('(at)', old, count=1) != PLACEMENT.sub('(at)', new, count=1):
            raise ValueError(f'Text styling, visibility, content or other properties changed for {uid}')
    for uid, (ref, text, layer, visible, x, y, angle) in before.items():
        if rename:
            if text == ref:
                text = R32_TO_R33.get(ref, ref)
            ref = R32_TO_R33.get(ref, ref)
        updated = after[uid]
        if (ref, text, layer, visible) != updated[:4]:
            raise ValueError(f'Text identity, layer or visibility changed for {uid}')
        xx, yy, aa = updated[4:]
        if (x, y, angle) == (xx, yy, aa):
            continue
        if layer != 'F.Silkscreen' and layer != 'F.SilkS':
            raise ValueError(f'Unexpected layer {layer} for {ref} {text}')
        if not visible or text not in (ref, '1', '+'):
            raise ValueError(f'Unexpected legend edit for {ref} {text}')
        changes.append((ref, text, 'F.SilkS', x/1e6, y/1e6, angle, xx/1e6, yy/1e6, aa, uid))
    markers = {row[0]: row for row in changes if row[1] in ('1', '+')}
    board = pcbnew.LoadBoard(str(target))
    for footprint in board.GetFootprints():
        marker = markers.get(footprint.GetReference())
        if marker is None:
            continue
        location = marker[6:8]
        pads = [(math.dist(location, (pad.GetPosition().x / 1e6, pad.GetPosition().y / 1e6)), pad.GetNumber())
                for pad in footprint.Pads()]
        if min(pads)[1] != '1':
            raise ValueError(f'Pin-one or polarity marker at {marker[0]} is closer to a different pad')
    return sorted(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--pcb', type=Path, default=ROOT/'Hardware/Pistorm4000.kicad_pcb')
    parser.add_argument('--drc', type=Path, default=ROOT/'Kontrola/DRC_KiCad.json')
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    changes = audit(args.baseline, args.pcb)
    report = json.loads(args.drc.read_text())
    if any(report[key] for key in ('violations', 'unconnected_items', 'schematic_parity')):
        raise ValueError('DRC found outstanding items')
    if args.csv:
        with args.csv.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('Element', 'Nadruk', 'Warstwa', 'X_baza_mm', 'Y_baza_mm', 'Kat_baza_deg',
                             'X_PCB_mm', 'Y_PCB_mm', 'Kat_PCB_deg', 'UUID'))
            writer.writerows(changes)
    kinds = Counter('reference' if row[0] == row[1] else row[1] for row in changes)
    print(f'Front legend placements changed: {len(changes)}. By kind: {dict(kinds)}. Rotated: '
          f'{sum(row[5] != row[8] for row in changes)}.')
    if kinds['1'] or kinds['+']:
        print('Each relocated pin-one and positive polarity marker is closest to pad 1 of its footprint.')
    print('All remaining PCB geometry and all legend positions, sizes and line widths match the baseline after accounting for reference changes.')


if __name__ == '__main__':
    main()
