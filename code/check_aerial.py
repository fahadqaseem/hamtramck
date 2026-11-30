"""check_aerial.py - does the 1951 aerial photo (level 19, 0.30 m/px) support the draft outlines?
For every draft outline in windows 1-3: mean brightness inside vs a 3 m ring around it ("inside minus ring").  Control: the same outline moved 12-25 m in a random direction.
Reports how well real outlines separate from moved ones (AUC; 0.5 = no information), the best sideways shift between photo and map, and writes draft_pc/draft_aerial_support.csv (id, contrast, percentile vs controls).
Hand-made buildings are only used to name 'known good' outlines for the AUC, never to change a draft."""
import json, math, numpy as np, csv
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import shape, Polygon
from shapely import affinity
import cv2
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
res19 = 156543.03392800014 / 2 ** 19; span = 256 * res19; org = -20037508.342787
mg = json.load(open(W + '/mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
grids = {}
for ln in open(H + '/raw/aerial_1951_L19/_grids.txt'): k, c0, c1, r0, r1 = map(int, ln.strip().split(',')); grids[k] = (c0, c1, r0, r1)
IM = {k: np.asarray(Image.open(f'{W}/ocr_tiles/aerial_w{k}.png')).astype(np.float32) for k in grids}
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return ((x - xmin) / mres, (ymax - y) / mres)
pol = json.load(open(DP + '/draft_polygons.geojson'))['features']
DX = DY = 0.0
def contrast(poly_mosaic, k, shift=(0, 0), dx=None, dy=None):
    dx = DX if dx is None else dx; dy = DY if dy is None else dy
    c0, c1, r0, r1 = grids[k]; a = IM[k]
    ox = (xmin - (org + c0 * span)) / res19; oy = ((org * -1 - ymax) - r0 * span) / res19   # mosaic px -> aerial px: u = mx*2 + ox ; v = my*2 + oy
    g = affinity.translate(poly_mosaic, shift[0], shift[1]); g = affinity.affine_transform(g, [mres / res19, 0, 0, mres / res19, ox + dx, oy + dy])
    x0, y0, x1, y1 = [int(v) for v in g.bounds]; x0 -= 10; y0 -= 10; x1 += 10; y1 += 10
    if x0 < 0 or y0 < 0 or x1 > a.shape[1] or y1 > a.shape[0] or g.area < 6: return None
    sub = a[y0:y1, x0:x1]; gg = affinity.translate(g, -x0, -y0)
    mm = np.zeros(sub.shape, np.uint8); cv2.fillPoly(mm, [np.round(np.array(gg.exterior.coords)).astype(np.int32)], 1); m = mm.astype(bool)
    ring = ndi.binary_dilation(m, iterations=10) & ~ndi.binary_dilation(m, iterations=2)       # 0.6 .. 3 m
    if m.sum() < 4 or ring.sum() < 8: return None
    return float(sub[m].mean() - sub[ring].mean())
win_of = {}
pts = json.load(open(DP + '/draft_points.geojson'))['features']
for f in pts: win_of[f['properties']['id']] = int(str(f['properties']['window']).replace('w', ''))
rng = np.random.default_rng(1)
# best shift between photo and map (mean |contrast| over a grid of aerial pixel shifts, all windows, sample of 600 outlines)
samp = [f for f in pol if win_of.get(f['properties']['id']) in grids]; rng.shuffle(samp); samp = samp[:600]; best = None; tab = {}
polys = [(win_of[f['properties']['id']], Polygon([to_px(*c) for c in f['geometry']['coordinates'][0]])) for f in samp]
for dx in list(range(-12, 7, 3)) + [0]:
    for dy in range(-28, -3, 3):
        v = [contrast(p, k, dx=dx, dy=dy) for k, p in polys]; v = [x for x in v if x is not None]; s = -float(np.mean(v)); tab[(dx, dy)] = s
        if best is None or s > best[0]: best = (s, dx, dy)
print('coarse best shift dx', best[1], 'dy', best[2], 'no-shift darkness', round(tab.get((0, 0), float('nan')), 2))
b0 = best
for dx in range(b0[1] - 3, b0[1] + 4):
    for dy in range(b0[2] - 3, b0[2] + 4):
        v = [contrast(p, k, dx=dx, dy=dy) for k, p in polys]; v = [x for x in v if x is not None]; sc = -float(np.mean(v))
        if sc > best[0]: best = (sc, dx, dy)
DX, DY = best[1], best[2]; print('refined shift dx', DX, 'dy', DY, '(', round(DX * res19, 1), 'm,', round(DY * res19, 1), 'm ) darkness', round(best[0], 2))
rows = []; real = []; ctrl = []
for f in pol:
    i = f['properties']['id']; k = win_of.get(i)
    if k not in grids: continue
    poly = Polygon([to_px(*c) for c in f['geometry']['coordinates'][0]])
    c = contrast(poly, k)
    if c is None: continue
    cs = []
    for _ in range(4):
        ang = rng.uniform(0, 2 * math.pi); d = rng.uniform(12, 25) / mres; v = contrast(poly, k, (d * math.cos(ang), d * math.sin(ang)))
        if v is not None: cs.append(v)
    real.append(c); ctrl += cs; rows.append((i, c, cs))
real = np.array(real); ctrl = np.array(ctrl)
def auc(a, b): return float((a[:, None] > b[None, :]).mean() + 0.5 * (a[:, None] == b[None, :]).mean()) if len(a) * len(b) < 4e7 else float(np.mean([(x > b).mean() for x in a]))
print('AUC darker-inside, real vs moved:', round(auc(-real, -ctrl), 3)); print('outlines tested', len(real), '| controls', len(ctrl), '| median contrast real', round(float(np.median(real)), 1), 'controls', round(float(np.median(ctrl)), 1), '| AUC real vs moved', round(auc(real, ctrl), 3))
print('(signed) contrast: real mean', round(float(real.mean()),1), 'moved mean', round(float(ctrl.mean()),1))
print('abs contrast: real', round(float(np.mean(np.abs(real))), 1), 'moved', round(float(np.mean(np.abs(ctrl))), 1))
allc = np.concatenate([real, ctrl])
with open(DP + '/draft_aerial_support.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['id', 'aerial_contrast', 'aerial_support_0to1'])
    for i, c, cs in rows: w.writerow([i, round(c, 2), round(float((ctrl > c).mean()), 3)])
