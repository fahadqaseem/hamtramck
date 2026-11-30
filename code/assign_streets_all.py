"""assign_streets_all.py - street name for every building of a whole-map draft from the OpenStreetMap street lines (raw/osm_streets_hamtramck.json).
usage: python assign_streets_all.py DRAFT_NAME MAX_DIST_PX [OUT_NAME]       DRAFT_NAME = draft_pc/draft_sam_<DRAFT_NAME>.geojson (points)
Same rule as assign_streets_osm.py (nearest named street line; confidence from the margin to the second street; modern roads left out) but for all buildings at once.
Map data (c) OpenStreetMap contributors (ODbL). Writes draft_pc/draft_streets_<OUT_NAME>.geojson (default ALL). The hand-made buildings are never used here.
"""
import sys, json, math, re
import numpy as np
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
dn, MAXD = sys.argv[1], float(sys.argv[2]); outn = sys.argv[3] if len(sys.argv) > 3 else 'ALL'
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
SUF = r'\b(AVENUE|AVE|STREET|ST|BOULEVARD|BLVD|COURT|CT|DRIVE|DR|ROAD|RD|PLACE|PL|WAY|EAST|WEST|NORTH|SOUTH|SERVICE|SVC)\b'
def norm(n): return re.sub(r'\s+', ' ', re.sub(SUF, '', re.sub(r'[^A-Za-z ]', ' ', n).upper())).strip()
KEEP = {'residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street', 'tertiary_link', 'secondary_link', 'primary_link'}
A, B, NI = [], [], []; names = []
for w in json.load(open(H + '/raw/osm_streets_hamtramck.json'))['elements']:
    t = w.get('tags', {})
    if t.get('highway') not in KEEP or not w.get('geometry') or 'name' not in t: continue
    n = norm(t['name']); pts = np.array([to_px(p['lon'], p['lat']) for p in w['geometry']])
    if n not in names: names.append(n)
    k = names.index(n)
    for i in range(len(pts) - 1): A.append(pts[i]); B.append(pts[i + 1]); NI.append(k)
A, B, NI = np.array(A), np.array(B), np.array(NI); AB = B - A; L2 = np.maximum((AB * AB).sum(1), 1e-9); print(len(A), 'street segments,', len(names), 'names')
F = json.load(open(f'{DP}/draft_sam_{dn}.geojson'))['features']; out = []; n_ass = 0
for f in F:
    c = to_px(*f['geometry']['coordinates']); t = np.clip(((c - A) * AB).sum(1) / L2, 0, 1); d = np.hypot(*(c - (A + t[:, None] * AB)).T)
    best = np.full(len(names), 1e9); np.minimum.at(best, NI, d); o = np.argsort(best); d1, d2 = best[o[0]], (best[o[1]] if len(o) > 1 else best[o[0]] + 100)
    p = dict(f['properties']); st, conf, chk = '', '', True
    if d1 <= MAXD: st = names[o[0]].title(); m = (d2 - d1) / (d2 + d1 + 1e-9); conf = round(float(m), 2); chk = bool(m < 0.25); n_ass += 1
    p.update({'street_draft': st, 'street_confidence': conf, 'street_check': chk}); out.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': p})
json.dump({'type': 'FeatureCollection', 'features': out}, open(DP + f'/draft_streets_{outn}.geojson', 'w'))
print(f'{len(out)} buildings, {n_ass} got a street (within {MAXD:.0f} px of a street line)')
