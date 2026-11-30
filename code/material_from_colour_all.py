"""material_from_colour_all.py (whole-map copy, no scoring part; writes material_draft_ALL.json) -- original text: material_from_colour.py - P5 extra: building material from the Sanborn fill colour inside each SAM outline.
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
SAM='draft_sam_ALLP2_c'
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
json.dump(out,open(DP+r'\material_draft_ALL.json','w')); print('material guesses',len(out),'of',len(P))
