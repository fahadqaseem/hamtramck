"""update_viewer_v3.py - viewer_whole_v3 = viewer_whole_v2 with the improved numbers (draft_numbers_ALLV2s_classes), the notice banner removed and plain wording. v2 is not touched."""
import json, math, os, shutil
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'; DP=W+'/draft_pc'; SRC=W+'/viewer_whole_v2'; DST=W+'/viewer_whole_v3'
if os.path.exists(DST): raise SystemExit('EXISTS')
shutil.copytree(SRC,DST)
txt=open(SRC+'/data.js',encoding='utf-8').read().split('\n'); get=lambda n: json.loads(next(l for l in txt if l.startswith('var '+n+'='))[len('var '+n+'='):].rstrip(';'))
META,HAND,WINS,L20=get('META'),get('HAND'),get('WINS'),get('L20'); res,xmin,ymax=META['res'],META['xmin'],META['ymax']
def to_px(lon,lat):
    x=lon*20037508.342789/180; y=math.log(math.tan((90+lat)*math.pi/360))*6378137; return [round((x-xmin)/res,1),round((ymax-y)/res,1)]
pts=json.load(open(DP+'/draft_numbers_ALLV2s_classes.geojson'))['features']; pol={f['properties']['id']:f for f in json.load(open(DP+'/draft_sam_ALLP2_c_polygons.geojson'))['features']}
STR={f['properties']['id']:f['properties'] for f in json.load(open(DP+'/draft_streets_ALL.geojson'))['features']}; MAT={int(k):v for k,v in json.load(open(DP+'/material_draft_ALL.json')).items()}
D=[]
for f in pts:
    p=f['properties']; i=p['id']; num=p.get('address_number','') or ''; src=str(p.get('sheet','') or ''); m=MAT.get(i,['',''])
    ring=[to_px(*c) for c in pol[i]['geometry']['coordinates'][0]] if i in pol else []
    D.append({'id':i,'c':to_px(*f['geometry']['coordinates']),'r':ring,'n':num,'nc':p.get('number_confidence','') if num else '','cf':p.get('confidence',''),'ck':bool(p.get('check',True)) if num else True,'rp':False,'mt':m[0],'mc':m[1],'a':p.get('area_m2',''),'w':p.get('window',''),'sh':src,'ns':('' if not num else ('tile' if src.startswith('L') else 'sheet')),'rt':p.get('read_times',''),'st':STR.get(i,{}).get('street_draft',''),'sk':bool(STR.get(i,{}).get('street_check',True)),'sm':'','cl':p.get('number_class','') if num else '','vc':''})
open(DST+'/data.js','w',encoding='utf-8').write('var META='+json.dumps(META)+';\nvar DRAFT='+json.dumps(D,separators=(',',':'))+';\nvar HAND='+json.dumps(HAND,separators=(',',':'))+';\nvar WINS='+json.dumps(WINS)+';\nvar L20='+json.dumps(L20,separators=(',',':'))+';\n')
h=open(SRC+'/index.html',encoding='utf-8').read()
import re
h2=re.sub(r'\s*<div class="banner">.*?</div>','',h,count=1,flags=re.S); assert h2!=h; h=h2
h=h.replace('<title>Hamtramck Sanborn 1949-1951 whole-map draft</title>','<title>Hamtramck Sanborn 1949-1951 building map</title>').replace('Draft building layer on the stitched map','Building layer on the 1949-1951 Sanborn map')
open(DST+'/index.html','w',encoding='utf-8').write(h)
n=len(D); wn=sum(1 for b in D if b['n']); cl={k:sum(1 for b in D if b['cl']==k) for k in ('confident','likely','check')}
open(DST+'/README.txt','w',encoding='utf-8').write(f'''Hamtramck Sanborn 1949-1951 - building map

How to open: unzip the folder and double-click index.html (Chrome or Edge). No internet is needed.

What it shows: the 1949-1951 Sanborn map with {n:,} buildings, each with an outline and a centre point; house numbers where they could be read ({wn:,} buildings);
the street (nearest OpenStreetMap street line; map data (c) OpenStreetMap contributors); a material guess; and, if switched on, the hand-made buildings from the Michigan Tech project for comparison.
Numbers carry a trust class: confident ({cl['confident']:,}), likely ({cl['likely']:,}), check ({cl['check']:,}). Zoom in for the sharper map picture.
Review mode lets a reader correct a building (number, street, verdict), add a missing building and download the corrections as a CSV; they are kept in the reader's browser until downloaded.

Accuracy (measured on the three test windows against the hand-made buildings): about 76 in 100 hand-made buildings have an outline within 5 m; when a house number is given it is right about 65 in 100 times; confident numbers are right 47 of 49 times.
Map tiles and hand-made buildings: Michigan Tech Hamtramck Historic Spatial Archaeology Project (original Sanborn sheets). Please credit them.
''')
print('built',DST,n,'buildings',wn,'numbers',cl)
