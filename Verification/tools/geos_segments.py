"""GEOS through GDAL, with analytic projection on finite straight PCB tracks."""
import math
from osgeo import ogr

class Point:
    geom_type = 'Point'
    is_empty = False
    def __init__(self, xy):
        self.xy = (float(xy[0]), float(xy[1]))
        self.coords = [self.xy]
    def distance(self, other):
        return math.dist(self.xy, other.xy)

class Cross:
    def __init__(self, geometry):
        self.is_empty = bool(geometry.IsEmpty())
        self.geom_type = {'LINESTRING':'LineString','MULTIPOINT':'MultiPoint','POINT':'Point'}.get(geometry.GetGeometryName())
        if not self.is_empty and self.geom_type=='LineString':
            self.coords=[p[:2] for p in geometry.GetPoints()]
        if not self.is_empty and self.geom_type=='MultiPoint':
            self.geoms=[Point(geometry.GetGeometryRef(i).GetPoint(0)) for i in range(geometry.GetGeometryCount())]

class LineString:
    def __init__(self, coords):
        self.coords = [tuple(p) for p in coords]
        (x,y), (u,v) = self.coords
        self.delta = (u-x,v-y)
        self.length = math.hypot(*self.delta)
        if self.length==0: raise ValueError('Zero length track')
        self.geom = ogr.Geometry(ogr.wkbLineString)
        for pt in self.coords: self.geom.AddPoint_2D(*pt)
    def project(self, point, normalized=False):
        x,y = self.coords[0]
        dx,dy=self.delta
        px,py=point.xy
        t=max(0.,min(1.,((px-x)*dx + (py-y)*dy)/self.length**2))
        return t if normalized else t*self.length
    def interpolate(self, distance, normalized=False):
        t=distance if normalized else distance/self.length
        x,y=self.coords[0]; dx,dy=self.delta
        return Point((x+dx*t,y+dy*t))
    def intersection(self, other):
        g=self.geom.Intersection(other.geom)
        if not g.IsEmpty() and g.GetGeometryName()=='POINT':
            return Point(g.GetPoint(0))
        return Cross(g)

def nearest_points(a, b):
    # The parent has already tested intersection. For disjoint finite segments,
    # at least one endpoint belongs to a closest pair.
    pairs=[]
    for xy in a.coords:
        p=Point(xy);pairs.append((p,b.interpolate(b.project(p))))
    for xy in b.coords:
        p=Point(xy);pairs.append((a.interpolate(a.project(p)),p))
    return min(pairs,key=lambda v:v[0].distance(v[1]))
