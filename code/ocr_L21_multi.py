"""ocr_L21_multi.py - read house numbers on a block of level-21 tiles at several angles, and split run-together strings.
usage: python ocr_L21_multi.py ROW0 ROW1 COL0 COL1 OUT_JSON ANGLES [SCALE]       ANGLES e.g. 0,-28,242 (degrees; each crop is rotated by that angle before reading)
Like ocr_tiles_L21_strip.py (PaddleOCR on the graphics card, no PyTorch, 1300 x 900 crops with 150 px overlap) with two changes:
 1. every crop is also read after rotating it by each angle in ANGLES, so text lines that run at an angle are read upright; positions are turned back into mosaic pixels;
 2. a string such as 24002406-082412-142416-182424 is scanned left to right with (\\d{4})(?:[-\\u2013](\\d{1,2}))? and each piece is placed along the text line
    (character position over string length). Pieces that stand alone as 3-5 digits keep the old rule.
Output layout as before (+ 'angle'), usable by attach_numbers_tiles.py. Hand-made buildings are not used here.
"""
import sys, os, re, json, time, math, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore'); os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
from paddleocr import PaddleOCR
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
r0, r1, c0, c1 = map(int, sys.argv[1:5]); outp = sys.argv[5]; ANG = [float(a) for a in sys.argv[6].split(',')]; SC = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
meta = json.load(open(H + r'\raw\map_meta.json')); org = meta['tileInfo']['origin']; res21 = {l['level']: l['resolution'] for l in meta['tileInfo']['lods']}[21]; span = res21 * 256
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
R = H + r'\sanborn_1949_1951_L21'
Wd, Ht = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
arr = np.full((Ht, Wd, 3), 255, np.uint8); n = 0
for r in range(r0, r1 + 1):
    for c in range(c0, c1 + 1):
        for ext in ('png', 'jpg'):
            p = f'{R}\\r{r // 8}_c{c // 8}\\r{r}_c{c}.{ext}'
            if os.path.exists(p):
                a = np.asarray(Image.open(p).convert('RGBA')); arr[(r - r0) * 256:(r - r0 + 1) * 256, (c - c0) * 256:(c - c0 + 1) * 256] = np.where(a[..., 3:4] > 0, a[..., :3], 255); n += 1; break
print('tiles stitched', n, 'of', (r1 - r0 + 1) * (c1 - c0 + 1), '| picture', Wd, 'x', Ht, '| angles', ANG, flush=True)
def to_mosaic(u, v):
    x = org['x'] + c0 * span + u * res21; y = org['y'] - r0 * span - v * res21; return (x - xmin) / mres, (ymax - y) / mres
bgr = arr[:, :, ::-1].copy()
ocr = PaddleOCR(text_detection_model_name='PP-OCRv5_server_det', text_recognition_model_name='PP-OCRv5_mobile_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='gpu')
TOK = re.compile(r'^(\d{3,5})([A-Za-z]?)(?:[-\u2013](\d{1,5}))?$')
PIECE = re.compile(r'(\d{4})(?:[-\u2013](\d{1,2}))?')
def line_ends(box):
    box = np.array(box, float); e = [np.linalg.norm(box[(i + 1) % 4] - box[i]) for i in range(4)]
    if e[0] + e[2] >= e[1] + e[3]: return (box[0] + box[3]) / 2, (box[1] + box[2]) / 2
    return (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
def pieces(text, box):
    """-> list of (token_text, main, suffix, range_end, (x, y) position in the picture the box belongs to)"""
    a0, a1 = line_ends(box); nn = max(len(text), 1); out = []; pos = 0
    for part in text.split():
        i = text.index(part, pos); pos = i + len(part); t = re.sub(r'^[^\dA-Za-z]+|[^\dA-Za-z]+$', '', part); m = TOK.match(t)
        if m and not (len(part) > 9):
            f = (i + len(part) / 2) / nn; out.append((t, m.group(1), m.group(2), m.group(3), a0 + (a1 - a0) * f)); continue
        for pm in PIECE.finditer(part):
            f = (i + (pm.start() + pm.end()) / 2) / nn; out.append((pm.group(0), pm.group(1), '', pm.group(2), a0 + (a1 - a0) * f))
    return out
CW, CH, OV = 1300, 900, 150; reads = []; t0 = time.time(); nc = 0
for y in range(0, Ht, CH - OV):
    for x in range(0, Wd, CW - OV):
        x1, y1 = min(Wd, x + CW), min(Ht, y + CH)
        if x1 - x < 200 or y1 - y < 200: continue
        crop = bgr[y:y1, x:x1]
        if crop.min() > 245: continue
        if SC != 1.0: crop = np.asarray(Image.fromarray(crop).resize((int((x1 - x) * SC), int((y1 - y) * SC)), Image.LANCZOS))
        h0, w0 = crop.shape[:2]
        for ang in ANG:
            if ang % 360 == 0: img, Minv = crop, None
            else:
                M = cv2.getRotationMatrix2D((w0 / 2, h0 / 2), ang, 1.0); cs, sn = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(h0 * sn + w0 * cs), int(h0 * cs + w0 * sn)
                M[0, 2] += nw / 2 - w0 / 2; M[1, 2] += nh / 2 - h0 / 2; img = cv2.warpAffine(crop, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255)); Minv = cv2.invertAffineTransform(M)
            res = ocr.predict(np.ascontiguousarray(img)); nc += 1; rr = res[0]
            for text, sc, box in zip(rr['rec_texts'], rr['rec_scores'], rr['rec_polys']):
                for tk, main, suf, rend, c in pieces(text, box):
                    px, py = (c[0], c[1]) if Minv is None else (Minv[0, 0] * c[0] + Minv[0, 1] * c[1] + Minv[0, 2], Minv[1, 0] * c[0] + Minv[1, 1] * c[1] + Minv[1, 2])
                    u, v = x + px / SC, y + py / SC; mx, my = to_mosaic(u, v)
                    reads.append({'text': tk, 'main': main, 'suffix': suf, 'range_end': rend, 'conf': round(float(sc), 3), 'mx': round(mx, 2), 'my': round(my, 2), 'line': text, 'angle': ang})
reads.sort(key=lambda d: -d['conf']); kept = []
for d in reads:
    if not any(k['text'] == d['text'] and abs(k['mx'] - d['mx']) < 6 and abs(k['my'] - d['my']) < 6 for k in kept): kept.append(d)
json.dump({'window': 1, 'level': 21, 'upscale': SC, 'angles': ANG, 'crops': nc, 'readings': kept}, open(outp, 'w'))
print(f'level 21 multi-angle: {nc} crops, {len(reads)} readings, {len(kept)} kept, {time.time()-t0:.0f}s')
