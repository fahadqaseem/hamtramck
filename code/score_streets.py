"""score_streets.py - score the draft street names of one window against the street field of the hand-made buildings (for scoring only).
usage: python score_streets.py WINDOW(1-3) [DRAFT_STREETS_GEOJSON]
A hand-made building counts as found when a draft point lies within 5 m (nearest first). Its street counts as right when the draft street name is close
to the hand-made one (spelling distance <= 2, or one name starts with the other). TUNE/TEST split as in score_draft.py (1000 x 1000 px blocks, (bx+by) even = TUNE).
"""
import sys, json, math, re
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
wi = int(sys.argv[1]); path = sys.argv[2] if len(sys.argv) > 2 else DP + f'\\draft_streets_w{wi}.geojson'
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; gm = res * math.cos(math.radians(42.39))
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[len(b)]
def same(a, b):
    a, b = re.sub(r'[^A-Z]', '', a.upper()), re.sub(r'[^A-Z]', '', b.upper())
    return bool(a and b and (lev(a, b) <= 2 or a.startswith(b[:5]) or b.startswith(a[:5]) or b in a or a in b))
D = json.load(open(path))['features']; Dp = np.array([to_px(*f['geometry']['coordinates']) for f in D])
g = json.load(open(W + f'\\w{wi}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']
T = json.load(open(H + r'\raw\buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']
def cen(geo):
    parts = [geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']; p = max(parts, key=lambda q: len(q[0])); return np.array([to_px(*c) for c in p[0]]).mean(0)
split = lambda p: 'tune' if (int(p[0] // 1000) + int(p[1] // 1000)) % 2 == 0 else 'test'
rows = []
for f in T:
    c = cen(f['geometry'])
    if not (ox + 5 <= c[0] <= ox + 1995 and oy + 5 <= c[1] <= oy + 1495): continue
    d = np.hypot(Dp[:, 0] - c[0], Dp[:, 1] - c[1]) * gm; j = int(d.argmin())
    if d[j] > 5: rows.append((split(c), None, f['properties'].get('st_nam') or '', None)); continue
    rows.append((split(c), D[j]['properties'], f['properties'].get('st_nam') or '', j))
for sp in ('tune', 'test', 'all'):
    R = [r for r in rows if sp == 'all' or r[0] == sp]; found = [r for r in R if r[1] is not None]; given = [r for r in found if r[1].get('street_draft')]; ok = [r for r in given if same(r[1]['street_draft'], r[2])]
    sure = [r for r in given if not r[1].get('street_check')]; sure_ok = [r for r in sure if same(r[1]['street_draft'], r[2])]
    print(f'[{sp}] hand-made {len(R)} | found {len(found)} | street given {len(given)} (coverage {len(given)/max(len(found),1):.2f}) | street right {len(ok)} (accuracy when given {len(ok)/max(len(given),1):.2f}) | right of all found {len(ok)/max(len(found),1):.2f} | confident ones: {len(sure)} given, {len(sure_ok)} right ({len(sure_ok)/max(len(sure),1):.2f})')
import collections
wrong = collections.Counter((r[2], r[1]['street_draft']) for r in rows if r[1] is not None and r[1].get('street_draft') and not same(r[1]['street_draft'], r[2]))
missing = collections.Counter(r[2] for r in rows if r[1] is not None and not r[1].get('street_draft'))
print('most common wrong (truth, draft):', wrong.most_common(8)); print('no street given, by truth street:', missing.most_common(8))
