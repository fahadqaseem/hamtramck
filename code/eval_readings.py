"""eval_readings.py - how many readings in an OCR json match a hand-made building's number (within 9 m of its centre)? Per angle. Scoring only; nothing is changed.
usage: python eval_readings.py OCR_JSON"""
import sys, json, math, collections
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return ((x - xmin) / res, (ymax - y) / res)
T = json.load(open(H + '/raw/buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']; B = []
for f in T:
    g = f['geometry']; ring = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]; pts = [to_px(*c) for c in ring]
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts); p = f['properties']
    nums = {str(p[k]).replace('.0', '') for k in ('house_num', 'house_num2', 'house_num3', 'house_num4', 'house_num5', 'house_num6') if p.get(k) not in (None, '')}
    if nums: B.append((cx, cy, nums))
d = json.load(open(sys.argv[1])); R = d['readings']; print('readings', len(R), '| angles', d.get('angles'))
xs = [r['mx'] for r in R]; ys = [r['my'] for r in R]; X0, X1, Y0, Y1 = min(xs) - 5, max(xs) + 5, min(ys) - 5, max(ys) + 5
BB = [b for b in B if X0 <= b[0] <= X1 and Y0 <= b[1] <= Y1]; print('hand-made with numbers in the block:', len(BB))
rad = 36; per = collections.defaultdict(lambda: [0, 0, set()])
for r in R:
    a = r.get('angle', 0); per[a][0] += 1
    for k, (cx, cy, nums) in enumerate(BB):
        if math.hypot(r['mx'] - cx, r['my'] - cy) <= rad and r['main'] in nums: per[a][1] += 1; per[a][2].add(k)
allk = set()
for a, (n, h, ks) in sorted(per.items()): print(f'angle {a:>7}: readings {n:4d} | readings equal to a nearby hand-made number {h:3d} | distinct buildings {len(ks):3d}'); allk |= ks
print('all angles together: distinct hand-made buildings with a correct reading nearby:', len(allk), 'of', len(BB))
# debug: nearest reading with the same number, distance in mosaic px
for k, (cx, cy, nums) in enumerate(BB[:8]):
    c = [(math.hypot(r['mx'] - cx, r['my'] - cy), r['text'], r.get('angle')) for r in R if r['main'] in nums]
    print(sorted(nums), 'nearest same-number reading px:', min(c)[:1] if c else None, '| nearest any reading px:', round(min(math.hypot(r['mx'] - cx, r['my'] - cy) for r in R), 1))
