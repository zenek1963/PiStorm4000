"""Small GEOS-C geometry adapter for the project's native copper/pad DFM audit.

Maintains native GEOS polygons and a uniform-grid bounding-box index. Geometry
operations (including holes, prepared distances and covers) are GEOS operations.
"""
import ctypes as c
from ctypes.util import find_library
from functools import cached_property
import math
import struct
from collections import defaultdict

lib=c.CDLL(find_library('geos_c'))
void=c.c_void_p
dbl=c.c_double
integer=c.c_int

def fn(name, result, *args):
    method=getattr(lib,name);method.restype=result;method.argtypes=args
    return method
fn('initGEOS',None,void,void)(None,None)
read=fn('GEOSGeomFromWKB_buf',void,c.c_char_p,c.c_size_t)
destroy=fn('GEOSGeom_destroy',None,void)
destroy_prepared=fn('GEOSPreparedGeom_destroy',None,void)
prepare=fn('GEOSPrepare',void,void)
valid=fn('GEOSisValid',c.c_byte,void)
empty=fn('GEOSisEmpty',c.c_byte,void)
buffer_=fn('GEOSBuffer',void,void,dbl,integer)
boundary_=fn('GEOSBoundary',void,void)
difference_=fn('GEOSDifference',void,void,void)
union_=fn('GEOSUnion',void,void,void)
covers_=fn('GEOSCovers',c.c_byte,void,void)
covers_prepared=fn('GEOSPreparedCovers',c.c_byte,void,void)
intersects_=fn('GEOSIntersects',c.c_byte,void,void)
distance_=fn('GEOSDistance',integer,void,void,c.POINTER(dbl))
distance_prepared=fn('GEOSPreparedDistance',integer,void,void,c.POINTER(dbl))
area_=fn('GEOSArea',integer,void,c.POINTER(dbl))
limits=[fn('GEOSGeom_get'+axis,integer,void,c.POINTER(dbl)) for axis in ('XMin','YMin','XMax','YMax')]

def pack_ring(coords):
    if coords[0]!=coords[-1]:coords=[*coords,coords[0]]
    return struct.pack('<I',len(coords))+b''.join(struct.pack('<dd',*p) for p in coords)

class Geometry:
    def __init__(self,pointer,large=False):
        if not pointer:raise ValueError('GEOS geometry operation failed')
        self.g=pointer; self.large=large;self.pg=None
    def __del__(self):
        if getattr(self,'pg',None):destroy_prepared(self.pg)
        if getattr(self,'g',None):destroy(self.g)
    @property
    def prepared(self):
        if not self.pg:self.pg=prepare(self.g)
        return self.pg
    def buffer(self,r,quad_segs=16):return Geometry(buffer_(self.g,r,quad_segs),self.large)
    def covers(self,b):
        ret=covers_prepared(self.prepared,b.g) if self.large else covers_(self.g,b.g)
        if ret==2:raise ValueError('GEOS covers error')
        return bool(ret)
    def intersects(self,b):
        ret=intersects_(self.g,b.g)
        if ret==2:raise ValueError('GEOS intersection error')
        return bool(ret)
    def distance(self,b):
        value=dbl()
        if b.large: ok=distance_prepared(b.prepared,self.g,c.byref(value))
        elif self.large:ok=distance_prepared(self.prepared,b.g,c.byref(value))
        else:ok=distance_(self.g,b.g,c.byref(value))
        if not ok:raise ValueError('GEOS distance error')
        return value.value
    def difference(self,b):return Geometry(difference_(self.g,b.g))
    @cached_property
    def boundary(self):return Geometry(boundary_(self.g),self.large)
    @property
    def area(self):
        value=dbl();assert area_(self.g,c.byref(value));return value.value
    @cached_property
    def is_empty(self):return bool(empty(self.g))
    @cached_property
    def is_valid(self):return bool(valid(self.g))
    @cached_property
    def bounds(self):
        arr=[]
        for axis in limits:
            v=dbl();assert axis(self.g,c.byref(v));arr.append(v.value)
        return arr

def Polygon(outer,holes=()):
    rings=[outer,*holes]
    w=struct.pack('<BII',1,3,len(rings))+b''.join(map(pack_ring,rings))
    return Geometry(read(w,len(w)),sum(map(len,rings))>300)

def Point(x,y):
    w=struct.pack('<BIdd',1,1,x,y)
    return Geometry(read(w,len(w)))

def unary_union(shapes):
    if not shapes:
        w=struct.pack('<BII',1,7,0);return Geometry(read(w,len(w)))
    result=shapes[0]
    for g in shapes[1:]:
        result=Geometry(union_(result.g,g.g),result.large or g.large)
    return result

class GridIndex:
    """Conservative bounding boxes prefilter GEOS tests, including long zones."""
    step=3.
    def __init__(self,geoms):
        self.boxes=[g.bounds for g in geoms];self.cells=defaultdict(list)
        for i,box in enumerate(self.boxes):
            for cell in self.grid(box):self.cells[cell].append(i)
    def grid(self,box):
        x,y,u,v=(math.floor(t/self.step) for t in box)
        return ((i,j) for i in range(x,u+1) for j in range(y,v+1))
    def query(self,g):
        box=g.bounds;seen=set()
        for cell in self.grid(box):
            for i in self.cells.get(cell,()):
                if i in seen:continue
                seen.add(i);x,y,u,v=self.boxes[i]
                if u>=box[0] and x<=box[2] and v>=box[1] and y<=box[3]:yield i
