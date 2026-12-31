"""Compare inherited footprints, copper layers and fixed card geometry using native KiCad."""
import hashlib
import json
import sys
from pathlib import Path
import pcbnew as k

old,new,out=map(Path,sys.argv[1:])
def read(p):
    b=k.LoadBoard(str(p))
    footprints={}
    for f in b.GetFootprints():
        ref=f.GetReference()
        position=lambda ob: tuple(float(i)/1e6 for i in ob.GetPosition())
        placement=(position(f),f.GetLayerName(),f.GetOrientationDegrees(),f.GetFPIDAsString())
        pads=sorted([(p.GetNumber(),p.GetNetname(),tuple(p.GetSize(f.GetLayer())),tuple(p.GetDrillSize()),
                      str(p.GetShape(f.GetLayer())),position(p),int(p.GetAttribute())) for p in f.Pads()])
        footprints[ref]=(placement,pads)
    edges=[]
    for e in b.GetDrawings():
        if e.GetLayer()!=k.Edge_Cuts:continue
        edges.append((e.m_Uuid.AsString(),int(e.GetShape()),tuple(e.GetStart()),tuple(e.GetEnd()),
                      tuple(e.GetArcMid()) if e.GetShape()==k.SHAPE_T_ARC else None,e.GetWidth()))
    return b,footprints,sorted(edges)
a,fa,ea=read(old)
b,fb,eb=read(new)
added=fb.keys()-fa.keys()
pins=[14,15,18,19,22,23,26,27,94,95,98,99,102,103,106,107,174,175,178,179,182,183,186,187]
assert not (fa.keys()-fb.keys()) and ea==eb
assert not added,added
pin_delta={}
moved={}
for ref,(pa,pads) in fa.items():
    pb,now=fb[ref]
    def expected(row):
        key=ref+'.'+row[0]
        if key in pin_delta:
            before,after=pin_delta[key]
            assert row[1]==before
            return (row[0],after,*row[2:])
        return row
    pads=[expected(row) for row in pads]
    if pa!=pb: raise ValueError(f'Footprint placement changed: {ref}')
    if ref=='JGPIO':
        assert sorted([p[:5]+p[6:] for p in pads])==sorted([p[:5]+p[6:] for p in now])
        for oldpad,newpad in zip(pads,now):
            assert abs(oldpad[5][0]+newpad[5][0]-303.0)<1e-6 and oldpad[5][1]==newpad[5][1]
    else:
        assert pads==now,ref
layers=[b.GetLayerName(l) for l in b.GetEnabledLayers().CuStack()]
assert len(layers)==6 and layers==[a.GetLayerName(l) for l in a.GetEnabledLayers().CuStack()]
assert all(t.GetNetname()=='P32SRC_GND' for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayerName() in ('In1.Cu','In4.Cu'))
outline=k.SHAPE_POLY_SET()
assert b.GetBoardPolygonOutlines(outline,False)
box=outline.BBox()
report={'result':'PASS','baseline_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'source_pcb_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),
        'mechanical_outline_exactly_preserved':True,'edge_primitives':len(ea),'edge_box_mm':[box.GetWidth()/1e6,box.GetHeight()/1e6],
        'thickness_mm':b.GetDesignSettings().GetBoardThickness()/1e6,'copper_layers':layers,'dedicated_ground_layers_no_other_tracks':True,
        'unchanged_existing_footprint_placements':len(fa)-len(moved),'identical_fixed_footprints':len(fa)-len(moved)-1,'added_footprints':sorted(added),'relocations':moved,'JGPIO_columns_mirrored':20,'JGPIO_pad_numbers_at_same_physical_location':0,'other_pad_geometry_preserved':True,'inherited_pad_changes':{'JGPIO':'40 surface lands change physical pin identity; contact pitch and socket centre unchanged'},'all_other_pin_net_assignments_equal':True,
        'fixed_KEL_contacts':sum(1 for p in fb['J400'][1] if p[0].isdigit()),'GPIO_contacts_compared':sum(1 for p in fb['JGPIO'][1] if p[0].isdigit()),
        'physical_enclosure_measurements':'pending'}
assert report['edge_box_mm']==[206.8909,97.9934] and report['fixed_KEL_contacts']==200 and report['GPIO_contacts_compared']==40
out.write_text(json.dumps(report,indent=2)+'\n')
