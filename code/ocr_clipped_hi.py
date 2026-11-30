"""ocr_clipped_hi.py - read house numbers on the three sharp single-sheet exports (raw/sheets_mtu_clipped_hi, 2x2 pieces, about 0.05 m/px, UTM 17N).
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
BBOX = {}   # file -> bbox (from the export log)
for ln in open(HI + r'\_bboxes.txt'): f, b = ln.strip().split('|'); BBOX[f] = [float(v) for v in b.split(',')]
def utm_to_lonlat(E, N, zone=17):
    a = 6378137.0; f = 1 / 298.257222101; k0 = 0.9996; e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    x = E - 500000.0; M = N / k0; mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    fp = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu) + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    C1 = ep2 * math.cos(fp) ** 2; T1 = math.tan(fp) ** 2; N1 = a / math.sqrt(1 - e2 * math.sin(fp) ** 2); R1 = a * (1 - e2) / (1 - e2 * math.sin(fp) ** 2) ** 1.5; D = x / (N1 * k0)
    lat = fp - (N1 * math.tan(fp) / R1) * (D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24 + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ep2 - 3 * C1 ** 2) * D ** 6 / 720)
    lon = (D - (1 + 2 * T1 + C1) * D ** 3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120) / math.cos(fp)
    return math.degrees(lon) + (zone * 6 - 183), math.degrees(lat)
def to_mosaic(E, N):
    lon, lat = utm_to_lonlat(E, N); x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137
    return (x - xmin) / mres, (ymax - y) / mres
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
for fn in sorted(BBOX):
    bb = BBOX[fn]; im = np.asarray(Image.open(HI + '\\' + fn).convert('RGB')); Ht, Wd = im.shape[:2]; bgr = im[:, :, ::-1].copy()
    pxE = (bb[2] - bb[0]) / Wd; pxN = (bb[3] - bb[1]) / Ht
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
                        u, v = x + c[0], y + c[1]; mx, my = to_mosaic(bb[0] + u * pxE, bb[3] - v * pxN)
                        reads.append({'text': t, 'main': m.group(1), 'suffix': m.group(2), 'range_end': m.group(3), 'conf': round(float(sc), 3), 'mx': round(mx, 2), 'my': round(my, 2), 'line': text, 'piece': fn})
    print(fn, 'done', len(reads), f'{time.time()-t0:.0f}s', flush=True)
reads.sort(key=lambda d: -d['conf']); kept = []
for d in reads:
    if not any(k['text'] == d['text'] and abs(k['mx'] - d['mx']) < 6 and abs(k['my'] - d['my']) < 6 for k in kept): kept.append(d)
json.dump({'window': 0, 'level': 'hi', 'upscale': 1.0, 'crops': nc, 'readings': kept}, open(outp, 'w'))
print(f'sharp single sheets: {nc} crops, {len(kept)} number readings, {time.time()-t0:.0f}s')
