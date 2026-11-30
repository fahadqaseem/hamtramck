"""fetch_tiles_windows.py - download level-N tiles of the Hamtramck_Sanborns_1949_1951 map for the three windows w1-w3 (read-only, one at a time).
usage: python fetch_tiles_windows.py LEVEL        (default 20)
Writes hamtramck/sanborn_1949_1951_L<LEVEL>_windows/w<i>/r<row>_c<col>.png|jpg and a _grid.json per window. Resumable (skips tiles already saved).
Stops at once on HTTP 401/403/498/499 (login or block) and after 8 errors in a row. Certificate checking stays on (certifi).
"""
import sys, os, json, time, ssl, urllib.request, urllib.error
import certifi
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
LEVEL = int(sys.argv[1]) if len(sys.argv) > 1 else 20
ctx = ssl.create_default_context(cafile=certifi.where())
B = 'https://portal1-geo.sabu.mtu.edu/server/rest/services/Hosted/Hamtramck_Sanborns_1949_1951/MapServer'
meta = json.load(open(H + r'\raw\map_meta.json')); org = meta['tileInfo']['origin']
res = {l['level']: l['resolution'] for l in meta['tileInfo']['lods']}[LEVEL]; span = res * 256
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']
OUT = f'{H}\\sanborn_1949_1951_L{LEVEL}_windows'; os.makedirs(OUT, exist_ok=True)
jobs = []
for wi in (1, 2, 3):
    g = json.load(open(W + f'\\w{wi}_georef.json')); x0 = g['xmin_topleft']; y1 = g['ymax_topleft']; x1 = x0 + g['size_px'][0] * mres; y0 = y1 - g['size_px'][1] * mres
    c0, c1 = int((x0 - org['x']) // span), int((x1 - org['x']) // span); r0, r1 = int((org['y'] - y1) // span), int((org['y'] - y0) // span)
    d = f'{OUT}\\w{wi}'; os.makedirs(d, exist_ok=True)
    json.dump({'window': wi, 'level': LEVEL, 'cols': [c0, c1], 'rows': [r0, r1], 'tile_size': 256, 'resolution_m_per_px': res, 'origin': org, 'wkid': 102100,
               'tile_xmin': org['x'] + c0 * span, 'tile_ymax': org['y'] - r0 * span, 'window_xmin_topleft': x0, 'window_ymax_topleft': y1, 'window_size_px_at_L18': g['size_px'],
               'note': 'x = tile_xmin + (col - col_min)*256*res ; y = tile_ymax - (row - row_min)*256*res (EPSG:3857)'}, open(d + r'\_grid.json', 'w'), indent=1)
    jobs += [(wi, r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
    print(f'w{wi}: cols {c0}-{c1}, rows {r0}-{r1} = {(c1-c0+1)*(r1-r0+1)} tiles', flush=True)
print('total', len(jobs), 'tiles at level', LEVEL, flush=True)
ok = skip = fail = errs = 0; tot = 0; t0 = time.time()
for wi, r, c in jobs:
    d = f'{OUT}\\w{wi}'
    if os.path.exists(f'{d}\\r{r}_c{c}.png') or os.path.exists(f'{d}\\r{r}_c{c}.jpg'): skip += 1; continue
    time.sleep(0.3)
    try:
        with urllib.request.urlopen(f'{B}/tile/{LEVEL}/{r}/{c}', context=ctx, timeout=60) as resp: data = resp.read()
        ext = 'png' if data[:4] == b'\x89PNG' else 'jpg'; open(f'{d}\\r{r}_c{c}.{ext}', 'wb').write(data); ok += 1; tot += len(data); errs = 0
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 498, 499): print('LOGIN/TOKEN OR BLOCK, stopping', e.code, flush=True); sys.exit(2)
        fail += 1; errs += 1; open(d + r'\_failed.txt', 'a').write(f'{r},{c},{e.code}\n')
    except Exception as e:
        fail += 1; errs += 1; open(d + r'\_failed.txt', 'a').write(f'{r},{c},{type(e).__name__}\n')
    if errs >= 8: print('8 errors in a row, stopping', flush=True); sys.exit(3)
    if (ok + fail) % 200 == 0: print(f'{ok+fail+skip}/{len(jobs)} | ok {ok} fail {fail} | {tot/1e6:.0f} MB | {time.time()-t0:.0f}s', flush=True)
print(f'FINISHED level {LEVEL}: ok {ok} fail {fail} skipped {skip} {tot/1e6:.0f} MB {time.time()-t0:.0f}s', flush=True)
