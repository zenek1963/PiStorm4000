"""Native pad/track graph used for the V209 baseline and V210 replay."""
import collections, heapq, math, json
from pathlib import Path
from geos_segments import Point, LineString, nearest_points
stack = json.loads(Path(__file__).with_name('stackup_candidate.json').read_text())
LAYERS=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
z={LAYERS[0]:stack['copper_mm'][0]/2};pos=stack['copper_mm'][0]
for i,gap in enumerate(stack['dielectric_gaps']):
 pos+=sum(x['thickness_mm'] for x in gap['materials']);z[LAYERS[i+1]]=pos+stack['copper_mm'][i+1]/2;pos+=stack['copper_mm'][i+1]
C=299.792458 # mm/ns

def propagation(layer,width):
 if layer in ('F.Cu','B.Cu'):
  er=4.1;h=.0994;u=max(width,.01)/h
  ee=(er+1)/2+(er-1)/2*(1/math.sqrt(1+12/u)+(0.04*(1-u)**2 if u<1 else 0))
  return math.sqrt(ee)/C,1/C,math.sqrt(er)/C
 return math.sqrt(4.6)/C,math.sqrt(4.4)/C,math.sqrt(4.6)/C

def norm(p):return tuple(round(float(t),9) for t in p)
class NetGraph:
 def __init__(self,objects,contacts):
  self.objects={o['uuid']:o for o in objects};self.graph=collections.defaultdict(list);self.info={};self.edge_rows=[];self.anchors=collections.defaultdict(set);self.padnodes={};self.tracks={};self.native_contacts=contacts
  for o in objects:
   uid=o['uuid']
   if o['kind']=='track':
    self.tracks[uid]=LineString([o['start'],o['end']]);self.anchors[uid]|={0.,1.}
   else:
    for l in o['layers']:
     n=self.objnode(uid,l);self.info[n]={'pos':o['pos'],'layer':l,'kind':o['kind'],'uuid':uid}
     if o['kind']=='pad':self.padnodes.setdefault((o['ref'],o['pin']),[]).append(n)
    if o['kind']=='via' or (o['kind']=='pad' and max(o['drill_mm'])>0):
     for a,b in zip(o['layers'],o['layers'][1:]):
      dz=abs(z[b]-z[a]);self.addedge(self.objnode(uid,a),self.objnode(uid,b),dz,'barrel',None,uid,math.sqrt(4.6)/C,math.sqrt(4.1)/C,math.sqrt(4.6)/C)
  deferred=[]
  for ua,ub,layer in contacts:
   a,b=self.objects[ua],self.objects[ub]
   if a['kind']=='track' and b['kind']=='track':
    la,lb=self.tracks[ua],self.tracks[ub];pairs=[];inter=la.intersection(lb)
    if not inter.is_empty:
     if inter.geom_type=='Point':pairs=[(inter,inter)]
     elif inter.geom_type=='LineString':pairs=[(Point(x),Point(x)) for x in inter.coords]
     elif inter.geom_type=='MultiPoint':pairs=[(x,x) for x in inter.geoms]
    if not pairs:
     pairs=[nearest_points(la,lb)]
     # Add endpoint projections for overlapping parallel copper runs.
     for p in [Point(x) for x in la.coords]:
      q=lb.interpolate(lb.project(p))
      if p.distance(q)<=(a['width_mm']+b['width_mm'])/2+1e-9:pairs.append((p,q))
     for q in [Point(x) for x in lb.coords]:
      p=la.interpolate(la.project(q))
      if p.distance(q)<=(a['width_mm']+b['width_mm'])/2+1e-9:pairs.append((p,q))
    for p,q in pairs:
     na=self.anchor(ua,p);nb=self.anchor(ub,q);deferred.append((na,nb,p.distance(q),'contact_bridge',layer,ua+'|'+ub,min(a['width_mm'],b['width_mm'])))
   else:
    if a['kind']!='track' and b['kind']=='track':a,b=b,a;ua,ub=ub,ua
    if a['kind']=='track':
     p=Point(b['pos']);q=self.tracks[ua].interpolate(self.tracks[ua].project(p));na=self.anchor(ua,q);nb=self.objnode(ub,layer)
     deferred.append((na,nb,p.distance(q),'pad_access' if b['kind']=='pad' else 'via_access',layer,ua+'|'+ub,a['width_mm']))
    else:
     deferred.append((self.objnode(ua,layer),self.objnode(ub,layer),math.dist(a['pos'],b['pos']),'body_contact',layer,ua+'|'+ub,.127))
  for uid,ts in self.anchors.items():
   o=self.objects[uid];l=o['layers'][0];line=self.tracks[uid];ts=sorted(ts)
   for t in ts:
    n=self.tracknode(uid,t);self.info[n]={'pos':list(line.interpolate(t,normalized=True).coords)[0],'layer':l,'kind':'track','uuid':uid}
   for a,b in zip(ts,ts[1:]):
    self.addedge(self.tracknode(uid,a),self.tracknode(uid,b),(b-a)*line.length,'track',l,uid,*propagation(l,o['width_mm']))
  for a,b,d,k,l,u,w in deferred:self.addedge(a,b,d,k,l,u,*propagation(l,w))
 def objnode(self,u,l):return ('body',u,l)
 def tracknode(self,u,t):return ('track',u,round(t,12))
 def anchor(self,u,p):
  line=self.tracks[u];t=round(line.project(p,normalized=True),12);self.anchors[u].add(t);return self.tracknode(u,t)
 def addedge(self,a,b,d,kind,layer,uid,delay,low,high):
  e={'a':a,'b':b,'length_mm':d,'kind':kind,'layer':layer,'uuid':uid,'estimated_ns':d*delay,'screen_low_ns':d*low,'screen_high_ns':d*high}
  i=len(self.edge_rows);self.edge_rows.append(e);self.graph[a].append((b,i));self.graph[b].append((a,i))
 def validate_topology(self):
  # Independent object-only native connectivity versus the split route graph.
  parent={u:u for u in self.objects}
  def find(u):
   while parent[u]!=u:parent[u]=parent[parent[u]];u=parent[u]
   return u
  for a,b,l in self.native_contacts:parent[find(a)]=find(b)
  comp={};i=0
  for n in self.info:
   if n in comp:continue
   todo=[n];comp[n]=i
   while todo:
    q=todo.pop()
    for r,e in self.graph[q]:
     if r not in comp:comp[r]=i;todo.append(r)
   i+=1
  pads=list(self.padnodes);mismatch=[]
  for j,a in enumerate(pads):
   for b in pads[j+1:]:
    aa=self.padnodes[a][0];bb=self.padnodes[b][0]
    physical=find(aa[1])==find(bb[1]);route=comp[aa]==comp[bb]
    if physical!=route:mismatch.append([a,b,physical,route])
  assert not mismatch,mismatch
  return {'native_object_contact_vs_split_graph_pad_pairs':len(pads)*(len(pads)-1)//2,'mismatches':mismatch}
 def via_stubs(self):
  used=collections.defaultdict(set)
  for a,b,l in self.native_contacts:
   for u,v in [(a,b),(b,a)]:
    if self.objects[u]['kind']=='via' and self.objects[v]['kind'] in ('track','pad'):used[u].add(l)
  result={}
  for u,o in self.objects.items():
   if o['kind']!='via':continue
   active=sorted(used[u],key=lambda l:z[l])
   if active:
    result[u]={'contact_layers':active,'top_unused_barrel_mm':max(0,z[active[0]]-z[o['layers'][0]]),'bottom_unused_barrel_mm':max(0,z[o['layers'][-1]]-z[active[-1]])}
  return result
 def path(self,source,target):
  src=self.padnodes.get(source,[]);dst=set(self.padnodes.get(target,[]));dist={s:0 for s in src};prev={};q=[(0,s) for s in src];heapq.heapify(q)
  targetnode=None
  while q:
   cost,n=heapq.heappop(q)
   if cost>dist[n]+1e-9:continue
   if n in dst:targetnode=n;break
   for m,i in self.graph[n]:
    c=cost+self.edge_rows[i]['length_mm']
    if c<dist.get(m,math.inf)-1e-9:dist[m]=c;prev[m]=(n,i);heapq.heappush(q,(c,m))
  if targetnode is None:return {'source':'.'.join(source),'receiver':'.'.join(target),'connected':False}
  edges=[];nodes=[targetnode];n=targetnode
  while n not in src:
   p,i=prev[n];edges.append(self.edge_rows[i]);n=p;nodes.append(n)
  edges.reverse();nodes.reverse();layers=collections.defaultdict(float)
  for e in edges:
   if e['layer']:layers[e['layer']]+=e['length_mm']
  return {'source':'.'.join(source),'receiver':'.'.join(target),'connected':True,'shortest_route_mm':sum(e['length_mm'] for e in edges),'planar_mm':sum(e['length_mm'] for e in edges if e['kind']!='barrel'),'barrel_mm':sum(e['length_mm'] for e in edges if e['kind']=='barrel'),'route_via_count':len({e['uuid'] for e in edges if e['kind']=='barrel' and self.objects[e['uuid']]['kind']=='via'}),'contact_bridge_mm':sum(e['length_mm'] for e in edges if e['kind'] in ['contact_bridge','body_contact']),'pad_access_mm':sum(e['length_mm'] for e in edges if e['kind']=='pad_access'),'estimated_flight_ns':sum(e['estimated_ns'] for e in edges),'screen_low_ns':sum(e['screen_low_ns'] for e in edges),'screen_high_ns':sum(e['screen_high_ns'] for e in edges),'layer_planar_mm':dict(layers),'path_edges':edges}

