"""confidence_class.py - put every draft number into a trust class and measure how often each class is right.
usage: python confidence_class.py STREETFIT_NAME OUT_NAME      (STREETFIT_NAME = draft_numbers_<X>.geojson from street_check.py)
Classes: 'confident' = the sharp-tile reading and the map sheet reading give the same number AND it fits its street;
         'likely' = it fits its street (one source, or the sources differ but this one fits);
         'check' = everything else.  Sources: draft_numbers_T9_L21_plus_hi (tiles) and draft_numbers_N8 (sheets). Hand-made buildings only used to print the table (scoring)."""
import sys, json, math, collections
import numpy as np
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
name, outn = sys.argv[1], sys.argv[2]
F = json.load(open(DP + f'/draft_numbers_{name}.geojson'))['features']
tile = {f['properties']['id']: f['properties'].get('address_number') for f in json.load(open(DP + '/draft_numbers_T9_L21_plus_hi.geojson'))['features']}
sheet = {f['properties']['id']: f['properties'].get('address_number') for f in json.load(open(DP + '/draft_numbers_N8_d20_c80_r0.geojson'))['features']}
for f in F:
    p = f['properties']; i = p['id']
    if not p.get('address_number'): continue
    agree = bool(tile.get(i) and sheet.get(i) and str(tile[i]) == str(sheet[i])); fits = p.get('street_fit') == 'fits its street'
    p['sources_agree'] = agree; p['number_class'] = 'confident' if (agree and fits) else ('likely' if fits else 'check')
json.dump({'type': 'FeatureCollection', 'features': F}, open(DP + f'/draft_numbers_{outn}.geojson', 'w'))
cnt = collections.Counter(f['properties'].get('number_class') for f in F if f['properties'].get('address_number')); print('classes', dict(cnt))
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
HB = []
for g in json.load(open(H + '/raw/buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']:
    gg = g['geometry']; ring = gg['coordinates'][0] if gg['type'] == 'Polygon' else gg['coordinates'][0][0]; p = g['properties']
    nums = {str(p[k]).replace('.0', '') for k in ('house_num', 'house_num2', 'house_num3', 'house_num4', 'house_num5', 'house_num6') if p.get(k) not in (None, '')}
    if nums: HB.append((np.array([to_px(*c) for c in ring]).mean(0), nums))
tab = collections.defaultdict(lambda: [0, 0])
for f in F:
    p = f['properties']
    if not p.get('address_number'): continue
    c = to_px(*f['geometry']['coordinates']); d = [np.hypot(*(h - c)) for h, _ in HB]; k = int(np.argmin(d))
    if d[k] <= 5 / res:
        num = ''.join(ch for ch in str(p['address_number']) if ch.isdigit()); tab[p['number_class']][0] += 1; tab[p['number_class']][1] += int(num in HB[k][1])
for k, (n, r) in sorted(tab.items()): print(f'  {k:10s}: {n:4d} scored numbers, {r:4d} right ({(r / n if n else 0):.0%})')
json.dump({k: {'scored': n, 'right': r} for k, (n, r) in tab.items()}, open(H + '/deck/number_class_table.json', 'w'))
