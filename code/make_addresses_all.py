"""make_addresses_all.py - whole-map draft table: one row per building (outline + centre from draft_sam_ALLP2_c, street from draft_streets_ALL, number from draft_numbers_ALLNs_c0.5 with street_fit).
usage: python make_addresses_all.py [NUMBERS_NAME=ALLNs_c0.5]   writes work/whole_map_draft/{draft_buildings_all.csv, draft_points_all.geojson, draft_outlines_all.geojson, README.txt}
number_class: confident = follows its street and tile and sheet agree; likely = follows its street; check = the rest; none = no number. (Every row is a first draft.)"""
import sys, json, csv, os, shutil
H='D:/Pycharm Projects/anthropology/hamtramck'; W=H+'/work'; DP=W+'/draft_pc'; OUT=W+'/whole_map_draft'; os.makedirs(OUT,exist_ok=True)
nm=sys.argv[1] if len(sys.argv)>1 else 'ALLVs_classes'
S={f['properties']['id']:f['properties'] for f in json.load(open(DP+'/draft_streets_ALL.geojson'))['features']}
N=json.load(open(f'{DP}/draft_numbers_{nm}.geojson'))['features']; rows=[]; feats=[]
for f in N:
    p=f['properties']; i=p['id']; s=S.get(i,{}); num=p.get('address_number') or ''; st=(s.get('street_draft') or '').title()
    fit=p.get('street_fit','') if num else ''; cls=p.get('number_class') or ('none' if not num else 'check')
    r={'id':i,'lon':round(f['geometry']['coordinates'][0],7),'lat':round(f['geometry']['coordinates'][1],7),'area_m2':p.get('area_m2'),'window':p.get('window'),'outline_pass':p.get('pass',1),'address_number':num,'street':st,'address_draft':(f'{num} {st}'.strip() if num and st else ''),'number_class':cls,'street_fit':fit,'number_confidence':p.get('number_confidence',''),'street_check_flag':s.get('street_check',True),'source':'draft - to be checked'}
    rows.append(r); feats.append({'type':'Feature','geometry':f['geometry'],'properties':r})
with open(OUT+'/draft_buildings_all.csv','w',newline='',encoding='utf-8') as fh: w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump({'type':'FeatureCollection','features':feats},open(OUT+'/draft_points_all.geojson','w'))
shutil.copyfile(DP+'/draft_sam_ALLP2_c_polygons.geojson',OUT+'/draft_outlines_all.geojson')
import collections; c=collections.Counter(r['number_class'] for r in rows)
print(len(rows),'buildings |',dict(c),'| with street',sum(1 for r in rows if r['street']),'| full address',sum(1 for r in rows if r['address_draft']))
open(OUT+'/README.txt','w').write('Whole-map draft (1949-1951 Sanborn map): draft_buildings_all.csv (one row per building), draft_points_all.geojson (centres + same columns), draft_outlines_all.geojson (outlines; property id matches).\nAll values are a first draft. number_class: confident / likely / check / none. outline_pass: 1 = first outline pass, 2 = second pass (extra buildings found later).\nNumbers come from the sharpest map tiles, then the map sheets where the tiles gave none; streets from the nearest OpenStreetMap street line.\n')
