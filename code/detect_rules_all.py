# whole-map copy of detect_rules.py (same rule, whole mosaic; window label w1-w3 inside the test windows, else rest)
"""detect_rules.py - baseline building finder from Sanborn fill colours (no learned model).
usage: python detect_rules.py NAME CLOSE_K DARK_SPLIT MIN_M2 MAX_M2 [S_MIN] [V_MIN]
Reads the mosaic from the saved .npy (or mosaic_L18.png), windows w1-w3, writes work/draft_pc/draft_rules_NAME.geojson
Colour pixel = has map, saturation >= S_MIN and brightness >= V_MIN (yellow, pink/red and blue fills; not cream paper, grey or black ink).
"""
import sys, os, json, math
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
name, close_k, dark_split, min_m2, max_m2 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
S_MIN = float(sys.argv[6]) if len(sys.argv) > 6 else 0.30
V_MIN = float(sys.argv[7]) if len(sys.argv) > 7 else 0.45
mos = np.asarray(Image.open(W + r'\mosaic_L18.png').convert('RGB'))
valid = np.asarray(Image.open(W + r'\mosaic_mapmask.png')) > 0
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
ground = res * math.cos(math.radians(42.39)); px_m2 = ground * ground
def lonlat(px, py):
    x = xmin + px * res; y = ymax - py * res
    return x / 20037508.342789 * 180, math.degrees(2 * math.atan(math.exp(y / 6378137)) - math.pi / 2)
feats = []
WR = []
for q in (1, 2, 3):
    g = json.load(open(W + '\\w' + str(q) + '_georef.json')); WR.append((q, g['pixel_offset_in_mosaic'][0], g['pixel_offset_in_mosaic'][1], g['size_px'][0], g['size_px'][1]))
def wlabel(x, y):
    for q, a, b, c, d in WR:
        if a <= x < a + c and b <= y < b + d: return 'w' + str(q)
    return 'rest'
for w in (0,):
    ox, oy = 0, 0; sh, sw = mos.shape[:2]
    rgb = np.ascontiguousarray(mos[oy:oy + sh, ox:ox + sw]); vm = valid[oy:oy + sh, ox:ox + sw]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    col = (hsv[..., 1] >= S_MIN * 255) & (hsv[..., 2] >= V_MIN * 255) & vm
    dark = hsv[..., 2] < 0.35 * 255
    m = col.astype(np.uint8)
    if close_k > 1:
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close_k, close_k), np.uint8))   # fills letters and small numbers inside buildings
    if dark_split > 0:
        d = cv2.dilate(dark.astype(np.uint8), np.ones((dark_split * 2 + 1,) * 2, np.uint8))
        m = m & (1 - d)                                                                    # printed dark lines separate neighbours
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=4)
    for i in range(1, n):
        a_m2 = st[i, cv2.CC_STAT_AREA] * px_m2
        if a_m2 < min_m2 or a_m2 > max_m2: continue
        bw, bh = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        fill = st[i, cv2.CC_STAT_AREA] / float(bw * bh)
        cx, cy = cen[i]; lo, la = lonlat(ox + cx + 0.5, oy + cy + 0.5)
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lo, la]},
                      'properties': {'confidence': round(float(fill), 2), 'area_m2': round(a_m2, 1), 'source': "draft", 'window': wlabel(ox + cx, oy + cy), 'method': name}})
    print(name, f'w{w}', 'detections so far', len(feats), flush=True)
os.makedirs(W + r'\draft_pc', exist_ok=True)
json.dump({'type': 'FeatureCollection', 'features': feats}, open(W + f'\\draft_pc\\draft_rules_ALL_{name}.geojson', 'w'))
a = np.array([f['properties']['area_m2'] for f in feats]); print(name, 'total', len(feats), 'median area m2', round(float(np.median(a)), 1))
