# whole-map copy of attach_numbers_tiles.py: same rules, whole-map outlines draft_sam_ALLP2_c
"""attach_numbers_tiles.py - attach numbers read from the sharp level-20 tiles to the SAM buildings (same rules as attach_numbers.py).
usage: python attach_numbers_tiles.py NAME MAX_DIST_PX MIN_CONF OCR_JSON [OCR_JSON ...]
Readings already carry mosaic pixel positions (mx, my). Writes work/draft_pc/draft_numbers_NAME.geojson. The hand-made buildings are never used here.
"""
import sys, json, math
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
import os
def okl(m):
    # house numbers on this map are 4 digits, or 5 digits starting 10-13 (from the hand-made list: 342 four-digit, 51 five-digit); 3-digit readings are fragments
    return (not os.environ.get('NUMRULE')) or len(m) == 4 or (len(m) == 5 and m[:2] in ('10', '11', '12', '13'))
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
name, maxd, minconf, files = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]
SAM = 'draft_sam_ALLP2_c'  # whole-map outlines (first + second pass)
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return (x - xmin) / res, (ymax - y) / res
pts = json.load(open(f'{DP}\\{SAM}.geojson'))['features']; pol = {f['properties']['id']: f for f in json.load(open(f'{DP}\\{SAM}_polygons.geojson'))['features']}
B = []
for f in pts:
    i = f['properties']['id']; px = to_px(*f['geometry']['coordinates']); p = None
    if i in pol:
        try:
            p = Polygon([to_px(*c) for c in pol[i]['geometry']['coordinates'][0]]).buffer(0)
            if p.is_empty: p = None
        except Exception: p = None
    B.append({'id': i, 'poly': p if p is not None else Point(px).buffer(5), 'f': f})
tree = STRtree([b['poly'] for b in B])
R = []
for fo in files:
    o = json.load(open(fo))
    for d in o['readings']:
        if d['conf'] >= minconf and okl(d['main']): R.append({**d, 'sheet': f"L{o.get('level', 20)} tiles w{o['window']} x{o['upscale']}"})
R.sort(key=lambda r: -r['conf']); U = []
for r in R:
    dup = [u for u in U if u['text'] == r['text'] and math.hypot(u['mx'] - r['mx'], u['my'] - r['my']) < 14]
    if dup: dup[0]['n'] = dup[0].get('n', 1) + 1          # the same number read again (another enlargement or an overlapping crop)
    else: U.append(r)
owner = {}
for r in U:
    P = Point(r['mx'], r['my']); cands = tree.query(P.buffer(maxd))
    dl = sorted((B[j]['poly'].distance(P), j) for j in cands if B[j]['poly'].distance(P) <= maxd)
    for dist, j in dl:
        if j not in owner: owner[j] = (r, dist); break
out = []
for j, b in enumerate(B):
    f = json.loads(json.dumps(b['f'])); p = f['properties']
    if j in owner:
        r, d = owner[j]; p.update({'address_number': r['main'], 'address_text': r['text'], 'number_confidence': r['conf'], 'check': bool(r['conf'] < 0.9), 'repaired': False, 'sheet': r['sheet'], 'read_times': r.get('n', 1)})
    else: p.update({'address_number': '', 'check': True, 'repaired': False})
    out.append(f)
json.dump({'type': 'FeatureCollection', 'features': out}, open(f'{DP}\\draft_numbers_{name}.geojson', 'w'))
print(f'{name}: readings {len(R)} -> {len(U)} after merging duplicates | with a number {len(owner)} of {len(B)}')
