#!/usr/bin/env python3
"""Geometric projection only: not an electromagnetic or timing simulation."""
import collections,json,pathlib,sys
import numpy as np
import shapely
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
from scipy.spatial import cKDTree

src,out=sys.argv[1:];d=json.load(open(src));planes={}
def polygonal(g):
    if g.geom_type=='Polygon':return [g]
    if hasattr(g,'geoms'):return [p for c in g.geoms for p in polygonal(c)]
    return []
layer_polys=collections.defaultdict(list)
for z in d['zones']:
    if z['net']!='P32SRC_GND':continue
    for row in z['polys']:layer_polys[z['layer']].extend(polygonal(shapely.make_valid(Polygon(row['outer'],row['holes']))))
for layer,pp in layer_polys.items():
    g=unary_union(pp)
    holes=[Polygon(h) for p in polygonal(g) for h in p.interiors]
    exteriors=unary_union([Polygon(p.exterior) for p in polygonal(g)])
    shapely.prepare(exteriors)
    planes[layer]={'geom':g,'exterior':exteriors,'holes':holes,'tree':STRtree(holes),'area_mm2':g.area,'polygon_count':len(polygonal(g))}
reference={'F.Cu':'In1.Cu','In2.Cu':'In1.Cu','In3.Cu':'In4.Cu','B.Cu':'In4.Cu'}
rows=[];totals=collections.defaultdict(lambda:{'length_mm':0.,'without_plane_mm':0.,'segments':0})
def power(net):return net=='P32SRC_GND' or 'VCC' in net or net.startswith('P32SRC_+')
for t in d['tracks']:
    if t['layer'] not in reference or power(t['net']):continue
    p=planes[reference[t['layer']]];line=LineString([t['start'],t['end']]);length=line.length
    if length<1e-9:continue
    misses=[]
    if not p['exterior'].covers(line):misses.append(line.difference(p['exterior']))
    for i in p['tree'].query(line,predicate='intersects'):misses.append(line.intersection(p['holes'][i]))
    missing=sum(x.length for x in misses)
    total=totals[t['net']];total['length_mm']+=length;total['without_plane_mm']+=missing;total['segments']+=1
    if missing>0.001:
        rows.append({'uuid':t['uuid'],'net':t['net'],'layer':t['layer'],'reference_layer':reference[t['layer']],
            'start':t['start'],'end':t['end'],'length_mm':round(length,6),'without_plane_mm':round(missing,6)})
ground_points=[v['pos'] for v in d['vias']+d['pth'] if v['net']=='P32SRC_GND']
tree=cKDTree(ground_points);via_rows=[]
for v in d['vias']:
    if power(v['net']):continue
    distance,index=tree.query(v['pos']);via_rows.append({'uuid':v['uuid'],'net':v['net'],'pos':v['pos'],'nearest_ground_hole_mm':round(float(distance),6),'ground_hole_pos':ground_points[int(index)]})
via_rows.sort(key=lambda x:x['nearest_ground_hole_mm'],reverse=True);rows.sort(key=lambda x:x['without_plane_mm'],reverse=True)
track_geometries=[LineString([t['start'],t['end']]).buffer(t['width']/2) for t in d['tracks']]
track_tree=STRtree(track_geometries);native_vias={v['uuid']:v for v in d['vias']}
for v in via_rows:
    native=native_vias[v['uuid']];circle=Point(v['pos']).buffer(native['diameter']/2+1e-5)
    layers=sorted({d['tracks'][i]['layer'] for i in track_tree.query(circle,predicate='intersects') if d['tracks'][i]['net']==v['net']})
    refs=sorted({reference[l] for l in layers if l in reference})
    v.update(attached_signal_track_layers=layers,reference_planes=refs,switches_reference_plane=len(refs)>1)
switching_vias=[v for v in via_rows if v['switches_reference_plane']]
length=sum(v['length_mm'] for v in totals.values());missing=sum(v['without_plane_mm'] for v in totals.values())
result={'schema':'pistorm4000.ground_projection.v1','source':d['source'],'source_sha256':d['sha256'],
 'scope':'Exact 2D segment-centerline projection onto filled GND copper and nearest GND-hole distance. Includes expected via antipad interruptions. No SI/PI, impedance, return-current, timing, or cross-segment contiguous-gap qualification.',
 'planes':{k:{'area_mm2':v['area_mm2'],'copper_islands':v['polygon_count'],'antipad_voids':len(v['holes'])} for k,v in planes.items()},
 'signal_track_length_mm':length,'centerline_without_ground_plane_mm':missing,'centerline_ground_coverage_percent':100*(length-missing)/length,
 'segments_with_missing_reference':len(rows),'segments_with_more_than_1mm_missing_reference':sum(x['without_plane_mm']>1 for x in rows),
 'longest_single_segment_missing_reference_mm':rows[0]['without_plane_mm'] if rows else 0,
 'signal_via_count':len(via_rows),'ground_holes':len(ground_points),'signal_vias_ground_distance_gt_1mm':sum(x['nearest_ground_hole_mm']>1 for x in via_rows),
 'signal_vias_ground_distance_gt_3mm':sum(x['nearest_ground_hole_mm']>3 for x in via_rows),
 'signal_vias_ground_distance_gt_5mm':sum(x['nearest_ground_hole_mm']>5 for x in via_rows),
 'actual_reference_plane_switches':{'via_count':len(switching_vias),
    'max_nearest_ground_hole_mm':max((v['nearest_ground_hole_mm'] for v in switching_vias),default=0),
    'gt_3mm':sum(v['nearest_ground_hole_mm']>3 for v in switching_vias),
    'gt_5mm':sum(v['nearest_ground_hole_mm']>5 for v in switching_vias),
    'gt_10mm':sum(v['nearest_ground_hole_mm']>10 for v in switching_vias)},
 'per_net':dict(totals),'uncovered_segments':rows,'signal_via_ground_distances':via_rows}
pathlib.Path(out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['per_net','uncovered_segments','signal_via_ground_distances']},indent=2))
