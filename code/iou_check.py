"""iou_check.py - outline shape check (scoring only): for each hand-made building in window 1 with a draft outline whose centre is within 5 m, overlap (IoU) of the two shapes.
usage: python iou_check.py POLYGONS_GEOJSON [...]"""
import sys, json, math, numpy as np
from shapely.geometry import Polygon, Point
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'
mg=json.load(open(W+'/mosaic_georef.json')); res=mg['resolution_map_units_per_px']
def m(lon,lat): return (lon*20037508.342789/180, math.log(math.tan((90+lat)*math.pi/360))*6378137)
g=json.load(open(W+'/w1_georef.json')); x0,y0=g['xmin_topleft'],g['ymax_topleft']; sw,sh=g['size_px']; box=(x0+5*res,x0+(sw-5)*res,y0-(sh-5)*res,y0-5*res)
def poly(f):
    gm=f['geometry']; ring=gm['coordinates'][0] if gm['type']=='Polygon' else gm['coordinates'][0][0]
    return Polygon([m(*c) for c in ring]).buffer(0)
T=[poly(f) for f in json.load(open(H+'/raw/buildings_1949_1951_20Nov2026.geojson',encoding='utf-8'))['features']]
T=[t for t in T if not t.is_empty and box[0]<=t.centroid.x<=box[1] and box[2]<=t.centroid.y<=box[3]]
for fn in sys.argv[1:]:
    D=[poly(f) for f in json.load(open(fn))['features']]; D=[d for d in D if not d.is_empty]; ious=[]; area=[]
    for t in T:
        c=[d for d in D if d.centroid.distance(t.centroid)<=5]
        if not c: continue
        d=min(c,key=lambda d:d.centroid.distance(t.centroid)); ious.append(d.intersection(t).area/d.union(t).area); area.append(d.area/t.area)
    i=np.array(ious); print(fn.split('/')[-1], '| matched',len(i),'| median IoU %.2f'%np.median(i),'| IoU>=0.5: %.0f%%'%(100*(i>=0.5).mean()),'| IoU>=0.7: %.0f%%'%(100*(i>=0.7).mean()),'| median area ratio %.2f'%np.median(area))
