"""numbers_diagnose.py - why are draft numbers wrong or missing? (scoring/diagnosis only; the hand-made buildings are never used to make the draft)
usage: python numbers_diagnose.py DRAFT_NAME      (draft_pc/draft_numbers_<NAME>.geojson, three windows)
Wrong numbers are put in the first matching group:  N = the number belongs to a neighbouring hand-made building (within 25 m);  E = 1-2 digits differ from the true number (reading error);
S = differs by an even step of at most 20 from the true number (a neighbour's number on the same side);  O = other.
For right/wrong/blank buildings it also counts how often the true number was read within 20 px (so a better choice among readings could have found it).
"""
import sys, json, math, glob, collections, numpy as np
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'; DP=W+'/draft_pc'; nm=sys.argv[1]
mg=json.load(open(W+'/mosaic_georef.json')); res=mg['resolution_map_units_per_px']; xmin=mg['xmin_topleft']; ymax=mg['ymax_topleft']; ground=res*math.cos(math.radians(42.39))
def to_px(lon,lat): return np.array([(lon*20037508.342789/180-xmin)/res,(ymax-math.log(math.tan((90+lat)*math.pi/360))*6378137)/res])
wins=[json.load(open(W+f'/w{i}_georef.json'))['pixel_offset_in_mosaic'] for i in (1,2,3)]
def inwin(p): return any(o[0]+5<=p[0]<=o[0]+1995 and o[1]+5<=p[1]<=o[1]+1495 for o in wins)
F=json.load(open(f'{DP}/draft_numbers_{nm}.geojson'))['features']; P=np.array([to_px(*f['geometry']['coordinates']) for f in F])
T=json.load(open(H+'/raw/buildings_1949_1951_20Nov2026.geojson',encoding='utf-8'))['features']; HB=[]
for f in T:
    g=f['geometry']; ring=g['coordinates'][0] if g['type']=='Polygon' else g['coordinates'][0][0]; c=np.mean([to_px(*q) for q in ring],0); p=f['properties']
    nums={str(p[k]).replace('.0','') for k in ('house_num','house_num2','house_num3','house_num4','house_num5','house_num6') if p.get(k) not in (None,'')}
    if nums and inwin(c): HB.append((c,nums))
hc=np.array([c for c,_ in HB])
reads=[]
for fn in glob.glob(W+'/ocr_tiles/all_L21_r*.json')+[W+'/ocr_tiles/clipped_hi.json']: reads+=[d for d in json.load(open(fn))['readings'] if d['conf']>=0.5]
rp=np.array([[d['mx'],d['my']] for d in reads]); rn=[d['main'] for d in reads]
def ed(a,b):
    if len(a)!=len(b): return 9
    return sum(x!=y for x,y in zip(a,b))
cnt=collections.Counter(); avail=collections.Counter()
for i,f in enumerate(F):
    d=np.hypot(*(hc-P[i]).T); k=int(d.argmin())
    if d[k]>5/res: continue
    true=HB[k][1]; num=f['properties'].get('address_number') or ''
    near=np.hypot(*(rp-P[i]).T)<=20; got=any(rn[j] in true for j in np.nonzero(near)[0])
    if not num: grp='blank'; avail['blank, true number read nearby' if got else 'blank, true number not read']+=1; cnt[grp]+=1; continue
    if num in true: cnt['right']+=1; continue
    nb=[j for j in range(len(HB)) if j!=k and np.hypot(*(hc[j]-P[i]))<=25/ground and num in HB[j][1]]
    if nb: grp='N neighbour building has this number'
    elif any(ed(num,t)<=2 for t in true): grp='E 1-2 digits differ (reading error)'
    elif any(num.isdigit() and t.isdigit() and abs(int(num)-int(t))<=20 and (int(num)-int(t))%2==0 for t in true): grp='S nearby number on same side'
    else: grp='O other'
    cnt[grp]+=1; avail['wrong, true number read nearby' if got else 'wrong, true number not read']+=1
tot=sum(v for k,v in cnt.items() if k!='blank'); print('scored buildings with a draft outline:',sum(cnt.values()))
for k,v in sorted(cnt.items()): print(f'  {k:42s} {v}')
for k,v in sorted(avail.items()): print(f'  {k:42s} {v}')
# examples of 'other'
ex=[]
for i,f in enumerate(F):
    d=np.hypot(*(hc-P[i]).T); k=int(d.argmin())
    if d[k]>5/res: continue
    num=f['properties'].get('address_number') or ''
    if num and num not in HB[k][1]: ex.append((num,sorted(HB[k][1]),f['properties'].get('number_confidence'),f['properties'].get('number_class'),round(float(HB[k][0][0])),round(float(HB[k][0][1]))))
print('wrong examples (draft number, true numbers, conf, class, x, y):'); [print('  ',e) for e in ex[:30]]
# accuracy of the draft number by its length, and the length of the true numbers
tl=collections.Counter(len(t) for c,n in HB for t in n if t.isdigit()); print('true number lengths (hand-made, 3 windows):',dict(tl))
by=collections.defaultdict(lambda:[0,0])
for i,f in enumerate(F):
    d=np.hypot(*(hc-P[i]).T); k=int(d.argmin()); num=f['properties'].get('address_number') or ''
    if d[k]>5/res or not num: continue
    by[len(num)][0]+=1; by[len(num)][1]+=int(num in HB[k][1])
print('draft number accuracy by length:',{k:f'{r}/{n}' for k,(n,r) in sorted(by.items())})
alln=collections.Counter(len(f['properties'].get('address_number') or '') for f in F); print('all buildings by number length:',dict(alln))
