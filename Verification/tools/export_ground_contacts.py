import gzip,hashlib,json,sys,pathlib
import pcbnew as k
src,out=map(pathlib.Path,sys.argv[1:]);b=k.LoadBoard(str(src));planes=[k.In1_Cu,k.In4_Cu]
xy=lambda v:[v.x/1e6,v.y/1e6]
def loops(ps):
 chain=lambda r:[xy(r.CPoint(i)) for i in range(r.PointCount())]
 return [{'shell':chain(ps.COutline(i)),'holes':[chain(ps.CHole(i,j)) for j in range(ps.HoleCount(i))]} for i in range(ps.OutlineCount())]
zones={}
for l in planes:
 z=next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()=='P32SRC_GND' and z.GetLayer()==l);p=z.GetFilledPolysList(l)
 assert p.OutlineCount()==1 and not z.IsIsland(l,0);zones[b.GetLayerName(l)]=loops(p)
outlets=[]
on_ground=lambda o:o.GetNetname()=='P32SRC_GND' and all(o.IsOnLayer(l) and o.FlashLayer(l) for l in planes)
for item in list(b.GetTracks())+list(b.GetPads()):
 pad=isinstance(item,k.PAD);via=isinstance(item,k.PCB_VIA)
 if not(via or pad and item.GetAttribute()==k.PAD_ATTRIB_PTH) or not on_ground(item):continue
 geom={};hole=k.SHAPE_POLY_SET()
 if pad:item.TransformHoleToPolygon(hole,0,1000,k.ERROR_OUTSIDE)
 else:item.GetEffectiveHoleShape().TransformToPolygon(hole,1000,k.ERROR_OUTSIDE)
 for l in planes:
  p=k.SHAPE_POLY_SET();item.TransformShapeToPolygon(p,l,0,1000,k.ERROR_INSIDE);p.BooleanSubtract(hole);geom[b.GetLayerName(l)]=loops(p)
 outlets.append({'uuid':item.m_Uuid.AsString(),'source':item.GetParentFootprint().GetReference()+'.'+item.GetNumber() if pad else 'via','xy':xy(item.GetPosition()),'metal':geom})
data={'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'planes':zones,'ground_contacts':outlets}
with gzip.open(out,'wt') as f:json.dump(data,f,separators=(',',':'))
print(src.name,len(outlets),out)
