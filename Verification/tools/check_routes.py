"""Measure the same pad pairs as V210 and qualify each change of ground reference."""
import collections
import csv
import functools
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from path_graph import NetGraph, LAYERS
import geos_polygons as geos

here = Path(__file__).resolve().parent
board, output = map(lambda value: Path(value).resolve(), sys.argv[1:3])
output.mkdir(parents=True, exist_ok=True)
with (here/'baseline_V210.csv').open() as file:
    rows = list(csv.DictReader(file))
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    (temp/'nets.json').write_text(json.dumps(sorted({r['net'] for r in rows})))
    subprocess.run([sys.executable, here/'export_native_paths.py', board, temp/'native.json', temp/'nets.json'], check=True)
    subprocess.run([sys.executable, here/'export_ground_contacts.py', board, temp/'ground.json.gz'], check=True)
    data = json.loads((temp/'native.json').read_text())
    with gzip.open(temp/'ground.json.gz','rt') as file:
        ground = json.load(file)
assert data['pcb_sha256'] == ground['sha256'] == hashlib.sha256(board.read_bytes()).hexdigest()
assert data['layers'] == LAYERS and not data['signal_zones']
assert all(o['kind'] != 'arc' for o in data['objects'])
objects = {item['uuid']: item for item in data['objects']}
by_net = collections.defaultdict(list)
contacts = collections.defaultdict(list)
for item in objects.values():
    by_net[item['net']].append(item)
for ua, ub, layer in data['native_contacts']:
    contacts[objects[ua]['net']].append((ua, ub, layer))
graphs = {net: NetGraph(items, contacts[net]) for net, items in by_net.items()}
for graph in graphs.values():
    graph.validate_topology()
def geometry(arr):
    return geos.unary_union([geos.Polygon(q['shell'], q['holes']) for q in arr])
planes = {k:geometry(v) for k,v in ground['planes'].items()}
qualified = []
for item in ground['ground_contacts']:
    for layer, plane in planes.items():
        ring = geometry(item['metal'][layer])
        if ring.area <= 0 or (not plane.covers(ring) and ring.area-ring.difference(plane).area < .0003):
            break
    else:
        qualified.append(item)
@functools.lru_cache(None)
def nearest(x, y):
    contact = min(qualified, key=lambda c:math.dist((x,y),c['xy']))
    return contact['uuid'], math.dist((x,y),contact['xy'])
reference = {'F.Cu':'In1.Cu', 'In2.Cu':'In1.Cu', 'In3.Cu':'In4.Cu', 'B.Cu':'In4.Cu'}
transitions = {}
for row in rows:
    route = graphs[row['net']].path(tuple(row['source'].split('.')),tuple(row['receiver'].split('.')))
    assert route['connected']
    row['V211_mm'] = round(route['shortest_route_mm'],6)
    row['V211_vias'] = route['route_via_count']
    row['shorter_by_mm'] = round(float(row['mm'])-row['V211_mm'],6)
    edges = route['path_edges']
    for (kind, uid), group in itertools.groupby(enumerate(edges), lambda p:(p[1]['kind'],p[1]['uuid'] if p[1]['kind']=='barrel' else None)):
        run=list(group)
        if kind!='barrel':
            continue
        a, b = edges[run[0][0]-1]['layer'], edges[run[-1][0]+1]['layer']
        if reference[a] == reference[b]:
            continue
        point = objects[uid]['pos']
        contact, distance = nearest(*point)
        transitions[uid] = {'net':row['net'],'xy':point,'nearest_ground':contact,'mm':round(distance,6)}
with (output/'routes_V210_V211.csv').open('w') as file:
    writer=csv.DictWriter(file,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
kel = [r for r in rows if r['group']=='KEL-first']
unique = {(r['net'],*sorted([r['source'],r['receiver']])):r for r in rows}
report = {'pcb_sha256':data['pcb_sha256'],'pair_records':len(rows),'unique_pairs':len(unique),
          'improved_unique_pairs':sum(r['shorter_by_mm']>.001 for r in unique.values()),
          'longer_unique_pairs':[r for r in unique.values() if r['shorter_by_mm']<-.001],
          'KEL_first':len(kel),'KEL_shorter_count':sum(r['shorter_by_mm']>.001 for r in kel),
          'KEL_net_reduction_mm':round(sum(r['shorter_by_mm'] for r in kel),6),
          'KEL_over_101_6_before':sum(float(r['mm'])>101.6 for r in kel),
          'KEL_over_101_6_after':sum(r['V211_mm']>101.6 for r in kel),
          'KEL_max_mm':max(r['V211_mm'] for r in kel), 'qualified_ground_contacts':len(qualified),
          'reference_change_vias':len(transitions),'worst_return_mm':max(x['mm'] for x in transitions.values()),
          'over_5_mm':[t for t in transitions.values() if t['mm']>5],
          'DA1_return':transitions.get('aee80774-36e2-4f4a-bc24-db3e49bfe8bb')}
(output/'return_vias.json').write_text(json.dumps(transitions,indent=2,sort_keys=True)+'\n')
(output/'routing.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
