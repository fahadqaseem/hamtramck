"""build_viewer.py - make the offline map viewer: work/viewer/index.html + tiles + data.js
Tiles come from the stitched mosaic (4 zoom levels, 512 px JPEG tiles; fully empty tiles are skipped).
data.js holds the draft buildings (outlines, points, numbers, confidence, flags) and the 304 hand-made outlines (geometry and a few safe fields only,
no occupant names or notes). Open index.html by double-click; no internet and no server needed.
"""
import json, math, os, shutil
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'; V = W + r'\viewer'
os.makedirs(V + r'\tiles', exist_ok=True)
mos = Image.open(W + r'\mosaic_L18.png').convert('RGB'); mg = json.load(open(W + r'\mosaic_georef.json'))
res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; MW, MH = mos.size
TS = 512; n = 0; skipped = 0
for z in range(4):
    img = mos if z == 0 else mos.resize((math.ceil(MW / 2 ** z), math.ceil(MH / 2 ** z)), Image.LANCZOS)
    w, h = img.size; os.makedirs(V + f'\\tiles\\{z}', exist_ok=True)
    for ty in range((h + TS - 1) // TS):
        for tx in range((w + TS - 1) // TS):
            t = img.crop((tx * TS, ty * TS, min(w, (tx + 1) * TS), min(h, (ty + 1) * TS)))
            if np.asarray(t).min() >= 250: skipped += 1; continue          # blank (no map)
            t.save(V + f'\\tiles\\{z}\\{tx}_{ty}.jpg', quality=82); n += 1
print('tiles written', n, 'blank skipped', skipped)
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return [round((x - xmin) / res, 1), round((ymax - y) / res, 1)]
pts = json.load(open(DP + r'\draft_points.geojson'))['features']; pol = {f['properties']['id']: f for f in json.load(open(DP + r'\draft_polygons.geojson'))['features']}
NUMS = {f['properties']['id']: f['properties'] for f in json.load(open(DP + r'\draft_numbers_V4c_classes.geojson'))['features']}
STR = {}
for wn in (1, 2, 3):
    pth = DP + f'\\draft_streets_osm_w{wn}.geojson'
    if not os.path.exists(pth): pth = DP + f'\\draft_streets_w{wn}.geojson'
    if os.path.exists(pth): STR.update({f['properties']['id']: f['properties'] for f in json.load(open(pth))['features']})   # sheets first, else sharp-tile reading
D = []
for f in pts:
    p = f['properties']; i = p['id']; q = NUMS.get(i, {})
    ring = [to_px(*c) for c in pol[i]['geometry']['coordinates'][0]] if i in pol else []
    num = q.get('address_number', '') or ''; src = str(q.get('sheet', '') or '')
    D.append({'id': i, 'c': to_px(*f['geometry']['coordinates']), 'r': ring, 'n': num, 'nc': q.get('number_confidence', '') if num else '', 'cf': p['confidence'], 'ck': bool(q.get('check', True)), 'rp': False,
              'mt': p['material_draft'], 'mc': p['material_confidence'], 'a': p['area_m2'], 'w': p['window'], 'sh': src, 'ns': ('' if not num else ('tile' if src.startswith('L') else 'sheet')),
              'rt': q.get('read_times', ''), 'st': STR.get(i, {}).get('street_draft', ''), 'sk': bool(STR.get(i, {}).get('street_check', True)), 'sm': STR.get(i, {}).get('street_note', ''), 'cl': q.get('number_class', '') if num else '', 'vc': p['address_number_vision_candidate']})
T = json.load(open(H + r'\raw\buildings_1949_1951_20Nov2026.geojson', encoding='utf-8'))['features']; M = []
for f in T:
    g = f['geometry']; parts = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']; p = f['properties']
    nums = [str(p[k]).replace('.0', '') for k in ('house_num', 'house_num2', 'house_num3') if p.get(k) not in (None, '')]
    M.append({'rings': [[to_px(*c) for c in poly[0]] for poly in parts], 'nums': nums, 'street': p.get('st_nam') or '', 'type': p.get('bldg_type') or '', 'stories': p.get('num_stories') or '', 'mat': p.get('bldg_mat1') or ''})
wins = []
for i in (1, 2, 3):
    g = json.load(open(W + f'\\w{i}_georef.json')); wins.append({'name': f'w{i}', 'x': g['pixel_offset_in_mosaic'][0], 'y': g['pixel_offset_in_mosaic'][1], 'w': 2000, 'h': 1500})
meta = {'width': MW, 'height': MH, 'res': res, 'xmin': xmin, 'ymax': ymax, 'tile': TS, 'levels': 4}
# sharp level-20 tiles (4 times finer than the level-18 mosaic): copied as they are; each 256 px tile covers 64 mosaic pixels
L20 = {}
for wi in (1, 2, 3):
    src = f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}'
    if not os.path.exists(src + r'\_grid.json'): continue
    g = json.load(open(src + r'\_grid.json')); c0, c1 = g['cols']; r0, r1 = g['rows']; files = {}
    os.makedirs(V + f'\\tiles20\\w{wi}', exist_ok=True)
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            for ext in ('png', 'jpg'):
                if os.path.exists(f'{src}\\r{r}_c{c}.{ext}'):
                    a = np.asarray(Image.open(f'{src}\\r{r}_c{c}.{ext}').convert('RGBA'))
                    if (a[..., 3] > 0).sum() == 0: break                 # empty tile: skip
                    if a[..., 3].min() > 0 and ext == 'jpg': shutil.copy(f'{src}\\r{r}_c{c}.{ext}', V + f'\\tiles20\\w{wi}\\{r}_{c}.jpg')
                    else: Image.fromarray(np.where(a[..., 3:4] > 0, a[..., :3], 255).astype(np.uint8)).save(V + f'\\tiles20\\w{wi}\\{r}_{c}.jpg', quality=88)    # partly empty tiles: no-map part white, saved as JPEG (much smaller than PNG)
                    files[f'{r}_{c}'] = 'jpg'
                    break
    ox = (g['tile_xmin'] - xmin) / res; oy = (ymax - g['tile_ymax']) / res
    L20[f'w{wi}'] = {'c0': c0, 'r0': r0, 'cols': c1 - c0 + 1, 'rows': r1 - r0 + 1, 'ox': ox, 'oy': oy, 'span': 256 * g['resolution_m_per_px'] / res, 'files': files}
    print(f'w{wi}: level-20 tiles with map in the viewer: {len(files)}')
open(V + r'\data.js', 'w', encoding='utf-8').write('var META=' + json.dumps(meta) + ';\nvar DRAFT=' + json.dumps(D, separators=(',', ':')) + ';\nvar HAND=' + json.dumps(M, separators=(',', ':')) + ';\nvar WINS=' + json.dumps(wins) + ';\nvar L20=' + json.dumps(L20, separators=(',', ':')) + ';\n')
print('data.js', round(os.path.getsize(V + r'\data.js') / 1e6, 2), 'MB;', len(D), 'draft buildings,', len(M), 'hand-made')





