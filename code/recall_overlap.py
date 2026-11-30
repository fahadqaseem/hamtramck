"""recall_overlap.py - for window-1 hand-made buildings MISSED by the 5 m rule: does a draft outline still overlap them? (diagnosis only)
usage: python recall_overlap.py [POLYGONS_NAME=S2_15_3000_k2]"""
import sys, json, math, csv, numpy as np
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'; DP=W+'/draft_pc'; nm=sys.argv[1] if len(sys.argv)>1 else 'S2_15_3000_k2'
mg=json.load(open(W+'/mosaic_georef.json')); res=mg['resolution_map_units_per_px']; ground=res*math.cos(math.radians(42.39))
def m(lon,lat): return (lon*20037508.342789/180, math.log(math.tan((90+lat)*math.pi/360))*6378137)
def poly(f):
    g=f['geometry']; r=g['coordinates'][0] if g['type']=='Polygon' else g['coordinates'][0][0]; return Polygon([m(*c) for c in r]).buffer(0)
g=json.load(open(W+'/w1_georef.json')); x0,y0=g['xmin_topleft'],g['ymax_topleft']; sw,sh=g['size_px']; box=(x0+5*res,x0+(sw-5)*res,y0-(sh-5)*res,y0-5*res)
T=[poly(f) for f in json.load(open(H+'/raw/buildings_1949_1951_20Nov2026.geojson',encoding='utf-8'))['features']]; T=[t for t in T if not t.is_empty and box[0]<=t.centroid.x<=box[1] and box[2]<=t.centroid.y<=box[3]]
D=[poly(f) for f in json.load(open(f'{DP}/draft_sam_{nm}_polygons.geojson'))['features'] if f['properties']['window']=='w1']; D=[d for d in D if not d.is_empty]; tr=STRtree(D)
found=missed=0; groups={'overlap>=50% of hand-made (draft covers it, centre off)':0,'overlap 20-50% (draft covers part)':0,'overlap<20% (nothing there)':0}; det=[]
for t in T:
    near=[D[j] for j in tr.query(t)]; c=[d for d in D if d.centroid.distance(t.centroid)<=5]
    if c: found+=1; continue
    missed+=1; best=max([t.intersection(d).area/t.area for d in near] or [0])
    k='overlap>=50% of hand-made (draft covers it, centre off)' if best>=.5 else ('overlap 20-50% (draft covers part)' if best>=.2 else 'overlap<20% (nothing there)'); groups[k]+=1; det.append((best,t.area))
print('hand-made',len(T),'| found by 5 m rule',found,'| missed',missed)
for k,v in groups.items(): print(f'  {k}: {v}')
a=np.array([x[1] for x in det if x[0]<.2]); print('size of the truly missing (m2): median %.0f'%(np.median(a)) if len(a) else '')
n1=sum(1 for t in T if any(d.intersection(t).area/t.area>=.5 for d in [D[j] for j in tr.query(t)])); print('recall if "found" means a draft outline covers at least half of the hand-made building: %d of %d (%.0f%%)'%(n1,len(T),100*n1/len(T)))
