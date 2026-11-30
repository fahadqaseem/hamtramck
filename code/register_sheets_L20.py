"""register_sheets_L20.py - try again to line up the sheets that failed against the soft level-18 map, this time against the SHARP level-20 pictures of windows 1-3.
Each failed sheet is shrunk to 46% (so a normal 1-inch-50-ft sheet matches level 20 at about the same scale), run through SIFT + RANSAC against every window picture, and the best window wins.
The resulting transform is composed with the window-to-mosaic transform, so it has the same meaning as before (shrunk sheet pixels -> mosaic pixels).
Accepted: >= 80 inliers, nearly rigid, scale about 0.248 (50 ft sheet) or 0.496 (100 ft sheet) mosaic px per shrunk px (+-15%).
Updates work/sheet_registration/<sheet>.json only for newly accepted sheets (old values kept under 'previous'). The hand-made buildings are not used.
"""
import os, sys, glob, json, math, time
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; REG = W + r'\sheet_registration'
SC = 0.46
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
def prep(a): return clahe.apply(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY))
sift = cv2.SIFT_create(nfeatures=12000)
fl = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=64))
def features(gray, BL=2400, OV=240):
    kp, ds = [], []
    for by in range(0, gray.shape[0], BL):
        for bx in range(0, gray.shape[1], BL):
            y0, x0 = max(0, by - OV), max(0, bx - OV); y1, x1 = min(gray.shape[0], by + BL + OV), min(gray.shape[1], bx + BL + OV)
            k, d = sift.detectAndCompute(np.ascontiguousarray(gray[y0:y1, x0:x1]), None)
            if d is None: continue
            for i, kk in enumerate(k):
                if (bx > 0 and kk.pt[0] + x0 < bx) or (by > 0 and kk.pt[1] + y0 < by): continue
                kp.append(cv2.KeyPoint(kk.pt[0] + x0, kk.pt[1] + y0, kk.size, kk.angle, kk.response, kk.octave)); ds.append(d[i])
    return kp, np.array(ds, np.float32)
t0 = time.time(); win = {}
for wi in (1, 2, 3):
    g = json.load(open(f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}\\_grid.json'))
    img = np.asarray(Image.open(W + f'\\ocr_tiles\\w{wi}_L20.jpg').convert('RGB')); kp, ds = features(prep(img))
    s = g['resolution_m_per_px'] / mres; tx = (g['tile_xmin'] - xmin) / mres; ty = (ymax - g['tile_ymax']) / mres
    win[wi] = (kp, ds, np.array([[s, 0, tx], [0, s, ty], [0, 0, 1]]))
    print(f'window {wi}: {len(kp)} features, {time.time()-t0:.0f}s', flush=True)
todo = []
for f in sorted(glob.glob(REG + r'\*.json')):
    r = json.load(open(f))
    if not r.get('accepted_final'): todo.append((f, r))
print('sheets to try:', len(todo), flush=True); newly = 0
for f, r in todo:
    name = r['sheet']; p = H + f'\\sheets_loc\\{name}.jp2'
    try:
        im = Image.open(p); fw, fh = im.size; im.reduce = 1; im.load()
    except Exception as e: print(name, 'cannot decode', e); continue
    dw, dh = int(round(fw * SC)), int(round(fh * SC)); sm = np.asarray(im.convert('RGB').resize((dw, dh), Image.LANCZOS))
    k, d = sift.detectAndCompute(prep(sm), None)
    best = None
    for wi, (kp, ds, A) in win.items():
        m = fl.knnMatch(d, ds, k=2); good = [a for a, b in (x for x in m if len(x) == 2) if a.distance < 0.75 * b.distance]
        if len(good) < 12: continue
        src = np.float32([k[a.queryIdx].pt for a in good]).reshape(-1, 1, 2); dst = np.float32([kp[a.trainIdx].pt for a in good]).reshape(-1, 1, 2)
        Hw, mask = cv2.findHomography(src, dst, cv2.RANSAC, 8.0)
        if Hw is None: continue
        inl = int(mask.sum())
        if best is None or inl > best[0]: best = (inl, wi, A @ Hw, len(good))
    if best is None: print(f'{name}: no usable match in any window'); continue
    inl, wi, Hm, ng = best; Hm = Hm / Hm[2, 2]; Aff = Hm[:2, :2]; sv = np.linalg.svd(Aff, compute_uv=False); scale = math.sqrt(sv[0] * sv[1]); aniso = sv[0] / sv[1]
    cls = '50ft' if 0.248 * 0.85 <= scale <= 0.248 * 1.15 else ('100ft' if 0.496 * 0.85 <= scale <= 0.496 * 1.15 else 'other')
    ok = bool(inl >= 80 and aniso < 1.08 and abs(Hm[2, 0]) < 1e-3 and abs(Hm[2, 1]) < 1e-3 and np.linalg.det(Aff) > 0 and cls != 'other')
    print(f'{name}: best window w{wi}: matches {ng}, inliers {inl}, scale {scale:.3f} ({cls}), anisotropy {aniso:.2f} -> {"ACCEPTED" if ok else "rejected"}', flush=True)
    if ok:
        prev = {k2: r.get(k2) for k2 in ('inliers', 'accepted', 'shrunk_size', 'shrink_x', 'shrink_y', 'H')}
        r.update({'H': Hm.tolist(), 'shrunk_size': [dw, dh], 'shrink_x': dw / fw, 'shrink_y': dh / fh, 'inliers': inl, 'accepted': True, 'accepted_final': True,
                  'scale_class': '50ft (expected scale)' if cls == '50ft' else '100ft (about double)', 'scale_mosaic_px_per_shrunk_px': scale, 'anisotropy': float(aniso),
                  'registered_via': f'sharp level-20 picture of window {wi}', 'previous': prev})
        json.dump(r, open(f, 'w'), indent=1); newly += 1
print(f'newly lined up: {newly} of {len(todo)} | total lined up now: {sum(1 for x in glob.glob(REG + chr(92) + "*.json") if json.load(open(x)).get("accepted_final"))} of 50 | {time.time()-t0:.0f}s')
