#!/usr/bin/env python3
"""Export exact native copper contact topology without modifying a PCB."""
import pcbnew as k,json,pathlib,sys,hashlib,collections,math
pcb=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve();data=pcb.read_bytes()
b=k.LoadBoard(str(pcb));layers=list(b.GetEnabledLayers().CuStack());names={l:b.GetLayerName(l) for l in layers}
selected=set(json.loads(pathlib.Path(sys.argv[3]).read_text()))
def xy(p):return [p.x/1e6,p.y/1e6]
def uid(o):return o.m_Uuid.AsString()
def chain(c):return [xy(c.CPoint(i)) for i in range(c.PointCount())]
def polygons(item,layer):
 p=k.SHAPE_POLY_SET();item.TransformShapeToPolygon(p,layer,0,100,k.ERROR_OUTSIDE)
 return [{'outer':chain(p.COutline(i)),'holes':[chain(p.CHole(i,j)) for j in range(p.HoleCount(i))]} for i in range(p.OutlineCount())]
objects=[];native={};bynet=collections.defaultdict(list)
for o in list(b.GetTracks())+list(b.GetPads()):
 if o.GetNetname() not in selected:continue
 typ='via' if isinstance(o,k.PCB_VIA) else 'pad' if isinstance(o,k.PAD) else 'arc' if isinstance(o,k.PCB_ARC) else 'track'
 row={'uuid':uid(o),'kind':typ,'net':o.GetNetname(),'layers':[names[l] for l in layers if o.IsOnLayer(l)],'pos':xy(o.GetPosition())}
 if typ=='pad':row.update(ref=o.GetParentFootprint().GetReference(),pin=o.GetNumber(),drill_mm=xy(o.GetDrillSize()),polygons={names[l]:polygons(o,l) for l in layers if o.IsOnLayer(l)})
 else:
  row.update(start=xy(o.GetStart()),end=xy(o.GetEnd()),width_mm=o.GetWidth(k.F_Cu)/1e6 if typ=='via' else o.GetWidth()/1e6)
  if typ=='via':row['drill_mm']=o.GetDrillValue()/1e6
  if typ=='arc':row.update(mid=xy(o.GetMid()),length_mm=o.GetLength()/1e6)
 objects.append(row);native[uid(o)]=o;bynet[row['net']].append(row)
contacts=[]
for net,rows in bynet.items():
 for i,a in enumerate(rows):
  oa=native[a['uuid']];ba=oa.GetBoundingBox()
  for bb in rows[i+1:]:
   ob=native[bb['uuid']]
   if not ba.Intersects(ob.GetBoundingBox()):continue
   common=set(a['layers'])&set(bb['layers'])
   for l in layers:
    if names[l] in common and oa.GetEffectiveShape(l).Collide(ob.GetEffectiveShape(l),0):contacts.append([a['uuid'],bb['uuid'],names[l]])
zones=[{'net':z.GetNetname(),'uuid':uid(z)} for z in b.Zones() if z.GetNetname() in selected]
result={'pcb':str(pcb),'pcb_sha256':hashlib.sha256(data).hexdigest(),'kicad':k.GetBuildVersion(),'layers':[names[l] for l in layers],'objects':objects,'native_contacts':contacts,'signal_zones':zones}
assert pcb.read_bytes()==data
out.write_text(json.dumps(result,separators=(',',':')))
print(json.dumps({'objects':len(objects),'contacts':len(contacts),'signal_zones':zones,'pcb_sha256':result['pcb_sha256'],'arcs':sum(x['kind']=='arc' for x in objects)}))
