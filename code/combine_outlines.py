"""combine_outlines.py - for window 1 use the sharp (level-21) outline where it agrees in size with the level-18 outline of the same building (area ratio 0.75-1.25), else keep the level-18 one.
usage: python combine_outlines.py L18_NAME L21_NAME OUT_NAME   (draft_pc/draft_sam_<NAME>[_polygons].geojson)"""
import sys, json, math
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
DP='D:/Pycharm Projects/anthropology/hamtramck/work/draft_pc'; a,b,o=sys.argv[1:4]
def m(lon,lat): return (lon*20037508.342789/180, math.log(math.tan((90+lat)*math.pi/360))*6378137)
ld=lambda n,s='': json.load(open(f'{DP}/draft_sam_{n}{s}.geojson'))['features']
P18,G18=ld(a),{f['properties']['id']:f for f in ld(a,'_polygons')}; P21,G21=ld(b),{f['properties']['id']:f for f in ld(b,'_polygons')}
def pg(g): return Polygon([m(*c) for c in g['geometry']['coordinates'][0]]).buffer(0)
w1=[f for f in P18 if f['properties']['window']=='w1']; cen={f['properties']['id']:Point(m(*f['geometry']['coordinates'])) for f in w1}
ids=list(cen); tree=STRtree([cen[i] for i in ids]); pts=[]; pol=[]; used=set(); n21=0
for f in P21:
    i21=f['properties']['id']; c=Point(m(*f['geometry']['coordinates'])); near=[ids[j] for j in tree.query(c.buffer(3)) if cen[ids[j]].distance(c)<=3]
    ok=False
    if near and i21 in G21 and near[0] in G18:
        j=min(near,key=lambda k:cen[k].distance(c)); r=pg(G21[i21]).area/max(pg(G18[j]).area,1e-9)
        if 0.75<=r<=1.25: ok=True; used.add(j)
        else: used.add(j)
    if ok: pts.append(f); pol.append(G21[i21]); n21+=1
    elif near:
        j=min(near,key=lambda k:cen[k].distance(c)); pts.append(next(x for x in w1 if x['properties']['id']==j)); 
        if j in G18: pol.append(G18[j])
    else: pts.append(f); pol.append(G21.get(i21))
for f in w1:
    if f['properties']['id'] not in used: pts.append(f); pol.append(G18.get(f['properties']['id']))
pol=[p for p in pol if p]; json.dump({'type':'FeatureCollection','features':pts},open(f'{DP}/draft_sam_{o}.geojson','w')); json.dump({'type':'FeatureCollection','features':pol},open(f'{DP}/draft_sam_{o}_polygons.geojson','w'))
print('buildings',len(pts),'| sharp outline used for',n21)
