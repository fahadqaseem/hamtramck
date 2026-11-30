"""ocr_tiles_window.py - stitch one window of level-20 tiles and read house numbers from it with PaddleOCR on the graphics card.
usage: python ocr_tiles_window.py WINDOW(1-3) UPSCALE(1 or 2) [DETECTOR]
Stitches hamtramck/sanborn_1949_1951_L20_windows/w<N> into one picture (transparent areas white), saves work/ocr_tiles/w<N>_L20.jpg,
cuts overlapping crops (1300 x 900 px, 150 px overlap; crops are enlarged by UPSCALE before reading), keeps 3-5 digit tokens (optional suffix letter / hyphen range)
and converts each reading's position to mosaic (level-18) pixels. Writes work/ocr_tiles/w<N>_L20_u<UPSCALE>_ocr.json.
No PyTorch here (its cuDNN clashes with Paddle's). The hand-made buildings are not used.
"""
import sys, os, re, json, time, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore'); os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
from paddleocr import PaddleOCR
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; OUT = W + r'\ocr_tiles'; os.makedirs(OUT, exist_ok=True)
wi = int(sys.argv[1]); UP = int(sys.argv[2]); det = sys.argv[3] if len(sys.argv) > 3 else 'PP-OCRv5_server_det'
D = f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}'; g = json.load(open(D + r'\_grid.json'))
c0, c1 = g['cols']; r0, r1 = g['rows']; W_, H_ = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
arr = np.full((H_, W_, 3), 255, np.uint8); n = 0
for r in range(r0, r1 + 1):
    for c in range(c0, c1 + 1):
        for ext in ('png', 'jpg'):
            p = f'{D}\\r{r}_c{c}.{ext}'
            if os.path.exists(p):
                a = np.asarray(Image.open(p).convert('RGBA')); rgb = np.where(a[..., 3:4] > 0, a[..., :3], 255)
                arr[(r - r0) * 256:(r - r0 + 1) * 256, (c - c0) * 256:(c - c0 + 1) * 256] = rgb; n += 1; break
print('tiles stitched', n, 'picture', W_, 'x', H_, flush=True)
Image.fromarray(arr).save(OUT + f'\\w{wi}_L20.jpg', quality=92)
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; res20 = g['resolution_m_per_px']
def to_mosaic(u, v):
    x = g['tile_xmin'] + u * res20; y = g['tile_ymax'] - v * res20; return (x - xmin) / mres, (ymax - y) / mres
bgr = arr[:, :, ::-1].copy()
ocr = PaddleOCR(text_detection_model_name=det, text_recognition_model_name='PP-OCRv5_mobile_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='gpu')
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
for y in range(0, H_, CH - OV):
    for x in range(0, W_, CW - OV):
        x1, y1 = min(W_, x + CW), min(H_, y + CH)
        if x1 - x < 200 or y1 - y < 200: continue
        crop = bgr[y:y1, x:x1]
        if crop.min() > 245: continue                      # blank crop
        if UP > 1: crop = np.asarray(Image.fromarray(crop).resize(((x1 - x) * UP, (y1 - y) * UP), Image.BICUBIC))
        res = ocr.predict(np.ascontiguousarray(crop)); nc += 1; r = res[0]
        for text, sc, box in zip(r['rec_texts'], r['rec_scores'], r['rec_polys']):
            for tk, c in tokens(text, box):
                t = re.sub(r'^[^\dA-Za-z]+|[^\dA-Za-z]+$', '', tk); m = TOK.match(t)
                if m:
                    u, v = x + c[0] / UP, y + c[1] / UP; mx, my = to_mosaic(u, v)
                    reads.append({'text': t, 'main': m.group(1), 'suffix': m.group(2), 'range_end': m.group(3), 'conf': round(float(sc), 3), 'u': round(float(u), 1), 'v': round(float(v), 1), 'mx': round(mx, 2), 'my': round(my, 2), 'line': text})
reads.sort(key=lambda d: -d['conf']); kept = []
for d in reads:
    if not any(k['text'] == d['text'] and abs(k['u'] - d['u']) < 25 and abs(k['v'] - d['v']) < 25 for k in kept): kept.append(d)
json.dump({'window': wi, 'level': 20, 'upscale': UP, 'detector': det, 'crops': nc, 'readings': kept}, open(OUT + f'\\w{wi}_L20_u{UP}_ocr.json', 'w'))
print(f'w{wi} L20 upscale {UP}: {nc} crops, {len(kept)} number readings, {time.time()-t0:.0f}s')
