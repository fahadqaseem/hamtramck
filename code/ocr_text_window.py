"""ocr_text_window.py - read ALL text lines (not only numbers) on the stitched level-20 picture of one window, for the street-name step.
usage: python ocr_text_window.py WINDOW(1-3) [ROTATE_DEG]   (ROTATE_DEG turns the picture counterclockwise before reading, so slanted street labels become horizontal; e.g. 64)      (needs work/ocr_tiles/w<N>_L20.jpg from ocr_tiles_window.py)
Writes work/ocr_tiles/w<N>_L20_text.json: every text line with its confidence, position and direction in mosaic (level-18) pixels.
No PyTorch in this process. The hand-made buildings are not used.
"""
import sys, os, json, math, time, warnings
sys.modules['torch'] = None
warnings.filterwarnings('ignore'); os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
from paddleocr import PaddleOCR
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; OUT = W + r'\ocr_tiles'
wi = int(sys.argv[1]); ROT = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0; g = json.load(open(f'{H}\\sanborn_1949_1951_L20_windows\\w{wi}\\_grid.json'))
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; res20 = g['resolution_m_per_px']
def to_mosaic(u, v): return ((g['tile_xmin'] + u * res20 - xmin) / mres, (ymax - (g['tile_ymax'] - v * res20)) / mres)
arr = np.asarray(Image.open(OUT + f'\\w{wi}_L20.jpg').convert('RGB'))[:, :, ::-1].copy(); H_, W_ = arr.shape[:2]
import cv2
Minv = None
if ROT:
    c = (W_ / 2, H_ / 2); M = cv2.getRotationMatrix2D(c, ROT, 1.0); cs, sn = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(H_ * sn + W_ * cs), int(H_ * cs + W_ * sn)
    M[0, 2] += nw / 2 - c[0]; M[1, 2] += nh / 2 - c[1]; arr = cv2.warpAffine(arr, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255)); Minv = cv2.invertAffineTransform(M); H_, W_ = arr.shape[:2]
    print('rotated picture', W_, 'x', H_, flush=True)
ocr = PaddleOCR(text_detection_model_name='PP-OCRv5_server_det', text_recognition_model_name='PP-OCRv5_mobile_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='gpu')
CW, CH, OV = 1300, 900, 150; lines = []; t0 = time.time()
for y in range(0, H_, CH - OV):
    for x in range(0, W_, CW - OV):
        x1, y1 = min(W_, x + CW), min(H_, y + CH)
        if x1 - x < 200 or y1 - y < 200: continue
        crop = arr[y:y1, x:x1]
        if crop.min() > 245: continue
        r = ocr.predict(np.ascontiguousarray(crop))[0]
        for text, sc, box in zip(r['rec_texts'], r['rec_scores'], r['rec_polys']):
            b = np.array(box, float); e = [np.linalg.norm(b[(i + 1) % 4] - b[i]) for i in range(4)]
            if e[0] + e[2] >= e[1] + e[3]: p0, p1 = (b[0] + b[3]) / 2, (b[1] + b[2]) / 2; L = (e[0] + e[2]) / 2; Hh = (e[1] + e[3]) / 2
            else: p0, p1 = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2; L = (e[1] + e[3]) / 2; Hh = (e[0] + e[2]) / 2
            ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
            while ang > 90: ang -= 180
            while ang <= -90: ang += 180
            c = b.mean(0); u, v = x + c[0], y + c[1]
            if Minv is not None: u, v = Minv @ np.array([u, v, 1.0]); ang = ang + ROT; ang = (ang + 90) % 180 - 90
            mx, my = to_mosaic(u, v)
            lines.append({'text': text, 'conf': round(float(sc), 3), 'mx': round(mx, 2), 'my': round(my, 2), 'angle': round(ang, 1), 'len_px20': round(L, 1), 'h_px20': round(Hh, 1)})
json.dump({'window': wi, 'lines': lines}, open(OUT + f'\\w{wi}_L20_text' + (f'_rot{int(ROT)}' if ROT else '') + '.json', 'w'))
print(f'w{wi}: {len(lines)} text lines, {time.time()-t0:.0f}s')

