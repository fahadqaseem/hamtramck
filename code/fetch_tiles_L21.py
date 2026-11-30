"""fetch_tiles_L21.py - download the sharpest real tiles (level 21, about 0.075 map units per pixel) of Hamtramck_Sanborns_1949_1951, read-only, one at a time.
Order: (1) the three windows w1-w3 (children of the level-20 tiles already saved), then (2) the rest of the map, walking the level-18 grid and skipping level-18 tiles that hold no map.
Saves hamtramck/sanborn_1949_1951_L21/r<row18>_c<col18>/r<row21>_c<col21>.png|jpg (one folder per level-18 parent). Resumable: skips tiles already saved.
Stops at once on HTTP 401/403/498/499 (login or block) and after 8 errors in a row. Certificate checking stays on (certifi). Pause 0.3 s between requests.
usage: python fetch_tiles_L21.py [MAX_TILES]      (MAX_TILES = stop after this many new tiles; default no limit)
"""
import sys, os, json, time, ssl, urllib.request, urllib.error
import numpy as np
from PIL import Image
import certifi
H = r'D:\Pycharm Projects\anthropology\hamtramck'
MAXN = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 9
ctx = ssl.create_default_context(cafile=certifi.where())
B = 'https://portal1-geo.sabu.mtu.edu/server/rest/services/Hosted/Hamtramck_Sanborns_1949_1951/MapServer'
OUT = H + r'\sanborn_1949_1951_L21'; os.makedirs(OUT, exist_ok=True)
def has_map(path):
    a = np.asarray(Image.open(path).convert('RGBA')); return bool((a[..., 3] > 0).any())
jobs = []; seen = set()
def add(r21, c21):
    if (r21, c21) in seen: return
    seen.add((r21, c21)); jobs.append((r21, c21))
# (1) windows first: children of the level-20 tiles that hold map
for wi in (1, 2, 3):
    d = f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}'; g = json.load(open(d + r'\_grid.json')); c0, c1 = g['cols']; r0, r1 = g['rows']
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            for ext in ('png', 'jpg'):
                p = f'{d}\\r{r}_c{c}.{ext}'
                if os.path.exists(p):
                    if has_map(p):
                        for dr in (0, 1):
                            for dc in (0, 1): add(2 * r + dr, 2 * c + dc)
                    break
n_win = len(jobs)
# (2) the rest of the map from the level-18 grid
L18 = H + r'\sanborn_1949_1951_L18'; g = json.load(open(L18 + r'\_grid.json')); c0, c1 = g['cols']; r0, r1 = g['rows']
for r in range(r0, r1 + 1):
    for c in range(c0, c1 + 1):
        for ext in ('png', 'jpg'):
            p = f'{L18}\\r{r}_c{c}.{ext}'
            if os.path.exists(p):
                if has_map(p):
                    for dr in range(8):
                        for dc in range(8): add(r * 8 + dr, c * 8 + dc)
                break
print(f'level-21 tiles planned: {len(jobs)} (windows first: {n_win}; rest of the map: {len(jobs) - n_win})', flush=True)
json.dump({'level': 21, 'note': 'folder r<r18>_c<c18> holds the 64 level-21 children of that level-18 tile: row21 = r18*8 + 0..7, col21 = c18*8 + 0..7; tiles 256 px, EPSG:3857 (wkid 102100), origin -20037508.342787, 20037508.342787'}, open(OUT + r'\_about.json', 'w'), indent=1)
ok = skip = fail = errs = 0; tot = 0; t0 = time.time()
for r21, c21 in jobs:
    d = f'{OUT}\\r{r21 // 8}_c{c21 // 8}'; os.makedirs(d, exist_ok=True)
    if os.path.exists(f'{d}\\r{r21}_c{c21}.png') or os.path.exists(f'{d}\\r{r21}_c{c21}.jpg'): skip += 1; continue
    if ok >= MAXN: break
    time.sleep(0.3)
    try:
        with urllib.request.urlopen(f'{B}/tile/21/{r21}/{c21}', context=ctx, timeout=60) as resp: data = resp.read()
        ext = 'png' if data[:4] == b'\x89PNG' else 'jpg'; open(f'{d}\\r{r21}_c{c21}.{ext}', 'wb').write(data); ok += 1; tot += len(data); errs = 0
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 498, 499): print('LOGIN/TOKEN OR BLOCK, stopping', e.code, flush=True); sys.exit(2)
        fail += 1; open(OUT + r'\_failed.txt', 'a').write(f'{r21},{c21},{e.code}\n')
        if e.code != 404: errs += 1          # 404 = server has no tile there (not an error condition)
    except Exception as e:
        fail += 1; errs += 1; open(OUT + r'\_failed.txt', 'a').write(f'{r21},{c21},{type(e).__name__}\n')
    if errs >= 8: print('8 errors in a row, stopping', flush=True); sys.exit(3)
    if (ok + fail) % 500 == 0: print(f'{ok+fail+skip}/{len(jobs)} | ok {ok} fail {fail} | {tot/1e6:.0f} MB | {time.time()-t0:.0f}s', flush=True)
print(f'FINISHED: ok {ok} fail {fail} skipped {skip} {tot/1e6:.0f} MB {time.time()-t0:.0f}s', flush=True)
