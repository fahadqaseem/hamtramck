"""ocr_tiles_L21_strip.py - read house numbers from a block of level-21 tiles (rows ROW0..ROW1, columns COL0..COL1) with PaddleOCR on the graphics card.
usage: python ocr_tiles_L21_strip.py ROW0 ROW1 COL0 COL1 OUT_JSON [SCALE]     SCALE 1 (default) or 0.5 (shrink crops first)
Stitches the tiles (transparent parts white), cuts 1300 x 900 crops with 150 px overlap, keeps 3-5 digit tokens (optional suffix letter / hyphen range),
converts positions to mosaic (level-18) pixels. Same output layout as ocr_tiles_window.py so attach_numbers_tiles.py can use it. No PyTorch here.
"""
import sys, os, re, json, time, math, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore'); os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
from paddleocr import PaddleOCR
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
r0, r1, c0, c1 = map(int, sys.argv[1:5]); outp = sys.argv[5]; SC = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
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
print('tiles stitched', n, 'of', (r1 - r0 + 1) * (c1 - c0 + 1), '| picture', Wd, 'x', Ht, flush=True)
def to_mosaic(u, v):
    x = org['x'] + c0 * span + u * res21; y = org['y'] - r0 * span - v * res21; return (x - xmin) / mres, (ymax - y) / mres
bgr = arr[:, :, ::-1].copy()
ocr = PaddleOCR(text_detection_model_name='PP-OCRv5_server_det', text_recognition_model_name='PP-OCRv5_mobile_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='gpu')
TOK = re.compile(r'^(\d{3,5})([A-Za-z]?)(?:[-\u2013](\d{1,5}))?$')
def tokens(text, box):
    box = np.array(box, float); parts = text.split()
    if not parts: return []
    e = [np.linalg.norm(box[(i + 1) % 4] - box[i]) for i in range(4)]
    if e[0] + e[2] >= e[1] + e[3]: a0, a1 = (box[0] + box[3]) / 2, (box[1] + box[2]) / 2
    else: a0, a1 = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
    nn = max(len(text), 1); out = []; pos = 0
    for p in parts:
        i = text.index(p, pos); pos = i + len(p); f = (i + len(p) / 2) / nn; out.append((p, a0 + (a1 - a0) * f))
    return out
CW, CH, OV = 1300, 900, 150; reads = []; t0 = time.time(); nc = 0
for y in range(0, Ht, CH - OV):
    for x in range(0, Wd, CW - OV):
        x1, y1 = min(Wd, x + CW), min(Ht, y + CH)
        if x1 - x < 200 or y1 - y < 200: continue
        crop = bgr[y:y1, x:x1]
        if crop.min() > 245: continue
        if SC != 1.0: crop = np.asarray(Image.fromarray(crop).resize((int((x1 - x) * SC), int((y1 - y) * SC)), Image.LANCZOS))
        res = ocr.predict(np.ascontiguousarray(crop)); nc += 1; rr = res[0]
        for text, sc, box in zip(rr['rec_texts'], rr['rec_scores'], rr['rec_polys']):
            for tk, c in tokens(text, box):
                t = re.sub(r'^[^\dA-Za-z]+|[^\dA-Za-z]+$', '', tk); m = TOK.match(t)
                if m:
                    u, v = x + c[0] / SC, y + c[1] / SC; mx, my = to_mosaic(u, v)
                    reads.append({'text': t, 'main': m.group(1), 'suffix': m.group(2), 'range_end': m.group(3), 'conf': round(float(sc), 3), 'mx': round(mx, 2), 'my': round(my, 2), 'line': text})
reads.sort(key=lambda d: -d['conf']); kept = []
for d in reads:
    if not any(k['text'] == d['text'] and abs(k['mx'] - d['mx']) < 6 and abs(k['my'] - d['my']) < 6 for k in kept): kept.append(d)
json.dump({'window': 1, 'level': 21, 'upscale': SC, 'crops': nc, 'readings': kept}, open(outp, 'w'))
print(f'level 21 strip: {nc} crops, {len(kept)} number readings, {time.time()-t0:.0f}s')
