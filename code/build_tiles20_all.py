"""build_tiles20_all.py - add whole-map level-20-sized tiles (0.15 m per pixel) to the viewer, made from the level-21 tiles (two-by-two merged and shrunk).
Copies work/viewer_whole_v1 to work/viewer_whole_v2 (v1 is not touched), adds tiles20/all/<row>_<col>.jpg for every level-20 grid cell that has map and is not already a real level-20 window tile,
and adds the key 'all' to L20 in data.js (the page already draws every key of L20 once zoomed in). usage: python build_tiles20_all.py
"""
import os, json, shutil, time
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; SRC = W + '/viewer_whole_v1'; DST = W + '/viewer_whole_v2'; R21 = H + '/sanborn_1949_1951_L21'
if os.path.exists(DST): raise SystemExit('EXISTS ' + DST + ' - not overwriting')
t0 = time.time(); shutil.copytree(SRC, DST); print('copied v1 -> v2 %.0fs' % (time.time() - t0), flush=True)
txt = open(DST + '/data.js', encoding='utf-8').read().split('\n')
idx = next(i for i, l in enumerate(txt) if l.startswith('var L20=')); L20 = json.loads(txt[idx][len('var L20='):].rstrip(';'))
meta = json.load(open(H + '/raw/map_meta.json')); org = meta['tileInfo']['origin']; res20 = {l['level']: l['resolution'] for l in meta['tileInfo']['lods']}[20]; span20 = 256 * res20
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
have = set(); [have.update(v['files'].keys()) for v in L20.values()]
r0, r1 = 96906 * 4, 96941 * 4 + 3; c0, c1 = 70577 * 4, 70606 * 4 + 3
os.makedirs(DST + '/tiles20/all', exist_ok=True); files = {}; skipped_win = 0; empty = 0
def l21(r, c):
    for ext in ('png', 'jpg'):
        p = f'{R21}/r{r // 8}_c{c // 8}/r{r}_c{c}.{ext}'
        if os.path.exists(p):
            try: return np.asarray(Image.open(p).convert('RGBA'))
            except Exception: return None
    return None
for r in range(r0, r1 + 1):
    for c in range(c0, c1 + 1):
        key = f'{r}_{c}'
        if key in have: skipped_win += 1; continue
        big = np.full((512, 512, 3), 255, np.uint8); any_ = False
        for dr in (0, 1):
            for dc in (0, 1):
                a = l21(2 * r + dr, 2 * c + dc)
                if a is None: continue
                big[dr * 256:(dr + 1) * 256, dc * 256:(dc + 1) * 256] = np.where(a[..., 3:4] > 0, a[..., :3], 255); any_ = any_ or bool((a[..., 3] > 0).any())
        if not any_ or big.min() > 250: empty += 1; continue
        Image.fromarray(big).resize((256, 256), Image.LANCZOS).save(f'{DST}/tiles20/all/{key}.jpg', quality=85); files[key] = 'jpg'
    if (r - r0) % 12 == 0: print(f'row {r - r0} of {r1 - r0}: {len(files)} tiles | {time.time() - t0:.0f}s', flush=True)
L20['all'] = {'c0': c0, 'r0': r0, 'cols': c1 - c0 + 1, 'rows': r1 - r0 + 1, 'ox': (org['x'] + c0 * span20 - xmin) / res, 'oy': (ymax - (org['y'] - r0 * span20)) / res, 'span': span20 / res, 'files': files}
txt[idx] = 'var L20=' + json.dumps(L20, separators=(',', ':')) + ';'; open(DST + '/data.js', 'w', encoding='utf-8').write('\n'.join(txt))
html = open(DST + '/index.html', encoding='utf-8').read().replace('Zoom in to the three dashed windows', 'Zoom in').replace("Work in progress - whole map.", "Work in progress - whole map.")
open(DST + '/index.html', 'w', encoding='utf-8').write(html)
rd = open(DST + '/README.txt', encoding='utf-8').read().replace('Zoom in to the three dashed windows to see the sharper level-20 map tiles.', 'Zoom in to see the sharper map tiles (0.15 m per pixel, whole map).').replace('The sharper level-20 tiles exist for the three windows only.', 'Whole-map sharp tiles are made from the sharpest map tiles (level 21).')
open(DST + '/README.txt', 'w', encoding='utf-8').write(rd)
print('done: new whole-map tiles', len(files), '| window tiles skipped', skipped_win, '| empty', empty, '| %.0fs' % (time.time() - t0))
