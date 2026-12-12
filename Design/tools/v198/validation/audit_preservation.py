#!/usr/bin/env python3
"""Independent native KiCad audit, never writes the inspected board.

Usage: KiCad-AppRun python3.11 audit_preservation.py BASE PCB OUTPUT.json
"""
import argparse, collections, copy, hashlib, json, pathlib, re, sys
import pcbnew

def xy(p): return [int(p.x), int(p.y)]
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def uid(o): return o.m_Uuid.AsString()
def footprint(fp):
    return dict(uuid=uid(fp), ref=fp.GetReference(), value=fp.GetValue(),
        position_nm=xy(fp.GetPosition()), angle_deg=fp.GetOrientationDegrees(),
        layer=int(fp.GetLayer()), library_id=str(fp.GetFPID().GetUniStringLibId()))
def pad(p):
    return dict(uuid=uid(p), footprint=uid(p.GetParent()), reference=p.GetParentFootprint().GetReference(), number=p.GetNumber(),
        net=p.GetNetname(), position_nm=xy(p.GetPosition()), size_nm=xy(p.GetSize()),
        angle_deg=p.GetOrientationDegrees(), shape=int(p.GetShape()),
        drill_nm=xy(p.GetDrillSize()), drill_shape=int(p.GetDrillShape()),
        attribute=int(p.GetAttribute()), layers=list(p.GetLayerSet().Seq()))
def copper(t,b):
    row=dict(uuid=uid(t),kind=t.GetClass(),net=t.GetNetname(),start_nm=xy(t.GetStart()),end_nm=xy(t.GetEnd()),width_nm=int(t.GetWidth(pcbnew.F_Cu) if isinstance(t,pcbnew.PCB_VIA) else t.GetWidth()),layer=b.GetLayerName(t.GetLayer()))
    if isinstance(t,pcbnew.PCB_VIA):
        row.update(drill_nm=int(t.GetDrillValue()),layers=list(t.GetLayerSet().Seq()),via_type=int(t.GetViaType()))
    return row

def edge(o):
    row=dict(uuid=uid(o),class_name=o.GetClass(),layer=int(o.GetLayer()),width_nm=int(o.GetWidth()))
    for name in ['GetStart','GetEnd','GetArcMid','GetCenter']:
        if hasattr(o,name):row[name]=xy(getattr(o,name)())
    if hasattr(o,'GetShape'):row['shape']=int(o.GetShape())
    return row
def graphic(o,parent=''):
    row=dict(uuid=uid(o),parent_footprint=parent,class_name=o.GetClass(),layer=int(o.GetLayer()))
    if hasattr(o,'GetText'):
        row.update(text=o.GetText(),position_nm=xy(o.GetPosition()),size_nm=xy(o.GetTextSize()),
            thickness_nm=int(o.GetTextThickness()),angle_deg=o.GetTextAngleDegrees(),visible=o.IsVisible(),
            mirrored=o.IsMirrored(),bold=o.IsBold(),italic=o.IsItalic(),
            hjust=int(o.GetHorizJustify()),vjust=int(o.GetVertJustify()))
    elif hasattr(o,'GetShape'):
        row.update(shape=int(o.GetShape()),width_nm=int(o.GetWidth()))
        for n in ['GetStart','GetEnd','GetArcMid','GetCenter']:
            if hasattr(o,n):row[n]=xy(getattr(o,n)())
        if o.GetShape()==pcbnew.SHAPE_T_POLY:
            ps=o.GetPolyShape();row['poly_points']=[[xy(ps.COutline(i).CPoint(j)) for j in range(ps.COutline(i).PointCount())] for i in range(ps.OutlineCount())]
    return row

def stackup(path):
    text=pathlib.Path(path).read_text();start=text.index('(stackup');depth=0;quoted=False;escaped=False;end=start
    for end in range(start,len(text)):
        ch=text[end]
        if quoted:
            if escaped:escaped=False
            elif ch=='\\':escaped=True
            elif ch=='"':quoted=False
        elif ch=='"':quoted=True
        elif ch=='(':depth+=1
        elif ch==')':
            depth-=1
            if depth==0:break
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text[start:end+1]);parents=[];root=None
    for token in tokens:
        if token=='(':
            item=[]
            if parents:parents[-1].append(item)
            else:root=item
            parents.append(item)
        elif token==')':parents.pop()
        else:parents[-1].append(token)
    return root

def connected_pad_groups(b,pads):
    b.BuildConnectivity(); c=b.GetConnectivity(); remaining=set(pads); groups=[]
    while remaining:
        p_id=min(remaining); p=pads[p_id]
        ids={uid(x) for x in c.GetConnectedItems(p) if uid(x) in pads}|{p_id}
        groups.append(sorted(ids)); remaining-=ids
    return sorted(groups)
def inspect(path):
    b=pcbnew.LoadBoard(path)
    fps={uid(f):footprint(f) for f in b.GetFootprints()}
    native_pads={uid(p):p for f in b.GetFootprints() for p in f.Pads()}
    pads={u:pad(p) for u,p in native_pads.items()}
    edges={uid(o):edge(o) for o in b.GetDrawings() if o.GetLayer()==pcbnew.Edge_Cuts}
    tracks=[t for t in b.GetTracks() if not isinstance(t,pcbnew.PCB_VIA)]
    vias=[t for t in b.GetTracks() if isinstance(t,pcbnew.PCB_VIA)]
    zones=[dict(uuid=uid(z),name=z.GetZoneName(),net=z.GetNetname(),layers=list(z.GetLayerSet().Seq()),rule_area=z.GetIsRuleArea()) for z in b.Zones()]
    groups=connected_pad_groups(b,native_pads)
    graphics={uid(o):graphic(o) for o in b.GetDrawings()}
    for f in b.GetFootprints():
        for o in list(f.GraphicalItems())+list(f.GetFields()):graphics[uid(o)]=graphic(o,uid(f))
    courtyards={u:r for u,r in graphics.items() if r['layer'] in (pcbnew.F_CrtYd,pcbnew.B_CrtYd)}
    return dict(source=str(pathlib.Path(path).resolve()),sha256=sha(path),kicad=pcbnew.Version(),
        stackup=stackup(path),copper_layer_ids=list(b.GetEnabledLayers().CuStack()),copper_layer_names=[b.GetLayerName(x) for x in b.GetEnabledLayers().CuStack()],
        footprints=fps,pads=pads,edges=edges,pad_groups=groups,zones=zones,graphics=graphics,courtyards=courtyards,
        copper={uid(t):copper(t,b) for t in b.GetTracks()},
        ground_pad_groups=[g for g in groups if any(pads[u]['net']=='P32SRC_GND' for u in g)],
        foreign_zones_in_dedicated_ground=[uid(z) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()!='P32SRC_GND' and any(l in (pcbnew.In1_Cu,pcbnew.In4_Cu) for l in z.GetLayerSet().Seq())],
        tracks_by_layer=dict(collections.Counter(b.GetLayerName(t.GetLayer()) for t in tracks)),
        via_count=len(vias),track_count=len(tracks),
        signal_tracks_in_dedicated_ground=[uid(t) for t in tracks if t.GetLayer() in (pcbnew.In1_Cu,pcbnew.In4_Cu) and t.GetNetname()!='P32SRC_GND'])
def diff_dict(a,b):
    return dict(removed=sorted(set(a)-set(b)),added=sorted(set(b)-set(a)),
        changed={k:{'before':a[k],'after':b[k]} for k in set(a)&set(b) if a[k]!=b[k]})
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('baseline');ap.add_argument('candidate');ap.add_argument('out')
    ap.add_argument('--eco',help='Explicit authorized old-pad net migrations; all mechanics remain exact.')
    args=ap.parse_args();a=inspect(args.baseline);b=inspect(args.candidate)
    eco=json.loads(pathlib.Path(args.eco).read_text()) if args.eco else {}
    allowed={(r['reference'],str(r['pin'])):r for r in eco.get('allowed_pad_net_changes',[])}
    allowed_drills={(r['reference'],str(r['pin'])):r for r in eco.get('allowed_pad_drill_changes',[])}
    fp_delta=diff_dict(a['footprints'],b['footprints']);pad_delta=diff_dict(a['pads'],b['pads']);edge_delta=diff_dict(a['edges'],b['edges'])
    net_migrations={};drill_changes={};unexpected_changes={};allowed_used=set();drills_used=set()
    for u in set(a['pads'])&set(b['pads']):
        aa=a['pads'][u];bb=b['pads'][u];key=(aa['reference'],aa['number'])
        if aa==bb:continue
        fields={k for k in aa if aa[k]!=bb[k]};unapproved=set(fields)
        permit=allowed.get(key)
        if 'net' in fields and permit and aa['net']==permit['before'] and bb['net']==permit['after'] and permit.get('uuid',u)==u:
            net_migrations[u]={'before':aa,'after':bb};allowed_used.add(key);unapproved.remove('net')
        drill=allowed_drills.get(key)
        if 'drill_nm' in fields and drill and aa['drill_nm']==drill['before_nm'] and bb['drill_nm']==drill['after_nm'] and drill.get('uuid',u)==u:
            drill_changes[u]={'before':aa['drill_nm'],'after':bb['drill_nm']};drills_used.add(key);unapproved.remove('drill_nm')
        if unapproved:unexpected_changes[u]={'fields':sorted(unapproved),'before':aa,'after':bb}
    membership={u:i for i,g in enumerate(b['pad_groups']) for u in g}
    # Preserve old physical groups partitioned only by explicitly authorized
    # destination nets. Renamed SPARE pairs remain a group and must not split;
    # the preregulator or removed GND tie creates a documented new partition.
    split_groups=[]
    for g in a['pad_groups']:
        partitions=collections.defaultdict(list)
        for u in g:
            old=a['pads'][u];permit=allowed.get((old['reference'],old['number']))
            target=permit['after'] if u in net_migrations else old['net']
            partitions[target].append(u)
        for target,retained in partitions.items():
            if len({membership.get(u,'missing:'+u) for u in retained})>1:split_groups.append({'target_net':target,'pads':retained})
    # Added footprints legitimately bring their own graphics/courtyards.
    existing_fps=set(a['footprints']);existing_candidate_graphics={u:r for u,r in b['graphics'].items() if not r['parent_footprint'] or r['parent_footprint'] in existing_fps}
    existing_candidate_courtyards={u:r for u,r in b['courtyards'].items() if not r['parent_footprint'] or r['parent_footprint'] in existing_fps}
    graphics_delta=diff_dict(a['graphics'],existing_candidate_graphics)
    changed_graphics=set(graphics_delta['removed'])|set(graphics_delta['added'])|set(graphics_delta['changed'])
    allowed_graphics=set(eco.get('allowed_graphics_uuids',[]))
    courtyard_delta=diff_dict(a['courtyards'],existing_candidate_courtyards)
    expected_stackup=copy.deepcopy(a['stackup']);stackup_eco_valid=True
    for change in eco.get('allowed_stackup_field_changes',[]):
        matches=[item for item in expected_stackup[1:] if isinstance(item,list) and item[0]==change['field']]
        if len(matches)!=1 or len(matches[0])!=2 or matches[0][1]!=change['before']:stackup_eco_valid=False
        else:matches[0][1]=change['after']
    stackup_preserved=stackup_eco_valid and expected_stackup==b['stackup']
    layers=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
    result=dict(schema='pistorm4000.v198.preservation.v1',baseline=a['source'],candidate=b['source'],
        baseline_sha256=a['sha256'],candidate_sha256=b['sha256'],kicad_version=b['kicad'],
        baseline_counts={k:len(a[k]) for k in ['footprints','pads','edges','pad_groups']},
        candidate_counts={k:len(b[k]) for k in ['footprints','pads','edges','pad_groups']},
        stackup_before=a['stackup'],stackup_after=b['stackup'],copper_layer_names=b['copper_layer_names'],tracks_by_layer=b['tracks_by_layer'],via_count=b['via_count'],
        footprint_delta=fp_delta,pad_delta=pad_delta,unexpected_pad_changes=unexpected_changes,authorized_pad_net_changes=net_migrations,authorized_pad_drill_changes=drill_changes,
        edge_delta=edge_delta,graphics_delta=graphics_delta,courtyard_delta=courtyard_delta,copper_delta=diff_dict(a['copper'],b['copper']),
        formerly_connected_pad_groups_split=split_groups,ground_pad_groups=b['ground_pad_groups'],
        signal_tracks_in_dedicated_ground=b['signal_tracks_in_dedicated_ground'],foreign_zones_in_dedicated_ground=b['foreign_zones_in_dedicated_ground'],zones=b['zones'],eco=eco)
    result['checks']=dict(
        original_footprints_preserved=not fp_delta['removed'] and not fp_delta['changed'],
        original_pads_preserved_except_explicit_net_and_drill_eco=not pad_delta['removed'] and not unexpected_changes,
        all_net_eco_entries_used=allowed_used==set(allowed),
        all_drill_eco_entries_used=drills_used==set(allowed_drills),
        outline_identical=not any(edge_delta.values()),
        stackup_materials_dimensions_and_metadata_exactly_authorized=stackup_preserved,
        original_courtyards_unchanged=not any(courtyard_delta.values()),
        graphics_changes_exactly_authorized=changed_graphics==allowed_graphics,exact_six_layer_stack=b['copper_layer_names']==layers,
        no_signal_tracks_in_ground_planes=not b['signal_tracks_in_dedicated_ground'],
        no_foreign_zones_in_ground_planes=not b['foreign_zones_in_dedicated_ground'],
        no_prior_pad_connections_split_except_net_eco=not split_groups,
        all_ground_pads_physically_connected=len(b['ground_pad_groups'])==1)
    result['all_checks_pass']=all(result['checks'].values())
    pathlib.Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'checks':result['checks'],'counts':result['candidate_counts']}))
    return 0 if result['all_checks_pass'] else 1
if __name__=='__main__':sys.exit(main())
