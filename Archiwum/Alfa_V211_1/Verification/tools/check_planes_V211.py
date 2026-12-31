"""Verify contacts on a filled KiCad board and record island IDs."""
import pcbnew as k,sys,json,math,hashlib
from pathlib import Path
p=Path(sys.argv[1]);b=k.LoadBoard(str(p))
pads=[p for p in b.GetPads() if p.GetParentFootprint().GetReference()=='J400']
out={}
def proof(z,pads,vias):
 l=z.GetLayer();ps=z.GetFilledPolysList(l);islands=ps.OutlineCount()
 assert islands>=1 and all(not z.IsIsland(l,i) for i in range(islands)),(z.GetZoneName(),islands)
 if z.GetZoneName().startswith('GND_'):assert islands==1
 def check(o,radius):
  pos=o.GetPosition(); vals=[]
  for i in range(16):
   rad=2*math.pi*i/16
   v=k.VECTOR2I(round(pos.x+1e6*radius*math.cos(rad)),round(pos.y+1e6*radius*math.sin(rad)))
   vals.append(ps.Contains(v,-1))
  assert sum(vals)>=4,(o.GetPosition(),vals)
  return sum(vals)
 hits={o.GetNumber():check(o,.525) for o in pads}
 via_hits={f'{o.GetPosition().x/1e6},{o.GetPosition().y/1e6}':check(o,.6) for o in vias}
 return dict(layer=b.GetLayerName(l),net=z.GetNetname(),filled_polygon_count=islands,
             filled_area_mm2=ps.Area()/1e12,kel_pins=len(pads),annulus_sample_hits_of_16=hits,
             gpio_positive_via_annulus_hits_of_16=via_hits)
# Follow actual front copper from each power land to its first barrel.
socket=b.FindFootprintByReference('JGPIO')
positive_vias=[]
tracks=list(b.GetTracks())
for pin in ('2','4'):
 pad=socket.FindPadByNumber(pin)
 assert pad.GetNetname()=='P32SRC_+5'
 point=tuple(pad.GetPosition())
 visited=set()
 while True:
  barrels=[t for t in tracks if isinstance(t,k.PCB_VIA) and t.GetNetCode()==pad.GetNetCode() and tuple(t.GetPosition())==point]
  if barrels:
   assert len(barrels)==1
   positive_vias.extend(barrels)
   break
  branches=[t for t in tracks if not isinstance(t,k.PCB_VIA) and t.GetNetCode()==pad.GetNetCode() and t.GetLayer()==k.F_Cu and str(t.m_Uuid) not in visited and point in (tuple(t.GetStart()),tuple(t.GetEnd()))]
  assert len(branches)==1,(pin,point)
  track=branches[0]
  visited.add(str(track.m_Uuid))
  point=tuple(track.GetEnd()) if tuple(track.GetStart())==point else tuple(track.GetStart())
assert len({tuple(v.GetPosition()) for v in positive_vias})==2
for z in b.Zones():
 name=z.GetZoneName()
 if name in ('GND_L2_CONTINUOUS','GND_L5_CONTINUOUS','KEL_5V_PI_L4'):
  cells=[p for p in pads if p.GetNetname()==z.GetNetname()]
  vias=positive_vias if name=='KEL_5V_PI_L4' else []
  assert len(cells)==(0 if name=='KEL_5V_PI_L4' else 45)
  assert len(vias)==(2 if name=='KEL_5V_PI_L4' else 0)
  out[name]=proof(z,cells,vias)
  if name=='KEL_5V_PI_L4':
   isolated=[pad for pad in pads if pad.GetNetname().startswith('KEL_5V_PIN')]
   assert len(isolated)==24
   poly=z.GetFilledPolysList(z.GetLayer())
   for pad in isolated:
    pos=pad.GetPosition()
    distance=(pad.GetDrillSize().x+min(pad.GetSize(z.GetLayer()).x,pad.GetSize(z.GetLayer()).y))/4
    for i in range(32):
     angle=i*math.pi/16
     point=k.VECTOR2I(round(pos.x+distance*math.cos(angle)),round(pos.y+distance*math.sin(angle)))
     assert not poly.Contains(point,-1),pad.GetNumber()
   out[name]['isolated_incoming_contacts_checked_on_barrel_annulus']=sorted(int(p.GetNumber()) for p in isolated)
assert len(out)==3
report={'pcb_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'kicad':k.GetBuildVersion(),'zones':out}
Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n')
for name,x in out.items():print(name,x['layer'],x['filled_area_mm2'],x['kel_pins'], min(x['annulus_sample_hits_of_16'].values(),default=None), x['gpio_positive_via_annulus_hits_of_16'])
