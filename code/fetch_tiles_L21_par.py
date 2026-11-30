"""fetch_tiles_L21_par.py - download the sharpest real tiles (level 21) of Hamtramck_Sanborns_1949_1951, read-only, 10 parallel downloads.
Same job list and same folders as fetch_tiles_L21.py (windows first, then the rest of the map); resumable: skips tiles already saved.
Each tile is retried 3 times (a 404 'no tile here' is not retried). Stops at once on HTTP 401/403/498/499 (login or block) and after 30 non-404 failures in a row.
Certificate checking stays on (certifi).  usage: python fetch_tiles_L21_par.py [MAX_TILES] [WORKERS]
"""
import sys, os, json, time, ssl, threading, urllib.request, urllib.error
import numpy as np
from PIL import Image
import certifi
from concurrent.futures import ThreadPoolExecutor
H = r'D:\Pycharm Projects\anthropology\hamtramck'
MAXN = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 9; NW = int(sys.argv[2]) if len(sys.argv) > 2 else 10
ctx = ssl.create_default_context(cafile=certifi.where())
B = 'https://portal1-geo.sabu.mtu.edu/server/rest/services/Hosted/Hamtramck_Sanborns_1949_1951/MapServer'
OUT = H + r'\sanborn_1949_1951_L21'; os.makedirs(OUT, exist_ok=True)
def has_map(path):
    a = np.asarray(Image.open(path).convert('RGBA')); return bool((a[..., 3] > 0).any())
jobs = []; seen = set()
def add(r21, c21):
    if (r21, c21) in seen: return
    seen.add((r21, c21)); jobs.append((r21, c21))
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
print(f'level-21 tiles planned: {len(jobs)} (windows: {n_win}), workers {NW}', flush=True)
lock = threading.Lock(); stat = {'ok': 0, 'skip': 0, 'fail': 0, 'bytes': 0, 'bad_run': 0}; t0 = time.time()
def one(job):
    r21, c21 = job
    d = f'{OUT}\\r{r21 // 8}_c{c21 // 8}'; os.makedirs(d, exist_ok=True)
    if os.path.exists(f'{d}\\r{r21}_c{c21}.png') or os.path.exists(f'{d}\\r{r21}_c{c21}.jpg'):
        with lock: stat['skip'] += 1
        return
    err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(f'{B}/tile/21/{r21}/{c21}', context=ctx, timeout=60) as resp: data = resp.read()
            ext = 'png' if data[:4] == bytes([0x89, 0x50, 0x4E, 0x47]) else 'jpg'
            with open(f'{d}\\r{r21}_c{c21}.{ext}', 'wb') as fh: fh.write(data)
            with lock: stat['ok'] += 1; stat['bytes'] += len(data); stat['bad_run'] = 0
            return
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 498, 499): print('LOGIN/TOKEN OR BLOCK, stopping', e.code, flush=True); os._exit(2)
            err = str(e.code)
            if e.code == 404: break
            time.sleep(1 + attempt)
        except Exception as e: err = type(e).__name__; time.sleep(1 + attempt)
    with lock:
        stat['fail'] += 1; open(OUT + r'\_failed.txt', 'a').write(f'{r21},{c21},{err}\n')
        if err != '404': stat['bad_run'] += 1
        if stat['bad_run'] >= 30: print('30 failures in a row, stopping', flush=True); os._exit(3)
done = threading.Event()
def report():
    while not done.wait(60): print(f"ok {stat['ok']} fail {stat['fail']} skipped {stat['skip']} | {stat['bytes']/1e6:.0f} MB | {time.time()-t0:.0f}s | {stat['ok']/max(time.time()-t0,1):.1f} tiles/s", flush=True)
threading.Thread(target=report, daemon=True).start()
with ThreadPoolExecutor(NW) as ex: list(ex.map(one, jobs[:MAXN]))
done.set(); print(f"FINISHED: ok {stat['ok']} fail {stat['fail']} skipped {stat['skip']} {stat['bytes']/1e6:.0f} MB {time.time()-t0:.0f}s", flush=True)
