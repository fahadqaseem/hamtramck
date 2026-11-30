"""piecewise_rectify.py - line up the sheets that are bent/stretched (a single rigid fit fails) with a smooth local fit and straighten them into the map frame.
usage: python piecewise_rectify.py [SHEET ...]      (default: every sheet in sheet_registration with accepted_final false)
For each sheet: shrink to 46% (as register_sheets_L20.py), SIFT-match against the sharp level-20 pictures of windows 1-3, keep the window with most matches, take matches
that agree with a loose homography (30 px), fit a thin-plate-spline warp (window pixels -> sheet pixels) with smoothing, drop matches that disagree by > 8 px and refit,
check on held-out matches, and write a straightened picture of the sheet in window pixels x2 (0.075 m/px, same as level 21).
Outputs (work/rectified_sheets): <sheet>.jpg, <sheet>.json (mapping from picture pixels to mosaic pixels, match counts, held-out error in metres) and a row in summary.csv.
Accepted when: >= 60 matches kept, held-out median error <= 1.5 m.  Hand-made buildings are not used."""
import os, sys, glob, json, math, time, csv
import numpy as np, cv2
from PIL import Image
from scipy.interpolate import RBFInterpolator
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; REG = W + r'\sheet_registration'; OUT = W + r'\rectified_sheets'; os.makedirs(OUT, exist_ok=True)
SC = 0.46; F = 2
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
def prep(a): return clahe.apply(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY))
sift = cv2.SIFT_create(nfeatures=12000); fl = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=64))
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
win = {}
for wi in (1, 2, 3):
    g = json.load(open(f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}\\_grid.json'))
    img = np.asarray(Image.open(W + f'\\ocr_tiles\\w{wi}_L20.jpg').convert('RGB')); kp, ds = features(prep(img))
    s = g['resolution_m_per_px'] / mres; tx = (g['tile_xmin'] - xmin) / mres; ty = (ymax - g['tile_ymax']) / mres
    win[wi] = (kp, ds, (s, tx, ty), img.shape[:2]); print(f'window {wi}: {len(kp)} features', flush=True)
names = sys.argv[1:] or [json.load(open(f))['sheet'] for f in sorted(glob.glob(REG + r'\*.json')) if not json.load(open(f)).get('accepted_final')]
summ = []
for name in names:
    t0 = time.time(); p = H + f'\\sheets_loc\\{name}.jp2'
    try: im = Image.open(p); fw, fh = im.size; im.reduce = 1; im.load()
    except Exception as e: print(name, 'cannot decode', e); continue
    rgb_half = im.convert('RGB'); dw, dh = int(round(fw * SC)), int(round(fh * SC)); sm = np.asarray(rgb_half.resize((dw, dh), Image.LANCZOS))
    k, d = sift.detectAndCompute(prep(sm), None); best = None
    for wi, (kp, ds, A, shp) in win.items():
        m = fl.knnMatch(d, ds, k=2); good = [a for a, b in (x for x in m if len(x) == 2) if a.distance < 0.8 * b.distance]
        if len(good) < 20: continue
        src = np.float32([k[a.queryIdx].pt for a in good]); dst = np.float32([kp[a.trainIdx].pt for a in good])
        Hl, mask = cv2.findHomography(src.reshape(-1, 1, 2), dst.reshape(-1, 1, 2), cv2.RANSAC, 30.0)
        if Hl is None: continue
        inl = int(mask.sum())
        if best is None or inl > best[0]: best = (inl, wi, src[mask.ravel() > 0], dst[mask.ravel() > 0], len(good))
    if best is None or best[0] < 40: print(name, 'too few matches', None if best is None else best[0], flush=True); summ.append([name, '', 0, 0, '', 'rejected: too few matches']); continue
    inl, wi, src, dst, ng = best; kp, ds, (s, tx, ty), shp = win[wi]
    # thin-plate-spline (window px -> shrunk-sheet px), robust refit
    keep = np.ones(len(src), bool); rng = np.random.default_rng(0)
    for it in range(4):
        tps = RBFInterpolator(dst[keep], src[keep], kernel='thin_plate_spline', smoothing=40.0)
        pred = tps(dst); err = np.linalg.norm(pred - src, axis=1); thr = 8.0 if it >= 1 else 14.0
        newk = err < thr
        if newk.sum() < 25 or (newk == keep).all(): break
        keep = newk
    nk = int(keep.sum())
    # held-out check: refit on a random 80 %, error on the other 20 % of kept matches (in window px -> metres: L20 px = 0.149 m, matches are in window px)
    idx = np.where(keep)[0]; rng.shuffle(idx); cut = int(len(idx) * 0.8); tr, te = idx[:cut], idx[cut:]
    if len(te) >= 8:
        t2 = RBFInterpolator(dst[tr], src[tr], kernel='thin_plate_spline', smoothing=40.0); e_te = np.linalg.norm(t2(dst[te]) - src[te], axis=1)   # error in shrunk-sheet px
        med_m = float(np.median(e_te)) / SC * 0.05                                                                                              # shrunk px -> full px -> metres (0.05 m/px sheet)
    else: med_m = float('nan')
    ok = bool(nk >= 60 and med_m <= 1.5)
    print(f'{name}: window w{wi} matches {ng} loose-inliers {inl} kept {nk} held-out median error {med_m:.2f} m -> {"ACCEPTED" if ok else "rejected"} ({time.time()-t0:.0f}s)', flush=True)
    summ.append([name, wi, nk, inl, round(med_m, 2), 'accepted' if ok else 'rejected'])
    if not ok: continue
    # straightened picture: output pixel (u,v) <-> window px (ox + u/F, oy + v/F); sheet footprint = hull of kept matches grown by 15 %
    hx0, hy0 = dst[keep].min(0); hx1, hy1 = dst[keep].max(0); gx, gy = 0.15 * (hx1 - hx0), 0.15 * (hy1 - hy0)
    ox, oy = max(0, hx0 - gx), max(0, hy0 - gy); ex, ey = min(shp[1], hx1 + gx), min(shp[0], hy1 + gy)
    Wo, Ho = int((ex - ox) * F), int((ey - oy) * F)
    full = np.asarray(Image.open(p).convert('RGB')) if False else None
    im2 = Image.open(p); im2.reduce = 1; im2.load(); half = np.asarray(im2.convert('RGB'))           # half-resolution sheet (0.10 m/px): enough for the 0.075 m/px output
    STEP = 16                                                                  # evaluate the warp on a coarse grid (every 16 output px), then interpolate
    gu = np.arange(0, Wo + STEP, STEP, dtype=np.float32); gv = np.arange(0, Ho + STEP, STEP, dtype=np.float32); GU, GV = np.meshgrid(gu, gv)
    gp = np.stack([(ox + GU / F).ravel(), (oy + GV / F).ravel()], 1); spg = np.empty_like(gp, dtype=np.float32)
    for a0 in range(0, len(gp), 20000): spg[a0:a0 + 20000] = tps(gp[a0:a0 + 20000])
    mx_g = (spg[:, 0] / SC / 2).reshape(GU.shape).astype(np.float32); my_g = (spg[:, 1] / SC / 2).reshape(GU.shape).astype(np.float32)
    mapx = cv2.resize(mx_g, (len(gu) * STEP, len(gv) * STEP), interpolation=cv2.INTER_LINEAR)[:Ho, :Wo]; mapy = cv2.resize(my_g, (len(gu) * STEP, len(gv) * STEP), interpolation=cv2.INTER_LINEAR)[:Ho, :Wo]
    u, v = np.meshgrid(np.arange(Wo, dtype=np.float32), np.arange(Ho, dtype=np.float32)); pts = np.stack([(ox + u / F).ravel(), (oy + v / F).ravel()], 1)
    # keep the warp only near matches (extrapolation far from matches is unreliable): blank where no kept match within 400 window px (60 m)
    from scipy.spatial import cKDTree
    dg, _ = cKDTree(dst[keep]).query(gp); far = cv2.resize((dg > 400).astype(np.uint8).reshape(GU.shape), (len(gu) * STEP, len(gv) * STEP), interpolation=cv2.INTER_NEAREST)[:Ho, :Wo].astype(bool)
    rect = cv2.remap(half, mapx, mapy, cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255)); rect[far] = 255
    Image.fromarray(rect).save(OUT + f'\\{name}.jpg', quality=90)
    json.dump({'sheet': name, 'window': wi, 'size': [Wo, Ho], 'mosaic_px_from_picture_px': {'a': float(s / F), 'bx': float(tx + s * ox), 'by': float(ty + s * oy)}, 'matches_kept': int(nk), 'held_out_median_error_m': med_m,
               'note': 'mx = a*u + bx ; my = a*v + by  (u,v = pixels of the straightened picture; mx,my = mosaic level-18 pixels)'}, open(OUT + f'\\{name}.json', 'w'), indent=1)
with open(OUT + r'\summary.csv', 'a', newline='') as fh:
    w = csv.writer(fh)
    for r in summ: w.writerow(r)
