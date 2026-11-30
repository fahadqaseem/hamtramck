"""register_sheets.py - P3b: line each map sheet up with the mosaic (SIFT + RANSAC homography).
Sheet is shrunk to about 14 percent, grey + CLAHE; the mosaic is used at full size. Accept: >= 80 inliers and a nearly rigid transform.
Saves work/sheet_registration/<sheet>.json (3x3 homography from the shrunk sheet pixels to mosaic pixels, plus the shrink factors) and
work/sheet_registration/registration_summary.csv. Blend pictures for a few sheets: blend_<sheet>.jpg
"""
import os, sys, glob, json, math, csv, time
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; OUT = W + r'\sheet_registration'; os.makedirs(OUT, exist_ok=True)
SC = 0.14
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
def prep(arr):
    g = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY); return clahe.apply(g)
t0 = time.time()
mos = np.asarray(Image.open(W + r'\mosaic_L18.png').convert('RGB')); mg = prep(mos)
sift = cv2.SIFT_create(nfeatures=12000)
# the whole mosaic at once runs out of memory, so run SIFT on overlapping blocks and join the results
mk, md = [], []
BL, OV = 2400, 240
for by in range(0, mg.shape[0], BL):
    for bx in range(0, mg.shape[1], BL):
        y0, x0 = max(0, by - OV), max(0, bx - OV); y1, x1 = min(mg.shape[0], by + BL + OV), min(mg.shape[1], bx + BL + OV)
        kk, dd = sift.detectAndCompute(np.ascontiguousarray(mg[y0:y1, x0:x1]), None)
        if dd is None: continue
        for i, k in enumerate(kk):
            if (bx > 0 and k.pt[0] + x0 < bx) or (by > 0 and k.pt[1] + y0 < by): continue   # each block keeps its own area plus the overlap on its right and bottom
            mk.append(cv2.KeyPoint(k.pt[0] + x0, k.pt[1] + y0, k.size, k.angle, k.response, k.octave)); md.append(dd[i])
md = np.array(md, np.float32)
print('mosaic features', len(mk), len(md), '%.0fs' % (time.time() - t0), flush=True)
fl = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=64))
rows = []; results = {}
for p in sorted(glob.glob(H + r'\sheets_loc\*.jp2')):
    name = os.path.basename(p)[:-4]
    try:
        im = Image.open(p); fw, fh = im.size; im.reduce = 1; im.load()    # reduce=2 or more fails on some of these files in Pillow; 1 works
    except Exception as e:
        print(name, 'CANNOT DECODE:', type(e).__name__, e, '| file size %.1f MB' % (os.path.getsize(p) / 1e6), flush=True)
        json.dump({'sheet': name, 'accepted': False, 'error': 'cannot decode: ' + str(e)}, open(OUT + f'\\{name}.json', 'w'), indent=1)
        rows.append([name, 0, 0, False, 0, 0, 0]); continue
    dw, dh = int(round(fw * SC)), int(round(fh * SC))
    sm = np.asarray(im.convert('RGB').resize((dw, dh), Image.LANCZOS)); sg = prep(sm)
    k, d = SIFT = sift.detectAndCompute(sg, None)
    m = fl.knnMatch(d, md, k=2); good = [a for a, b in (x for x in m if len(x) == 2) if a.distance < 0.75 * b.distance]
    rec = {'sheet': name, 'full_size': [fw, fh], 'shrunk_size': [dw, dh], 'shrink_x': dw / fw, 'shrink_y': dh / fh, 'features': len(k), 'good_matches': len(good), 'inliers': 0, 'accepted': False}
    if len(good) >= 10:
        src = np.float32([k[a.queryIdx].pt for a in good]).reshape(-1, 1, 2); dst = np.float32([mk[a.trainIdx].pt for a in good]).reshape(-1, 1, 2)
        Hm, mask = cv2.findHomography(src, dst, cv2.RANSAC, 6.0)
        if Hm is not None:
            inl = int(mask.sum()); A = Hm[:2, :2] / Hm[2, 2]; s = np.linalg.svd(A, compute_uv=False)
            rec.update({'inliers': inl, 'scale_mosaic_px_per_shrunk_px': float(math.sqrt(s[0] * s[1])), 'anisotropy': float(s[0] / s[1]), 'rotation_deg': float(math.degrees(math.atan2(A[1, 0], A[0, 0]))),
                        'perspective': [float(Hm[2, 0] / Hm[2, 2]), float(Hm[2, 1] / Hm[2, 2])], 'H': (Hm / Hm[2, 2]).tolist()})
            rec['accepted'] = bool(inl >= 80 and s[0] / s[1] < 1.08 and abs(Hm[2, 0] / Hm[2, 2]) < 5e-4 and abs(Hm[2, 1] / Hm[2, 2]) < 5e-4 and np.linalg.det(A) > 0)
    json.dump(rec, open(OUT + f'\\{name}.json', 'w'), indent=1); results[name] = (rec, sm)
    rows.append([name, rec['good_matches'], rec['inliers'], rec['accepted'], round(rec.get('scale_mosaic_px_per_shrunk_px', 0), 3), round(rec.get('rotation_deg', 0), 1), round(rec.get('anisotropy', 0), 3)])
    print(name, 'matches', rec['good_matches'], 'inliers', rec['inliers'], 'ACCEPTED' if rec['accepted'] else 'rejected', '%.0fs' % (time.time() - t0), flush=True)
with open(OUT + r'\registration_summary.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['sheet', 'good_matches', 'inliers', 'accepted', 'scale_mosaic_px_per_shrunk_px', 'rotation_deg', 'anisotropy']); w.writerows(rows)
# blend pictures: strongest, weakest accepted, and one rejected (if any)
acc = [(r['inliers'], n) for n, (r, _) in results.items() if r['accepted']]
pick = []
if acc: acc.sort(); pick += [acc[-1][1], acc[0][1]]
rej = [n for n, (r, _) in results.items() if not r['accepted']]
if rej: pick.append(min(rej, key=lambda n: -results[n][0]['inliers']))
for n in dict.fromkeys(pick):
    r, sm = results[n]
    if 'H' not in r: continue
    Hm = np.array(r['H']); dw, dh = r['shrunk_size']
    cs = cv2.perspectiveTransform(np.float32([[0, 0], [dw, 0], [dw, dh], [0, dh]]).reshape(-1, 1, 2), Hm)[:, 0]
    x0, y0 = max(0, int(cs[:, 0].min())), max(0, int(cs[:, 1].min())); x1, y1 = min(mos.shape[1], int(cs[:, 0].max())), min(mos.shape[0], int(cs[:, 1].max()))
    if x1 - x0 < 50 or y1 - y0 < 50: continue
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float)
    wp = cv2.warpPerspective(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR), T @ Hm, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    base = cv2.cvtColor(mos[y0:y1, x0:x1], cv2.COLOR_RGB2BGR); bl = cv2.addWeighted(base, 0.5, wp, 0.5, 0)
    sc = min(1.0, 1600 / bl.shape[1]); bl = cv2.resize(bl, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    cv2.imwrite(OUT + f'\\blend_{n}_{"ok" if r["accepted"] else "REJECTED"}.jpg', bl, [cv2.IMWRITE_JPEG_QUALITY, 90])
print('accepted', sum(1 for r, _ in results.values() if r['accepted']), 'of', len(results), 'time %.0fs' % (time.time() - t0))
