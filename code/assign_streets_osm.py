"""assign_streets_osm.py - street name for each draft building from the free OpenStreetMap street lines (raw/osm_streets_hamtramck.json), for one window.
usage: python assign_streets_osm.py WINDOW(1-3) MAX_DIST_PX
Map data (c) OpenStreetMap contributors (ODbL). The streets lay on our map within a few metres (checked against the printed labels).
Each building gets the nearest named street line (modern roads such as freeways and service roads are left out); the margin to the second street gives the confidence.
Writes work/draft_pc/draft_streets_osm_w<N>.geojson in the same layout as draft_streets_w<N>.geojson. The hand-made buildings are never used here.
"""
import sys, json, math, re
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
wi, MAXD = int(sys.argv[1]), float(sys.argv[2])
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
SUF = r'\b(AVENUE|AVE|STREET|ST|BOULEVARD|BLVD|COURT|CT|DRIVE|DR|ROAD|RD|PLACE|PL|WAY|EAST|WEST|NORTH|SOUTH|SERVICE|SVC)\b'
def norm(n): return re.sub(r'\s+', ' ', re.sub(SUF, '', re.sub(r'[^A-Za-z ]', ' ', n).upper())).strip()
KEEP = {'residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street', 'tertiary_link', 'secondary_link', 'primary_link'}
g = json.load(open(W + f'\\w{wi}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']; box = (ox - 300, oy - 300, ox + 2300, oy + 1800)
ways = []
for w in json.load(open(H + r'\raw\osm_streets_hamtramck.json'))['elements']:
    t = w.get('tags', {})
    if t.get('highway') not in KEEP or not w.get('geometry'): continue
    pts = np.array([to_px(p['lon'], p['lat']) for p in w['geometry']])
    if ((pts[:, 0] >= box[0]) & (pts[:, 0] <= box[2]) & (pts[:, 1] >= box[1]) & (pts[:, 1] <= box[3])).any(): ways.append((norm(t['name']), pts))
names = sorted({n for n, _ in ways}); print(f'window {wi}: {len(ways)} OSM road pieces, {len(names)} street names near it'); print('  ', ', '.join(n.title() for n in names))
def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, float((p - a) @ ab) / max(float(ab @ ab), 1e-9))); return float(np.linalg.norm(p - (a + t * ab)))
def dist_to(p, pts): return min(seg_dist(p, pts[i], pts[i + 1]) for i in range(len(pts) - 1))
pts_feats = json.load(open(DP + r'\draft_numbers_C1_sheets_then_tiles_any.geojson'))['features']; out = []; n_ass = 0
for f in pts_feats:
    p = f['properties']
    if p['window'] != f'w{wi}': continue
    c = to_px(*f['geometry']['coordinates']); best = {}
    for n, pts in ways:
        d = dist_to(c, pts)
        if n not in best or d < best[n]: best[n] = d
    ds = sorted((d, n) for n, d in best.items()); st, conf, chk = '', '', True
    if ds and ds[0][0] <= MAXD:
        st = ds[0][1].title(); d1 = ds[0][0]; d2 = ds[1][0] if len(ds) > 1 else d1 + 100; m = (d2 - d1) / (d2 + d1 + 1e-9); conf = round(m, 2); chk = bool(m < 0.25); n_ass += 1
    q = dict(p); q.update({'street_draft': st, 'street_confidence': conf, 'street_check': chk}); out.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': q})
json.dump({'type': 'FeatureCollection', 'features': out}, open(DP + f'\\draft_streets_osm_w{wi}.geojson', 'w'))
print(f'{len(out)} buildings, {n_ass} got a street (within {MAXD:.0f} px of a street line)')
