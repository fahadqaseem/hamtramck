"""material_from_colour.py - P5 extra: building material from the Sanborn fill colour inside each SAM outline.
yellow = wood, pink/red = brick, blue = concrete/stone (fixed hue bands set in advance, not tuned). Scored against bldg_mat1 of the hand-made
buildings (scoring only). Writes work/draft_pc/material_draft.json {sam_id: [material, share]} .
"""
import json,math,cv2,numpy as np
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
H=r'D:\Pycharm Projects\anthropology\hamtramck'; W=H+r'\work'; DP=W+r'\draft_pc'
mos=np.asarray(Image.open(W+r'\mosaic_L18.png').convert('RGB')); hsv=cv2.cvtColor(mos,cv2.COLOR_RGB2HSV)
mg=json.load(open(W+r'\mosaic_georef.json')); res=mg['resolution_map_units_per_px']; xmin=mg['xmin_topleft']; ymax=mg['ymax_topleft']
def to_px(lon,lat):
    x=lon*20037508.342789/180; y=math.log(math.tan((90+lat)*math.pi/360))*6378137; return (x-xmin)/res,(ymax-y)/res
SAM='draft_sam_S2_15_3000_k2'
P=json.load(open(f'{DP}\\{SAM}_polygons.geojson'))['features']; pts={f['properties']['id']:f for f in json.load(open(f'{DP}\\{SAM}.geojson'))['features']}
out={}
for f in P:
    ring=[to_px(*c) for c in f['geometry']['coordinates'][0]]
    xs=[p[0] for p in ring]; ys=[p[1] for p in ring]; x0,y0,x1,y1=int(min(xs)),int(min(ys)),int(max(xs))+2,int(max(ys))+2
    im=Image.new('L',(x1-x0,y1-y0),0); ImageDraw.Draw(im).polygon([(x-x0,y-y0) for x,y in ring],fill=1); m=np.asarray(im).astype(bool)
    h=hsv[y0:y1,x0:x1]; col=m&(h[...,1]>=76)&(h[...,2]>=115)
    if col.sum()<15: continue
    hue=h[...,0][col].astype(int)
    yel=((hue>=15)&(hue<=45)).sum(); pin=((hue<=12)|(hue>=150)).sum(); blu=((hue>=85)&(hue<=135)).sum(); tot=yel+pin+blu
    if tot<10: continue
    k=int(np.argmax([yel,pin,blu])); out[f['properties']['id']]=[['Wood','Brick','Concrete'][k],round(float([yel,pin,blu][k]/tot),2)]
json.dump(out,open(DP+r'\material_draft.json','w'))
# score against hand-made bldg_mat1 on matched buildings (5 m, nearest)
T=json.load(open(H+r'\raw\buildings_1949_1951_20Nov2026.geojson',encoding='utf-8'))['features']
def cen(g):
    parts=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']; p=max(parts,key=lambda q:len(q[0])); return np.array([to_px(*c) for c in p[0]]).mean(0)
wins=[json.load(open(W+f'\\w{i}_georef.json'))['pixel_offset_in_mosaic'] for i in (1,2,3)]
def inwin(p): return any(o[0]+5<=p[0]<=o[0]+1995 and o[1]+5<=p[1]<=o[1]+1495 for o in wins)
D={i:np.array(to_px(*f['geometry']['coordinates'])) for i,f in pts.items()}
ids=list(D); Dm=np.array([D[i] for i in ids]); gm=res*math.cos(math.radians(42.39))
split=lambda p:'tune' if (int(p[0]//1000)+int(p[1]//1000))%2==0 else 'test'
res_={'tune':[0,0,0],'test':[0,0,0]}; conf={}
for f in T:
    c=cen(f['geometry'])
    if not inwin(c): continue
    d=np.hypot(Dm[:,0]-c[0],Dm[:,1]-c[1])*gm; j=int(d.argmin())
    if d[j]>5: continue
    sid=ids[j]; mat=str(f['properties'].get('bldg_mat1') or '')
    if sid not in out or mat not in ('Wood','Brick','Concrete'): continue
    r=res_[split(c)]; r[0]+=1; r[1]+= out[sid][0]==mat
    conf[(mat,out[sid][0])]=conf.get((mat,out[sid][0]),0)+1
for k,v in res_.items(): print(f'{k}: matched buildings with a colour reading and a wood/brick/concrete label {v[0]}, material right {v[1]} ({v[1]/max(v[0],1):.2f})')
print('draft material given for',len(out),'of',len(P),'buildings; confusion (truth, draft):',conf)
