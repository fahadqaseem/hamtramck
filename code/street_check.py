"""street_check.py - "does this number fit its street?"  (a confidence flag, not a corrector; nothing is changed or invented)
usage: python street_check.py NUMBERS_NAME OUT_NAME       reads draft_pc/draft_numbers_<NUMBERS_NAME>.geojson, writes draft_numbers_<OUT_NAME>.geojson with property street_fit
1. Rows: two buildings are linked if their centres are within 22 m along a street direction and within 4 m across it (both street directions are tried; the two directions
   are the two main directions of the OpenStreetMap street lines); connected groups of 3 or more buildings are rows.
2. Along each row (in order along the street) the numbers should rise or fall steadily, keep the same odd/even parity and change by at most 120 per step.
   The longest such run of numbers is found; numbers on it get street_fit = "fits its street", other numbers in the row "check", numbers in no clear row "not in a row".
3. If the file also has the hand-made buildings' numbers nearby (within 5 m) the table of how often each group is right is printed (scoring only).
"""
import sys, json, math, collections
import numpy as np
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
name, outn = sys.argv[1], sys.argv[2]
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
# the two main street directions from the OpenStreetMap lines (length-weighted histogram of angles modulo 180)
KEEP = {'residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street'}; hist = np.zeros(180)
for w in json.load(open(H + '/raw/osm_streets_hamtramck.json'))['elements']:
    if w.get('tags', {}).get('highway') in KEEP and w.get('geometry'):
        pts = [to_px(p['lon'], p['lat']) for p in w['geometry']]
        for a, b in zip(pts, pts[1:]):
            d = b - a; L = float(np.hypot(*d))
            if L > 0: hist[int(round(math.degrees(math.atan2(d[1], d[0])))) % 180] += L
sm = np.convolve(np.concatenate([hist[-3:], hist, hist[:3]]), np.ones(7) / 7, mode='valid'); d1 = int(np.argmax(sm)); hh = sm.copy()
for k in range(-30, 31): hh[(d1 + k) % 180] = 0
d2 = int(np.argmax(hh)); DIRS = [d1, d2]; print('street directions (image angle, degrees, y down):', DIRS)
F = json.load(open(DP + f'/draft_numbers_{name}.geojson'))['features']
P = np.array([to_px(*f['geometry']['coordinates']) for f in F]); has = [bool(f['properties'].get('address_number')) for f in F]
ALONG, ACROSS = 22 / res, 4 / res
def run_fit(nums_in_order):
    """longest strictly monotone run, same parity, step <= 120 (either direction) -> set of positions"""
    n = len(nums_in_order); best = []
    for sign in (1, -1):
        L = [1] * n; prv = [-1] * n
        for j in range(n):
            for i in range(j):
                dlt = (nums_in_order[j] - nums_in_order[i]) * sign
                if 0 < dlt <= 120 and nums_in_order[j] % 2 == nums_in_order[i] % 2 and L[i] + 1 > L[j]: L[j] = L[i] + 1; prv[j] = i
        j = int(np.argmax(L)); run = []
        while j != -1: run.append(j); j = prv[j]
        if len(run) > len(best): best = run
    return set(best)
status = {i: 'not in a row' for i in range(len(F)) if has[i]}; fits = set(); rowed = set(); rows_n = 0
for ang in DIRS:
    th = math.radians(ang); u = np.array([math.cos(th), math.sin(th)]); v = np.array([-math.sin(th), math.cos(th)]); t = P @ u; s = P @ v
    idx = np.argsort(t); parent = list(range(len(F)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for ii, i in enumerate(idx):
        for j in idx[ii + 1:]:
            if t[j] - t[i] > ALONG: break
            if abs(s[j] - s[i]) <= ACROSS: parent[find(i)] = find(j)
    groups = collections.defaultdict(list)
    for i in range(len(F)): groups[find(i)].append(i)
    for g in groups.values():
        if len(g) < 3: continue
        rows_n += 1; g.sort(key=lambda k: t[k]); numbered = [k for k in g if has[k]]
        digits = []
        for k in numbered:
            dgt = ''.join(ch for ch in str(F[k]['properties']['address_number']) if ch.isdigit()); digits.append(int(dgt) if dgt else 0)
        if len(numbered) < 3: continue
        run = run_fit(digits)
        for pos, k in enumerate(numbered):
            rowed.add(k)
            if pos in run: fits.add(k)
for i in status:
    status[i] = 'fits its street' if i in fits else ('check' if i in rowed else 'not in a row')
for i, f in enumerate(F):
    if has[i]: f['properties']['street_fit'] = status[i]
json.dump({'type': 'FeatureCollection', 'features': F}, open(DP + f'/draft_numbers_{outn}.geojson', 'w'))
cnt = collections.Counter(status.values()); print('rows found', rows_n, '| numbers:', dict(cnt))
# scoring only: how often is each group right (draft building within 5 m of a hand-made centre; number equal to one of its numbers)
T = json.load(open(H + '/raw/buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']; HB = []
for f in T:
    g = f['geometry']; ring = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]; pts = np.array([to_px(*c) for c in ring]); p = f['properties']
    nums = {str(p[k]).replace('.0', '') for k in ('house_num', 'house_num2', 'house_num3', 'house_num4', 'house_num5', 'house_num6') if p.get(k) not in (None, '')}
    if nums: HB.append((pts.mean(0), nums))
tab = collections.defaultdict(lambda: [0, 0])
for i in status:
    d = [np.hypot(*(c - P[i])) for c, _ in HB]; k = int(np.argmin(d))
    if d[k] <= 5 / res:
        num = ''.join(ch for ch in str(F[i]['properties']['address_number']) if ch.isdigit()); tab[status[i]][0] += 1; tab[status[i]][1] += int(num in HB[k][1])
for k, (n, r) in tab.items(): print(f'  {k:16s}: {n:4d} scored numbers, {r:4d} right ({(r / n if n else 0):.0%})')

json.dump({k: {'scored': n, 'right': r} for k, (n, r) in tab.items()}, open(H + '/deck/street_fit_table.json', 'w'))
