#!/usr/bin/env python3
"""Export real filled copper for independent geometric return-reference checks."""
import json,pathlib,sys,hashlib
import pcbnew
def xy(p):return [pcbnew.ToMM(p.x),pcbnew.ToMM(p.y)]
def polys(p):
    result=[]
    for i in range(p.OutlineCount()):
        o=p.COutline(i)
        hs=[]
        for j in range(p.HoleCount(i)):
            h=p.CHole(i,j);hs.append([xy(h.CPoint(k)) for k in range(h.PointCount())])
        result.append({'outer':[xy(o.CPoint(k)) for k in range(o.PointCount())],'holes':hs})
    return result
src,out=sys.argv[1:];b=pcbnew.LoadBoard(src)
zones=[]
for z in b.Zones():
    if z.GetLayer() in (pcbnew.In1_Cu,pcbnew.In4_Cu) and not z.GetIsRuleArea():
        p=z.GetFilledPolysList(z.GetLayer())
        zones.append({'uuid':z.m_Uuid.AsString(),'name':z.GetZoneName(),'net':z.GetNetname(),'layer':b.GetLayerName(z.GetLayer()),'area_mm2':p.Area()/1e12,'islands':p.OutlineCount(),'polys':polys(p)})
tracks=[];vias=[];pth=[]
for t in b.GetTracks():
    row={'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'pos':xy(t.GetStart())}
    if isinstance(t,pcbnew.PCB_VIA):
        row.update(drill=pcbnew.ToMM(t.GetDrillValue()),diameter=pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)))
        vias.append(row)
    else:
        row.update(start=xy(t.GetStart()),end=xy(t.GetEnd()),width=pcbnew.ToMM(t.GetWidth()),layer=b.GetLayerName(t.GetLayer()))
        tracks.append(row)
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x>0:
            pth.append({'uuid':p.m_Uuid.AsString(),'ref':f.GetReference(),'pin':p.GetNumber(),'net':p.GetNetname(),'pos':xy(p.GetPosition()),'drill':xy(p.GetDrillSize())})
outline=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(outline,False)
data={'source':str(pathlib.Path(src).resolve()),'sha256':hashlib.sha256(pathlib.Path(src).read_bytes()).hexdigest(),'zones':zones,'tracks':tracks,'vias':vias,'pth':pth,'outline':polys(outline)}
pathlib.Path(out).write_text(json.dumps(data,separators=(',',':')))
print(json.dumps({'zones':[{k:v for k,v in z.items() if k!='polys'} for z in zones],'tracks':len(tracks),'vias':len(vias),'pth':len(pth)}))
