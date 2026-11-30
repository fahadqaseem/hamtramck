"""ocr_rectified.py - read house numbers on the straightened (piecewise-fitted) sheets in work/rectified_sheets; positions from each sheet's json.
usage: python ocr_clipped_hi.py OUT_JSON      (PaddleOCR on the graphics card; no PyTorch)
Each piece is cut into 1300 x 900 crops with 150 px overlap; 3-5 digit tokens are kept (optional suffix letter / range), positions converted UTM17N -> lon/lat -> mosaic pixels.
Output layout is the same as ocr_tiles_L21_strip.py, so attach_numbers_tiles.py can use it. Hand-made buildings are not used."""
import sys, os, re, json, time, math, glob, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore'); os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
from paddleocr import PaddleOCR
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; HI = H + r'\raw\sheets_mtu_clipped_hi'
outp = sys.argv[1]
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
RS = W + chr(92) + 'rectified_sheets'
MAP = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(RS + chr(92) + '*.json')}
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
for nm in sorted(MAP):
    mp = MAP[nm]['mosaic_px_from_picture_px']; im = np.asarray(Image.open(RS + chr(92) + nm + '.jpg').convert('RGB')); Ht, Wd = im.shape[:2]; bgr = im[:, :, ::-1].copy()
    for y in range(0, Ht, CH - OV):
        for x in range(0, Wd, CW - OV):
            x1, y1 = min(Wd, x + CW), min(Ht, y + CH)
            if x1 - x < 200 or y1 - y < 200: continue
            crop = bgr[y:y1, x:x1]
            if crop.min() > 245: continue
            rr = ocr.predict(np.ascontiguousarray(crop))[0]; nc += 1
            for text, sc, box in zip(rr['rec_texts'], rr['rec_scores'], rr['rec_polys']):
                for tk, c in tokens(text, box):
                    t = re.sub(r'^[^\dA-Za-z]+|[^\dA-Za-z]+$', '', tk); m = TOK.match(t)
                    if m:
                        u, v = x + c[0], y + c[1]; mx, my = mp['a'] * u + mp['bx'], mp['a'] * v + mp['by']
                        reads.append({'text': t, 'main': m.group(1), 'suffix': m.group(2), 'range_end': m.group(3), 'conf': round(float(sc), 3), 'mx': round(mx, 2), 'my': round(my, 2), 'line': text, 'piece': nm})
    print(nm, 'done', len(reads), f'{time.time()-t0:.0f}s', flush=True)
reads.sort(key=lambda d: -d['conf']); kept = []
for d in reads:
    if not any(k['text'] == d['text'] and abs(k['mx'] - d['mx']) < 6 and abs(k['my'] - d['my']) < 6 for k in kept): kept.append(d)
json.dump({'window': 0, 'level': 'rect', 'upscale': 1.0, 'crops': nc, 'readings': kept}, open(outp, 'w'))
print(f'sharp single sheets: {nc} crops, {len(kept)} number readings, {time.time()-t0:.0f}s')
