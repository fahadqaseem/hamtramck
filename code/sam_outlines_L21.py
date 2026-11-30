"""sam_outlines_L21.py - same as sam_outlines.py but SAM looks at the sharp level-21 tiles (0.075 m/px) instead of the level-18 picture (0.6 m/px).
usage: python sam_outlines_L21.py WINDOW [RULES_GEOJSON] [CACHE_NAME]
The prompt points are the same colour-rule points (they are placed on the level-18 picture); only the outlines come from the sharper picture.
Polygons, centres and areas are converted back to level-18 mosaic pixels so select_sam.py / attach_numbers_tiles.py / score_draft.py work unchanged
(select_sam.py reads the cache named by its optional 7th argument). Runs in its own process (PyTorch only). Hand-made buildings are not used.
"""
import sys, os, json, math, time, pickle, warnings
warnings.filterwarnings('ignore')
import numpy as np, cv2, torch
from PIL import Image
from transformers import SamModel, SamProcessor
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
win = int(sys.argv[1]); rules = sys.argv[2] if len(sys.argv) > 2 else W + r'\draft_pc\draft_rules_B_k5_d1.geojson'; cname = sys.argv[3] if len(sys.argv) > 3 else f'sam_cache_L21_w{win}'
mg = json.load(open(W + r'\mosaic_georef.json')); mres = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
meta = json.load(open(H + r'\raw\map_meta.json')); org = meta['tileInfo']['origin']; res21 = {l['level']: l['resolution'] for l in meta['tileInfo']['lods']}[21]; span = res21 * 256
g = json.load(open(W + f'\\w{win}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']; sw, sh = g['size_px']
# window rectangle in map units -> level-21 tile range
X0, X1 = xmin + ox * mres, xmin + (ox + sw) * mres; Y1, Y0 = ymax - oy * mres, ymax - (oy + sh) * mres
c0, c1 = int((X0 - org['x']) // span), int((X1 - org['x']) // span); r0, r1 = int((org['y'] - Y1) // span), int((org['y'] - Y0) // span)
Wd, Ht = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256; R = H + r'\sanborn_1949_1951_L21'
arr = np.full((Ht, Wd, 3), 255, np.uint8); n = 0
for r in range(r0, r1 + 1):
    for c in range(c0, c1 + 1):
        for ext in ('png', 'jpg'):
            p = f'{R}\\r{r // 8}_c{c // 8}\\r{r}_c{c}.{ext}'
            if os.path.exists(p):
                a = np.asarray(Image.open(p).convert('RGBA')); arr[(r - r0) * 256:(r - r0 + 1) * 256, (c - c0) * 256:(c - c0 + 1) * 256] = np.where(a[..., 3:4] > 0, a[..., :3], 255); n += 1; break
print('tiles stitched', n, 'of', (r1 - r0 + 1) * (c1 - c0 + 1), '| picture', Wd, 'x', Ht, flush=True)
def mos_to_l21(mx, my):
    x = xmin + mx * mres; y = ymax - my * mres; return (x - org['x']) / res21 - c0 * 256, (org['y'] - y) / res21 - r0 * 256
def l21_to_mos(u, v):
    x = org['x'] + c0 * span + u * res21; y = org['y'] - r0 * span - v * res21; return (x - xmin) / mres, (ymax - y) / mres
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137
    return (x - xmin) / mres, (ymax - y) / mres
feats = json.load(open(rules))['features']; allrp = np.array([to_px(*f['geometry']['coordinates']) for f in feats]); allw = [f['properties']['window'] for f in feats]
idx = [i for i in range(len(feats)) if allw[i] == f'w{win}']
rp21 = {i: mos_to_l21(*allrp[i]) for i in idx}
proc = SamProcessor.from_pretrained('facebook/sam-vit-base'); model = SamModel.from_pretrained('facebook/sam-vit-base').to('cuda').eval()
CELL, MARG = 800, 160; px_ratio = (mres / res21) ** 2     # level-21 pixels per level-18 pixel (squared)
cache = []; t0 = time.time(); ncell = 0
for cy in range(0, Ht, CELL):
    for cx in range(0, Wd, CELL):
        cell = [i for i in idx if cx <= rp21[i][0] < cx + CELL and cy <= rp21[i][1] < cy + CELL]
        if not cell: continue
        x0, y0 = max(0, cx - MARG), max(0, cy - MARG); x1, y1 = min(Wd, cx + CELL + MARG), min(Ht, cy + CELL + MARG)
        img = Image.fromarray(arr[y0:y1, x0:x1]); inp = proc(img, return_tensors='pt'); sc = float(inp['reshaped_input_sizes'][0][0]) / img.size[1]
        with torch.no_grad(): emb = model.get_image_embeddings(inp['pixel_values'].to('cuda'))
        near = [i for i in idx if x0 <= rp21[i][0] < x1 and y0 <= rp21[i][1] < y1]
        nx = np.clip(np.array([rp21[i][0] - x0 for i in near]).astype(int), 0, img.size[0] - 1); ny = np.clip(np.array([rp21[i][1] - y0 for i in near]).astype(int), 0, img.size[1] - 1)
        for s in range(0, len(cell), 24):
            chunk = cell[s:s + 24]
            pts = np.array([[rp21[i][0] - x0, rp21[i][1] - y0] for i in chunk], np.float32)
            tp = torch.tensor(pts * sc, dtype=torch.float32).view(1, len(chunk), 1, 2).to('cuda'); tl = torch.ones(1, len(chunk), 1, dtype=torch.long).to('cuda')
            with torch.no_grad(): out = model(image_embeddings=emb, input_points=tp, input_labels=tl, multimask_output=True)
            masks = proc.image_processor.post_process_masks(out.pred_masks.cpu(), inp['original_sizes'], inp['reshaped_input_sizes'])[0].numpy(); iou = out.iou_scores[0].cpu().numpy()
            for k, i in enumerate(chunk):
                cands = []
                for m in range(3):
                    mk = masks[k, m]; a = int(mk.sum())
                    if a == 0: cands.append(None); continue
                    ys, xs = np.nonzero(mk); contains = int(mk[ny, nx].sum()) - 1
                    cnt, _ = cv2.findContours(mk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    c = max(cnt, key=cv2.contourArea); c = cv2.approxPolyDP(c, 4.0, True)[:, 0, :].astype(float)
                    poly = [list(l21_to_mos(float(p[0]) + x0, float(p[1]) + y0)) for p in c]
                    mx, my = l21_to_mos(float(xs.mean()) + x0 + 0.5, float(ys.mean()) + y0 + 0.5)
                    cands.append({'area_px': a / px_ratio, 'cx': mx, 'cy': my, 'iou': float(iou[k, m]), 'contains': contains, 'poly': poly})
                cache.append({'rule_index': i, 'window': f'w{win}', 'cands': cands})
        ncell += 1
        if ncell % 20 == 0: print(f'cells {ncell} prompts {len(cache)} | {time.time()-t0:.0f}s', flush=True)
pickle.dump(cache, open(W + f'\\draft_pc\\{cname}.pkl', 'wb'))
print('done: prompts', len(cache), 'cells', ncell, 'time %.0fs' % (time.time() - t0), 'peak GPU memory %.2f GB' % (torch.cuda.max_memory_allocated() / 1e9))
