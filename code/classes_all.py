"""classes_all.py - trust classes for the whole-map numbers and how often each class is right on the hand-made buildings (scoring only).
usage: python classes_all.py FINAL_NAME(with street_fit) TILE_NAME SHEET_NAME OUT_JSON
confident = number follows its street AND the sharp tile and the map sheet read the same number for that building; likely = follows its street; check = the rest; none = no number."""
import sys, json, math, collections, numpy as np
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'; DP=W+'/draft_pc'
fin,tn,sn,outj=sys.argv[1:5]
L=lambda n: {f['properties']['id']:f for f in json.load(open(f'{DP}/draft_numbers_{n}.geojson'))['features']}
F,T,S=L(fin),L(tn),L(sn)
mg=json.load(open(W+'/mosaic_georef.json')); res=mg['resolution_map_units_per_px']; xmin=mg['xmin_topleft']; ymax=mg['ymax_topleft']
def to_px(lon,lat): return np.array([(lon*20037508.342789/180-xmin)/res,(ymax-math.log(math.tan((90+lat)*math.pi/360))*6378137)/res])
cls={}
for i,f in F.items():
    p=f['properties']; num=p.get('address_number')
    if not num: cls[i]='none'; continue
    fit=p.get('street_fit')=='fits its street'; a=T[i]['properties'].get('address_number'); b=S[i]['properties'].get('address_number'); agree=bool(a and b and a==b)
    cls[i]='confident' if (fit and agree) else ('likely' if fit else 'check'); p['number_class']=cls[i]; p['sources_agree']=agree
json.dump({'type':'FeatureCollection','features':list(F.values())},open(f'{DP}/draft_numbers_{fin}_classes.geojson','w'))
Tt=json.load(open(H+'/raw/buildings_1949_1951_20Nov2026.geojson',encoding='utf-8'))['features']; HB=[]
for f in Tt:
    g=f['geometry']; ring=g['coordinates'][0] if g['type']=='Polygon' else g['coordinates'][0][0]; c=np.mean([to_px(*q) for q in ring],0); p=f['properties']
    nums={str(p[k]).replace('.0','') for k in ('house_num','house_num2','house_num3','house_num4','house_num5','house_num6') if p.get(k) not in (None,'')}
    if nums: HB.append((c,nums))
hc=np.array([c for c,_ in HB]); P={i:to_px(*f['geometry']['coordinates']) for i,f in F.items()}; tab=collections.defaultdict(lambda:[0,0])
for i,f in F.items():
    if cls[i]=='none': continue
    d=np.hypot(*(hc-P[i]).T); k=int(d.argmin())
    if d[k]<=5/res: tab[cls[i]][0]+=1; tab[cls[i]][1]+=int(str(f['properties']['address_number']) in HB[k][1])
cnt=collections.Counter(cls.values()); print('all buildings:',dict(cnt))
for k,(n,r) in tab.items(): print(f'  {k:10s}: {n:3d} scored, {r:3d} right ({r/n:.0%})')
json.dump({k:{'scored':n,'right':r,'buildings':cnt[k]} for k,(n,r) in tab.items()},open(outj,'w'))
