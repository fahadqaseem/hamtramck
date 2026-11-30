"""recall_diagnose.py - why does the draft miss some hand-made buildings? (window 1, scoring/diagnosis only; the hand-made buildings are never used to make the draft)
usage: python recall_diagnose.py [WINDOW=1] [SAM_NAME=S2_15_3000_k2]
For every hand-made building in the window: found (a draft centre within 5 m) or missed. A missed one is put in the first matching group:
  A  a draft centre lies 5-12 m away                       -> centre pulled off by a joined blob / odd shape
  B  a colour-rule point lies within 5 m but no final one   -> lost at the outline stage (size, overlap or duplicate rule)
  C  no rule point within 12 m, little fill colour inside   -> no colour fill (outlined only, white, or unusual colour)
  D  no rule point within 12 m, colour present              -> colour blob not accepted (too small, too large, or split by dark lines)
Also prints the size of found vs missed buildings and writes draft_pc/recall_misses_w<N>.csv (one row per missed building with its group, size and fill share).
"""
import sys, json, math, csv, pickle, collections
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
wi = int(sys.argv[1]) if len(sys.argv) > 1 else 1; SAM = sys.argv[2] if len(sys.argv) > 2 else 'S2_15_3000_k2'
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
ground = res * math.cos(math.radians(42.39)); px_m2 = ground * ground; R5, R12 = 5 / ground, 12 / ground
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return ((x - xmin) / res, (ymax - y) / res)
g = json.load(open(W + f'/w{wi}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']; sw, sh = g['size_px']
mos = np.asarray(Image.open(W + '/mosaic_L18.png').convert('RGB'))[oy:oy + sh, ox:ox + sw]; hsv = cv2.cvtColor(np.ascontiguousarray(mos), cv2.COLOR_RGB2HSV)
col = (hsv[..., 1] >= 0.30 * 255) & (hsv[..., 2] >= 0.45 * 255); dark = hsv[..., 2] < 0.35 * 255
T = json.load(open(H + '/raw/buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']; HB = []
for f in T:
    gm = f['geometry']; ring = gm['coordinates'][0] if gm['type'] == 'Polygon' else gm['coordinates'][0][0]; pts = np.array([to_px(*c) for c in ring]) - [ox, oy]
    c = pts.mean(0)
    if 5 <= c[0] < sw - 5 and 5 <= c[1] < sh - 5: HB.append((pts, c, f['properties']))
fin = np.array([to_px(*f['geometry']['coordinates']) for f in json.load(open(f'{DP}/draft_sam_{SAM}.geojson'))['features'] if f['properties']['window'] == f'w{wi}']) - [ox, oy]
rules = [f for f in json.load(open(f'{DP}/draft_rules_B_k5_d1.geojson'))['features'] if f['properties']['window'] == f'w{wi}']
rp = np.array([to_px(*f['geometry']['coordinates']) for f in rules]) - [ox, oy]; ra = np.array([f['properties']['area_m2'] for f in rules])
rows = []; cnt = collections.Counter(); areas = {'found': [], 'missed': []}
for pts, c, p in HB:
    area = cv2.contourArea(pts.astype(np.float32)) * px_m2; m = np.zeros((sh, sw), np.uint8); cv2.fillPoly(m, [np.round(pts).astype(np.int32)], 1); n = max(int(m.sum()), 1)
    fc = float((col & (m > 0)).sum()) / n; dk = float((dark & (m > 0)).sum()) / n
    d_fin = np.hypot(*(fin - c).T).min(); d_rule = np.hypot(*(rp - c).T); k = int(d_rule.argmin())
    if d_fin <= R5: cnt['found'] += 1; areas['found'].append(area); continue
    if d_fin <= R12: grp = 'A  draft centre 5-12 m away'
    elif d_rule[k] <= R5: grp = 'B  rule point found, lost at outline stage'
    elif d_rule[k] <= R12: grp = 'A  draft centre 5-12 m away'      # rule point near but off-centre and not kept
    elif fc < 0.30: grp = 'C  little fill colour'
    else: grp = 'D  colour present, blob not accepted'
    cnt[grp] += 1; areas['missed'].append(area)
    rows.append({'group': grp, 'area_m2': round(area, 1), 'colour_share': round(fc, 2), 'dark_share': round(dk, 2), 'nearest_draft_m': round(d_fin * ground, 1), 'nearest_rule_m': round(d_rule[k] * ground, 1), 'nearest_rule_area_m2': round(float(ra[k]), 1), 'x': round(float(c[0] + ox), 1), 'y': round(float(c[1] + oy), 1), 'material': p.get('material', ''), 'house_num': p.get('house_num', '')})
tot = len(HB); print(f'window {wi}: hand-made {tot} | found {cnt["found"]} ({100 * cnt["found"] / tot:.0f}%) | missed {tot - cnt["found"]}')
for k, v in sorted(cnt.items()):
    if k != 'found': print(f'  {k:46s} {v:3d}  ({100 * v / tot:.0f}% of all hand-made)')
for k in ('found', 'missed'):
    a = np.array(areas[k]); print(f'  {k:7s} median size {np.median(a):.0f} m2 (25-75%: {np.percentile(a, 25):.0f}-{np.percentile(a, 75):.0f}); under 40 m2: {(a < 40).sum()} of {len(a)}')
for grp in sorted({r['group'] for r in rows}):
    s = [r for r in rows if r['group'] == grp]; print(f'  {grp[:1]}: median size {np.median([r["area_m2"] for r in s]):.0f} m2, colour share {np.median([r["colour_share"] for r in s]):.2f}, dark share {np.median([r["dark_share"] for r in s]):.2f}, nearest rule area {np.median([r["nearest_rule_area_m2"] for r in s]):.0f} m2')
if rows:
    with open(f'{DP}/recall_misses_w{wi}.csv', 'w', newline='', encoding='utf-8') as fh: wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
print('table written: draft_pc/recall_misses_w%d.csv' % wi)
