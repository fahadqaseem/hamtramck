"""osm_address_check.py - can modern OpenStreetMap address points check or supply the house numbers we read?
usage: python osm_address_check.py [RADIUS_M]
Rules written as draft files (all keep the point of every draft building; only address_number changes), to be scored with score_draft.py:
  R0 baseline (C3: sheets first, else sharp tiles)
  R1 keep the read number only if (street, number) is a modern OSM address; otherwise leave it blank
  R2 prefer the number of a modern address point within RADIUS_M of the building on its draft street, else the read number
  R3 keep the read number if it is a modern address; else use a modern point within RADIUS_M on the same street; else keep the read number
  R4 same as R3 but blank when neither works
The hand-made buildings are used only to print how often each source is right (for scoring), never to choose a number.
Map data (c) OpenStreetMap contributors (ODbL).
"""
import sys, json, math, re
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
RAD = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; gm = res * math.cos(math.radians(42.39))
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
SUF = r'\b(AVENUE|AVE|STREET|ST|BOULEVARD|BLVD|COURT|CT|DRIVE|DR|ROAD|RD|PLACE|PL|WAY|EAST|WEST|NORTH|SOUTH|SERVICE|SVC)\b'
def norm(n): return re.sub(r'\s+', ' ', re.sub(SUF, '', re.sub(r'[^A-Za-z ]', ' ', n).upper())).strip()
def dig(v):
    s = ''.join(ch for ch in str(v) if ch.isdigit()); return str(int(s)) if s else None
A = []   # modern address points: (px, street_norm, number)
for e in json.load(open(H + r'\raw\osm_addresses_hamtramck.json'))['elements']:
    t = e.get('tags', {}); c = e.get('center') or e
    if 'lat' not in c or not t.get('addr:street') or not dig(t.get('addr:housenumber')): continue
    A.append((to_px(c['lon'], c['lat']), norm(t['addr:street']), dig(t['addr:housenumber'])))
Apx = np.array([a[0] for a in A]); valid = {(a[1], a[2]) for a in A}
print(f'modern address points: {len(A)}, different (street, number) pairs: {len(valid)}')
base = json.load(open(DP + r'\draft_numbers_C3_sheets_then_tiles_all.geojson'))['features']
street = {}
for n in (1, 2, 3):
    for f in json.load(open(DP + f'\\draft_streets_osm_w{n}.geojson'))['features']: street[f['properties']['id']] = norm(f['properties'].get('street_draft') or '')
def modern_for(c, st):
    d = np.hypot(Apx[:, 0] - c[0], Apx[:, 1] - c[1]) * gm; idx = np.where(d <= RAD)[0]
    cand = [(d[i], A[i][2]) for i in idx if not st or A[i][1] == st]
    return min(cand)[1] if cand else None
rules = {k: [] for k in ('R0', 'R1', 'R2', 'R3', 'R4')}; stats = {'read': 0, 'read_valid': 0, 'modern_found': 0}
cache = {}
for f in base:
    p = f['properties']; i = p['id']; c = to_px(*f['geometry']['coordinates']); st = street.get(i, ''); num = dig(p.get('address_number'))
    ok = bool(num and (st, num) in valid); mod = modern_for(c, st); cache[i] = (num, ok, mod)
    stats['read'] += bool(num); stats['read_valid'] += ok; stats['modern_found'] += bool(mod)
    def mk(n, tag):
        q = json.loads(json.dumps(f)); q['properties']['address_number'] = n or ''; q['properties']['number_rule'] = tag; return q
    rules['R0'].append(mk(num, 'R0'))
    rules['R1'].append(mk(num if ok else '', 'R1'))
    rules['R2'].append(mk(mod or num, 'R2'))
    rules['R3'].append(mk(num if ok else (mod or num), 'R3'))
    rules['R4'].append(mk(num if ok else mod, 'R4'))
for k, v in rules.items(): json.dump({'type': 'FeatureCollection', 'features': v}, open(DP + f'\\draft_numbers_{k}_osmcheck.geojson', 'w'))
print(f"draft buildings with a read number: {stats['read']} | of those found as a modern address: {stats['read_valid']} ({stats['read_valid']/max(stats['read'],1):.2f}) | buildings with a modern point within {RAD:.0f} m on their street: {stats['modern_found']}")
# how often is each source right? (answer key used for printing only)
T = json.load(open(H + r'\raw\buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']
D = [(to_px(*f['geometry']['coordinates']), f['properties']['id']) for f in base]; Dp = np.array([d[0] for d in D])
def cen(g):
    parts = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']; p = max(parts, key=lambda q: len(q[0])); return np.array([to_px(*c) for c in p[0]]).mean(0)
rows = []
for f in T:
    c = cen(f['geometry']); d = np.hypot(Dp[:, 0] - c[0], Dp[:, 1] - c[1]) * gm; j = int(d.argmin())
    if d[j] > 5: continue
    truth = {dig(f['properties'].get(k)) for k in ('house_num', 'house_num2', 'house_num3', 'house_num4', 'house_num5', 'house_num6')} - {None}
    num, ok, mod = cache[D[j][1]]; rows.append((num, ok, mod, truth))
rd = [r for r in rows if r[0]]; right = [r for r in rd if r[0] in r[3]]; wrong = [r for r in rd if r[0] not in r[3]]
print(f'matched hand-made buildings {len(rows)} | with a read number {len(rd)}: right {len(right)}, wrong {len(wrong)}')
print(f"  a RIGHT read number is a modern address in {sum(r[1] for r in right)}/{len(right)} cases ({sum(r[1] for r in right)/max(len(right),1):.2f}); a WRONG one in {sum(r[1] for r in wrong)}/{len(wrong)} ({sum(r[1] for r in wrong)/max(len(wrong),1):.2f})")
mm = [r for r in rows if r[2]]; print(f"  modern point within {RAD:.0f} m on the building's street: {len(mm)}/{len(rows)}; its number matches the hand-made number in {sum(r[2] in r[3] for r in mm)} ({sum(r[2] in r[3] for r in mm)/max(len(mm),1):.2f})")
