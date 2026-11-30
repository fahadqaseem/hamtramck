# whole-map copy of attach_numbers.py: same rules, whole-map outlines draft_sam_ALLP2_c
"""attach_numbers.py - P3d: map the number readings from the sheets onto the mosaic, attach them to the SAM buildings, optionally repair with the street pattern.
usage: python attach_numbers.py NAME MAX_DIST_PX MIN_CONF REPAIR(0/1)
Reads work/ocr_sheets/*_ocr.json, work/sheet_registration/*.json, work/draft_pc/draft_sam_S2_15_3000_k2(.geojson, _polygons.geojson)
Writes work/draft_pc/draft_numbers_NAME.geojson (points with address_number, confidence, check, repaired, source "draft", window) and prints a summary.
Never looks at the hand-made buildings.
"""
import sys, os, json, glob, math
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
import os
def okl(m):
    # house numbers on this map are 4 digits, or 5 digits starting 10-13 (from the hand-made list: 342 four-digit, 51 five-digit); 3-digit readings are fragments
    return (not os.environ.get('NUMRULE')) or len(m) == 4 or (len(m) == 5 and m[:2] in ('10', '11', '12', '13'))
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
name, maxd, minconf, repair = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
SAM = 'draft_sam_ALLP2_c'
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137
    return (x - xmin) / res, (ymax - y) / res
pts = json.load(open(f'{DP}\\{SAM}.geojson'))['features']; pol = {f['properties']['id']: f for f in json.load(open(f'{DP}\\{SAM}_polygons.geojson'))['features']}
B = []   # buildings
for f in pts:
    i = f['properties']['id']; px = to_px(*f['geometry']['coordinates'])
    p = None
    if i in pol:
        try:
            p = Polygon([to_px(*c) for c in pol[i]['geometry']['coordinates'][0]]).buffer(0)
            if p.is_empty: p = None
        except Exception: p = None
    B.append({'id': i, 'px': px, 'poly': p if p is not None else Point(px).buffer(5), 'f': f})
tree = STRtree([b['poly'] for b in B])
# readings -> mosaic pixels
R = []
for fo in sorted(glob.glob(W + r'\ocr_sheets\*_ocr.json')):
    o = json.load(open(fo)); reg = json.load(open(W + f'\\sheet_registration\\{o["sheet"]}.json')); Hm = np.array(reg['H'])
    for d in o['readings']:
        v = Hm @ np.array([d['x'] * reg['shrink_x'], d['y'] * reg['shrink_y'], 1.0]); mx, my = v[0] / v[2], v[1] / v[2]
        R.append({**d, 'mx': mx, 'my': my, 'sheet': o['sheet'], 'scale_class': reg.get('scale_class', '')})
R = [r for r in R if r['conf'] >= minconf and okl(r['main'])]
# merge duplicates (same text, close on the mosaic): keep the most confident
R.sort(key=lambda r: -r['conf']); U = []
for r in R:
    if not any(u['text'] == r['text'] and math.hypot(u['mx'] - r['mx'], u['my'] - r['my']) < 14 for u in U): U.append(r)
# attach, most confident first, each building takes at most one reading
owner = {}
for r in U:
    cands = tree.query(Point(r['mx'], r['my']).buffer(maxd))
    dl = sorted(((B[j]['poly'].distance(Point(r['mx'], r['my'])), j) for j in cands if B[j]['poly'].distance(Point(r['mx'], r['my'])) <= maxd))
    for dist, j in dl:
        if j not in owner: owner[j] = (r, dist); break
# repair with the street pattern: a doubtful reading (confidence < 0.9) is replaced by a nearby neighbour-based value that differs in at most one digit
def edit1(a, b): return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 1
rep = set(); newval = {}
if repair:
    for j, (r, d) in owner.items():
        if r['conf'] >= 0.9: continue
        c = B[j]['px']; nb = []
        for k, (r2, d2) in owner.items():
            if k != j and r2['conf'] >= 0.9 and math.hypot(B[k]['px'][0] - c[0], B[k]['px'][1] - c[1]) <= 110: nb.append(int(r2['main']))
        if len(nb) < 2: continue
        cand = {m + 2 * s for m in nb for s in range(-4, 5)}
        if int(r['main']) in cand: continue
        fix = [x for x in cand if edit1(str(x), r['main'])]
        if len(fix) == 1: newval[j] = str(fix[0]); rep.add(j)
out = []; with_num = 0
for j, b in enumerate(B):
    f = json.loads(json.dumps(b['f'])); p = f['properties']
    if j in owner:
        r, d = owner[j]; num = newval.get(j, r['main']); with_num += 1
        p.update({'address_number': num, 'address_text': r['text'], 'number_confidence': r['conf'], 'check': bool(r['conf'] < 0.9 or j in rep), 'repaired': j in rep, 'sheet': r['sheet']})
    else:
        p.update({'address_number': '', 'check': True, 'repaired': False})
    out.append(f)
json.dump({'type': 'FeatureCollection', 'features': out}, open(f'{DP}\\draft_numbers_{name}.geojson', 'w'))
print(f'{name}: readings {len(R)} -> {len(U)} after merging duplicates | buildings {len(B)} | with a number {with_num} | repaired {len(rep)}')
