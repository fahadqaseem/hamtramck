"""ocr_sheets.py - P3c: read house numbers on the full-size map sheets with PaddleOCR on the graphics card.
usage: python ocr_sheets.py DETECTOR OUTDIR [SHEET_NAME ...]     (no sheet names = all accepted sheets in work/sheet_registration)
  DETECTOR: PP-OCRv5_mobile_det or PP-OCRv5_server_det
For each sheet: decode at full size, cut overlapping crops (1300 x 900, 150 px overlap), run the reader at scale 1, keep tokens that look like
house numbers (3 to 5 digits, optional letter suffix or hyphen range such as 2618-20). A text line that holds several labels is split on
spaces and each token gets its own position. Writes OUTDIR/<sheet>_ocr.json (positions are in full-size sheet pixels). Resumable.
Runs in its own process: PyTorch must not be imported here (its cuDNN clashes with Paddle's).
"""
import sys, os, re, json, glob, time, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore')
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np
from PIL import Image
from paddleocr import PaddleOCR
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
det, outdir = sys.argv[1], sys.argv[2]; names = sys.argv[3:]
os.makedirs(outdir, exist_ok=True)
if not names:
    for f in sorted(glob.glob(W + r'\sheet_registration\*.json')):
        r = json.load(open(f))
        if r.get('accepted_final'): names.append(r['sheet'])
ocr = PaddleOCR(text_detection_model_name=det, text_recognition_model_name='PP-OCRv5_mobile_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='gpu')
TOK = re.compile(r'^(\d{3,5})([A-Za-z]?)(?:[-–](\d{1,5}))?$')
CW, CH, OV = 1300, 900, 150
def tokens(text, box):
    """split a text line on spaces; give each token a position along the long axis of its box"""
    box = np.array(box, float); parts = text.split()
    if not parts: return []
    # long axis: from the midpoint of the first short side to the midpoint of the opposite one
    e = [np.linalg.norm(box[(i + 1) % 4] - box[i]) for i in range(4)]
    if e[0] + e[2] >= e[1] + e[3]: a0, a1 = (box[0] + box[3]) / 2, (box[1] + box[2]) / 2
    else: a0, a1 = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
    n = max(len(text), 1); out = []; pos = 0
    for p in parts:
        i = text.index(p, pos); pos = i + len(p); f = (i + len(p) / 2) / n
        c = a0 + (a1 - a0) * f; out.append((p, c))
    return out
t0 = time.time()
for name in names:
    fo = os.path.join(outdir, name + '_ocr.json')
    if os.path.exists(fo): continue
    im = Image.open(H + f'\\sheets_loc\\{name}.jp2').convert('RGB'); arr = np.asarray(im)[:, :, ::-1].copy()   # BGR for Paddle
    h, w = arr.shape[:2]; reads = []; ncrops = 0
    for y in range(0, h, CH - OV):
        for x in range(0, w, CW - OV):
            x1, y1 = min(w, x + CW), min(h, y + CH)
            if x1 - x < 200 or y1 - y < 200: continue
            res = ocr.predict(np.ascontiguousarray(arr[y:y1, x:x1])); ncrops += 1
            r = res[0]
            for text, sc, box in zip(r['rec_texts'], r['rec_scores'], r['rec_polys']):
                for tk, c in tokens(text, box):
                    t = re.sub(r'^[^\dA-Za-z]+|[^\dA-Za-z]+$', '', tk)
                    m = TOK.match(t)
                    if m: reads.append({'text': t, 'main': m.group(1), 'suffix': m.group(2), 'range_end': m.group(3), 'conf': round(float(sc), 3), 'x': round(float(c[0] + x), 1), 'y': round(float(c[1] + y), 1), 'line': text})
    # drop duplicates from crop overlaps (same text within 25 px): keep the most confident
    reads.sort(key=lambda d: -d['conf']); kept = []
    for d in reads:
        if not any(k['text'] == d['text'] and abs(k['x'] - d['x']) < 25 and abs(k['y'] - d['y']) < 25 for k in kept): kept.append(d)
    json.dump({'sheet': name, 'size': [w, h], 'detector': det, 'crops': ncrops, 'readings': kept}, open(fo, 'w'))
    print(f'{name}: {ncrops} crops, {len(kept)} number readings, {time.time()-t0:.0f}s', flush=True)
