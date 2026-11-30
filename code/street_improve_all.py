# whole-map copy of street_improve.py: whole-map outlines, level-21 readings of all blocks as candidates
"""street_improve.py - use the numbers along a street to (1) pick between candidate readings, (2) fill gaps, (3) flag outliers.
usage: python street_improve.py IN_NAME OUT_NAME [MAXD_PX] [MINCONF]
Reads draft_pc/draft_numbers_<IN_NAME>.geojson (needs address_number) and the level-21 reading files in work/ocr_tiles.
Rows are found as in street_check.py (two street directions, <=22 m along, <=4 m across, rows of 3+ buildings).
Anchors = the longest steady run (same parity, step <=120, one direction) of the numbers already read in a row (at least 3).
 1. PICK : a building whose number is off the run (or has none) but has another candidate reading within MAXD_PX that fits between its two anchors
           (right parity, strictly between them; at a row end: continues the run, step <=120) takes it. number_source = 'picked'.
 2. FILL (exact)   : unnumbered buildings between two anchors; if their count equals the free same-parity slots between the anchors, they are numbered in order.
                     number_source = 'inferred_exact'.
 3. FILL (spread)  : if there are fewer buildings than slots, numbers are spread along the gap by position. number_source = 'inferred_spread' (a weaker guess).
 4. FLAG : numbers still off their run get street_fit = 'check' (as street_check.py).
Readings are never invented; inferred numbers are labelled. Hand-made buildings are used only for the scoring table at the end.
"""
import sys, os, json, math, collections
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
inn, outn = sys.argv[1], sys.argv[2]; MAXD = float(sys.argv[3]) if len(sys.argv) > 3 else 20; MINC = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
KEEP = {'residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street'}; hist = np.zeros(180)
for w in json.load(open(H + '/raw/osm_streets_hamtramck.json'))['elements']:
    if w.get('tags', {}).get('highway') in KEEP and w.get('geometry'):
        pts = [to_px(p['lon'], p['lat']) for p in w['geometry']]
        for a, b in zip(pts, pts[1:]):
            d = b - a; L = float(np.hypot(*d))
            if L > 0: hist[int(round(math.degrees(math.atan2(d[1], d[0])))) % 180] += L
sm = np.convolve(np.concatenate([hist[-3:], hist, hist[:3]]), np.ones(7) / 7, mode='valid'); d1 = int(np.argmax(sm)); hh = sm.copy()
for k in range(-30, 31): hh[(d1 + k) % 180] = 0
DIRS = [d1, int(np.argmax(hh))]
F = json.load(open(DP + f'/draft_numbers_{inn}.geojson'))['features']; N = len(F)
P = np.array([to_px(*f['geometry']['coordinates']) for f in F])
def digits(s):
    d = ''.join(ch for ch in str(s) if ch.isdigit()); return int(d) if d else 0
cur = [digits(f['properties'].get('address_number')) if f['properties'].get('address_number') else 0 for f in F]   # 0 = none
# polygons for candidate search
pol = {}
for nm in ('draft_sam_ALLP2_c_polygons',):
    for g in json.load(open(f'{DP}/{nm}.geojson'))['features']: pol[g['properties']['id']] = g
B = []
for f in F:
    i = f['properties']['id']; p = None
    if i in pol:
        try:
            p = Polygon([to_px(*c) for c in pol[i]['geometry']['coordinates'][0]]).buffer(0)
            if p.is_empty: p = None
        except Exception: p = None
    B.append(p if p is not None else Point(to_px(*f['geometry']['coordinates'])).buffer(5))
tree = STRtree(B)
reads = []
import glob
for fn in [os.path.basename(p)[:-5] for p in glob.glob(W + '/ocr_tiles/all_L21_r*.json')] + ['clipped_hi']:
    reads += [d for d in json.load(open(f'{W}/ocr_tiles/{fn}.json'))['readings'] if d['conf'] >= MINC]
cands = collections.defaultdict(dict)       # building -> {number: best conf}
for r in reads:
    pt = Point(r['mx'], r['my']); n = digits(r['main'])
    if n == 0: continue
    for j in tree.query(pt.buffer(MAXD)):
        if B[j].distance(pt) <= MAXD: cands[j][n] = max(cands[j].get(n, 0), r['conf'])
for j in range(N):                           # the number already attached always stays a candidate
    if cur[j]: cands[j][cur[j]] = max(cands[j].get(cur[j], 0), 1.0)
ALONG, ACROSS = 22 / res, 4 / res
def run_fit(nums):
    n = len(nums); best = []
    for sign in (1, -1):
        L = [1] * n; prv = [-1] * n
        for j in range(n):
            for i in range(j):
                dlt = (nums[j] - nums[i]) * sign
                if 0 < dlt <= 120 and nums[j] % 2 == nums[i] % 2 and L[i] + 1 > L[j]: L[j] = L[i] + 1; prv[j] = i
        j = int(np.argmax(L)); run = []
        while j != -1: run.append(j); j = prv[j]
        if len(run) > len(best): best = run[::-1]
    return best
new = list(cur); src = ['read' if cur[j] else '' for j in range(N)]; proposals = collections.defaultdict(list)
for ang in DIRS:
    th = math.radians(ang); u = np.array([math.cos(th), math.sin(th)]); v = np.array([-math.sin(th), math.cos(th)]); t = P @ u; s = P @ v
    idx = np.argsort(t); parent = list(range(N))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for ii, i in enumerate(idx):
        for j in idx[ii + 1:]:
            if t[j] - t[i] > ALONG: break
            if abs(s[j] - s[i]) <= ACROSS: parent[find(i)] = find(j)
    groups = collections.defaultdict(list)
    for i in range(N): groups[find(i)].append(i)
    for g in groups.values():
        if len(g) < 3: continue
        g.sort(key=lambda k: t[k]); numbered = [k for k in g if cur[k]]
        if len(numbered) < 3: continue
        run = run_fit([cur[k] for k in numbered]); anchors = [numbered[p] for p in run]
        if len(anchors) < 3: continue
        av = [cur[k] for k in anchors]; sign = 1 if av[-1] > av[0] else -1; par = av[0] % 2; pos = {k: n for n, k in enumerate(g)}
        aset = set(anchors)
        for k in g:
            if k in aset: continue
            before = [a for a in anchors if pos[a] < pos[k]]; after = [a for a in anchors if pos[a] > pos[k]]
            lo = cur[before[-1]] if before else None; hi = cur[after[0]] if after else None
            def ok(c):
                if c % 2 != par: return False
                if lo is not None and hi is not None: return (min(lo, hi) < c < max(lo, hi))
                if lo is not None: return 0 < (c - lo) * sign <= 120
                if hi is not None: return 0 < (hi - c) * sign <= 120
                return False
            alt = [(cf, n) for n, cf in cands.get(k, {}).items() if n != cur[k] and ok(n)]
            if cur[k] and ok(cur[k]): continue
            if alt: proposals[k].append(('picked', max(alt)[1]))
        # exact / spread fill between consecutive anchors
        for a, b in zip(anchors, anchors[1:]):
            pa, pb = pos[a], pos[b]; va, vb = cur[a], cur[b]
            mid = [k for k in g if pa < pos[k] < pb and not cur[k] and k not in proposals]
            slots = [x for x in range(min(va, vb) + 2, max(va, vb), 2)] if va % 2 == vb % 2 else []
            taken = {cur[k] for k in g if cur[k]}; slots = [x for x in slots if x not in taken]
            if va > vb: slots = slots[::-1]
            if not mid or not slots or len(mid) > len(slots): continue
            if len(mid) == len(slots):
                for k, x in zip(mid, slots): proposals[k].append(('inferred_exact', x))
            else:
                for q, k in enumerate(mid):
                    frac = (q + 1) / (len(mid) + 1); x = slots[min(len(slots) - 1, int(frac * len(slots)))]; proposals[k].append(('inferred_spread', x))
used = 0
for k, pr in proposals.items():
    if len({x for _, x in pr}) == 1:               # both street directions must agree
        kind, x = pr[0]; new[k] = x; src[k] = kind; used += 1
for j, f in enumerate(F):
    p = f['properties']
    if src[j] in ('picked', 'inferred_exact', 'inferred_spread'): p['address_number'] = str(new[j]); p['address_text'] = str(new[j]); p['number_source'] = src[j]; p['check'] = True
    elif src[j] == 'read': p['number_source'] = 'read'
json.dump({'type': 'FeatureCollection', 'features': F}, open(DP + f'/draft_numbers_{outn}.geojson', 'w'))
print('proposals applied', used, dict(collections.Counter(src)))
# scoring only
T = json.load(open(H + '/raw/buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']; HB = []
for f in T:
    g = f['geometry']; ring = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]; pts = np.array([to_px(*c) for c in ring]); p = f['properties']
    nums = {str(p[k]).replace('.0', '') for k in ('house_num', 'house_num2', 'house_num3', 'house_num4', 'house_num5', 'house_num6') if p.get(k) not in (None, '')}
    if nums: HB.append((pts.mean(0), nums))
hc = np.array([c for c, _ in HB]); tab = collections.defaultdict(lambda: [0, 0]); matched = 0; correct_all = {'before': 0, 'after': 0}
for j in range(N):
    d = np.hypot(*(hc - P[j]).T); k = int(np.argmin(d))
    if d[k] > 5 / res: continue
    matched += 1; w = F[j]['properties']['window']
    if cur[j] and str(cur[j]) in HB[k][1]: correct_all['before'] += 1
    if new[j] and str(new[j]) in HB[k][1]: correct_all['after'] += 1
    if src[j] not in ('read', '') and cur[j]: tab['replaced a number (was right / now right)'][0] += int(str(cur[j]) in HB[k][1]); tab['replaced a number (was right / now right)'][1] += int(str(new[j]) in HB[k][1])
    if src[j] not in ('read', '') and not cur[j]: tab['filled a blank (n / right)'][0] += 1; tab['filled a blank (n / right)'][1] += int(str(new[j]) in HB[k][1])
    if src[j] != 'read' and src[j]:
        tab[src[j]][0] += 1; tab[src[j]][1] += int(str(new[j]) in HB[k][1])
        tab[src[j] + ' (' + w + ')'][0] += 1; tab[src[j] + ' (' + w + ')'][1] += int(str(new[j]) in HB[k][1])
print('hand-made-matched buildings', matched, '| number correct before', correct_all['before'], '-> after', correct_all['after'])
for k, (n, r) in sorted(tab.items()): print(f'  {k:28s}: {n:4d} scored, {r:4d} right ({(r / n if n else 0):.0%})')
