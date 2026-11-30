"""build_viewer_all.py - whole-map copy of the offline map viewer (new folder work/viewer_whole_v1; the existing viewers are not touched).
Uses the same page and tiles as work/viewer; only data.js is new: 12,272 draft buildings (outlines, numbers, trust class, street, material guess) from work/whole_map_draft + draft_streets_ALL + material_draft_ALL,
the hand-made outlines (geometry and safe fields only), the three test windows, and the level-20 tiles of the windows.
usage: python build_viewer_all.py
"""
import json, math, os, shutil, re, zipfile
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'; SRC = W + '/viewer'; DST = W + '/viewer_whole_v1'
if os.path.exists(DST): raise SystemExit('EXISTS ' + DST + ' - not overwriting')
os.makedirs(DST)
txt = open(SRC + '/data.js', encoding='utf-8').read().split('\n')
get = lambda name: json.loads(next(l for l in txt if l.startswith('var ' + name + '='))[len('var ' + name + '='):].rstrip(';'))
META, HAND, WINS, L20 = get('META'), get('HAND'), get('WINS'), get('L20')
res, xmin, ymax = META['res'], META['xmin'], META['ymax']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return [round((x - xmin) / res, 1), round((ymax - y) / res, 1)]
pts = json.load(open(DP + '/draft_numbers_ALLVs_classes.geojson'))['features']
pol = {f['properties']['id']: f for f in json.load(open(DP + '/draft_sam_ALLP2_c_polygons.geojson'))['features']}
STR = {f['properties']['id']: f['properties'] for f in json.load(open(DP + '/draft_streets_ALL.geojson'))['features']}
MAT = {int(k): v for k, v in json.load(open(DP + '/material_draft_ALL.json')).items()}
D = []
for f in pts:
    p = f['properties']; i = p['id']; num = p.get('address_number', '') or ''; src = str(p.get('sheet', '') or ''); m = MAT.get(i, ['', ''])
    ring = [to_px(*c) for c in pol[i]['geometry']['coordinates'][0]] if i in pol else []
    D.append({'id': i, 'c': to_px(*f['geometry']['coordinates']), 'r': ring, 'n': num, 'nc': p.get('number_confidence', '') if num else '', 'cf': p.get('confidence', ''), 'ck': bool(p.get('check', True)) if num else True, 'rp': False,
              'mt': m[0], 'mc': m[1], 'a': p.get('area_m2', ''), 'w': p.get('window', ''), 'sh': src, 'ns': ('' if not num else ('tile' if src.startswith('L') else 'sheet')), 'rt': p.get('read_times', ''),
              'st': STR.get(i, {}).get('street_draft', ''), 'sk': bool(STR.get(i, {}).get('street_check', True)), 'sm': '', 'cl': p.get('number_class', '') if num else '', 'vc': ''})
shutil.copytree(SRC + '/tiles', DST + '/tiles'); shutil.copytree(SRC + '/tiles20', DST + '/tiles20')
open(DST + '/data.js', 'w', encoding='utf-8').write('var META=' + json.dumps(META) + ';\nvar DRAFT=' + json.dumps(D, separators=(',', ':')) + ';\nvar HAND=' + json.dumps(HAND, separators=(',', ':')) + ';\nvar WINS=' + json.dumps(WINS) + ';\nvar L20=' + json.dumps(L20, separators=(',', ':')) + ';\n')
html = open(SRC + '/index.html', encoding='utf-8').read()
a = "var w1=WINS[0]; fit(w1.x,w1.y,w1.w,w1.h);})();"; assert a in html; html = html.replace(a, "fit(0,0,MW,MH);})();")
html = html.replace('<title>Hamtramck Sanborn 1949-1951 draft layer</title>', '<title>Hamtramck Sanborn 1949-1951 whole-map draft</title>')
html = html.replace('<b>Work in progress.</b>', '<b>Work in progress - whole map.</b>')
open(DST + '/index.html', 'w', encoding='utf-8').write(html)
n = len(D); wn = sum(1 for b in D if b['n']); cl = {k: sum(1 for b in D if b['cl'] == k) for k in ('confident', 'likely', 'check')}
open(DST + '/README.txt', 'w', encoding='utf-8').write(f'''Hamtramck Sanborn 1949-1951 - whole-map draft (work in progress)

HOW TO OPEN: unzip the folder, then double-click index.html (Chrome or Edge). No internet is needed.

WHAT IT SHOWS: the old map with a draft layer (not checked by people): {n:,} buildings, each with an outline and a centre point; house numbers where they could be read ({wn:,} buildings);
a draft street (nearest OpenStreetMap street line; map data (c) OpenStreetMap contributors); a material guess; and (switch it on) the hand-made buildings from the Michigan Tech project to compare.
Numbers have a trust class: confident ({cl['confident']:,}), likely ({cl['likely']:,}), check ({cl['check']:,}). Start with "check". Zoom in to the three dashed windows to see the sharper level-20 map tiles.
Tick 'Review mode' to correct a building (number, street, verdict), add a missing building and download your corrections as a CSV; they are saved in your browser only.

LIMITS: about 24 in 100 hand-made buildings still have no draft outline nearby; about 57 in 100 numbers are right when one is given on the test windows (confident numbers: 47 of 49 right); street names come from OpenStreetMap street lines;
material guesses are weak for brick. The sharper level-20 tiles exist for the three windows only.
Map tiles and hand-made buildings: Michigan Tech Hamtramck Historic Spatial Archaeology Project (original Sanborn sheets). Please credit them.
''')
print('built', DST, '|', n, 'buildings |', 'data.js %.1f MB' % (os.path.getsize(DST + '/data.js') / 1e6))
