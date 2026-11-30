"""select_sam.py - step 2 of 2 for P2: pick one SAM mask per rule point, drop bad ones, merge duplicates, write the draft layer.
usage: python select_sam.py NAME MIN_M2 MAX_M2 MAX_SWALLOWED MIN_IOU DEDUPE_M
Writes work/draft_pc/draft_sam_NAME.geojson (points, lon/lat), draft_sam_NAME_polygons.geojson. Score with score_draft.py.
"""
import sys, json, math, pickle
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
name = sys.argv[1]; min_m2, max_m2 = float(sys.argv[2]), float(sys.argv[3]); maxsw = int(sys.argv[4]); min_iou = float(sys.argv[5]); dd = float(sys.argv[6])
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
ground = res * math.cos(math.radians(42.39)); px_m2 = ground * ground
def lonlat(px, py):
    x = xmin + px * res; y = ymax - py * res
    return x / 20037508.342789 * 180, math.degrees(2 * math.atan(math.exp(y / 6378137)) - math.pi / 2)
cache = pickle.load(open(W + '\\draft_pc\\' + (sys.argv[7] if len(sys.argv) > 7 else 'sam_cache') + '.pkl', 'rb'))
picked = []
for c in cache:
    best = None
    for m in c['cands']:
        if m is None: continue
        a = m['area_px'] * px_m2
        if a < min_m2 or a > max_m2 or m['contains'] > maxsw or m['iou'] < min_iou: continue
        if best is None or m['iou'] > best['iou']: best = m
    if best: picked.append((best['iou'], c['window'], best))
picked.sort(key=lambda t: -t[0])
kept = []; grid = {}
r = dd / ground   # duplicate distance in px
for iou, w, m in picked:
    gx, gy = int(m['cx'] // max(r, 1)), int(m['cy'] // max(r, 1)); dup = False
    for ax in (gx - 1, gx, gx + 1):
        for ay in (gy - 1, gy, gy + 1):
            for k in grid.get((ax, ay), []):
                if math.hypot(kept[k][2]['cx'] - m['cx'], kept[k][2]['cy'] - m['cy']) < r: dup = True
    if dup: continue
    grid.setdefault((gx, gy), []).append(len(kept)); kept.append((iou, w, m))
pts, pol = [], []
for n, (iou, w, m) in enumerate(kept):
    lo, la = lonlat(m['cx'], m['cy']); area = round(m['area_px'] * px_m2, 1)
    props = {'id': n, 'confidence': round(iou, 3), 'area_m2': area, 'source': "draft", 'window': w, 'method': 'sam:' + name}
    pts.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lo, la]}, 'properties': props})
    ring = [list(lonlat(x, y)) for x, y in m['poly']]
    if len(ring) >= 3: pol.append({'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [ring + [ring[0]]]}, 'properties': props})
json.dump({'type': 'FeatureCollection', 'features': pts}, open(W + f'\\draft_pc\\draft_sam_{name}.geojson', 'w'))
json.dump({'type': 'FeatureCollection', 'features': pol}, open(W + f'\\draft_pc\\draft_sam_{name}_polygons.geojson', 'w'))
a = np.array([p['properties']['area_m2'] for p in pts])
print(name, 'prompts', len(cache), '-> kept', len(pts), 'after duplicates | median area %.0f m2 (25-75%%: %.0f-%.0f)' % (np.median(a), np.percentile(a, 25), np.percentile(a, 75)))
