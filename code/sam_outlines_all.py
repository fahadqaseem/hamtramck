# whole-map copy of sam_outlines.py (every rule point on the level-18 mosaic; cache sam_cache_ALL.pkl)
"""sam_outlines.py - run SAM (facebook/sam-vit-base) on the graphics card, prompted by the colour-rule points (P2).
Step 1 of 2: for every rule point in windows w1-w3 it keeps the 3 candidate masks SAM returns (area, centroid, predicted quality,
how many other rule points the mask swallows, outline) in a cache file. select_sam.py then picks masks and writes the draft layer.
Runs in its own process: PyTorch and PaddleOCR must not share a process.
usage: python sam_outlines.py [RULES_GEOJSON]
"""
import sys, os, json, math, time, pickle, warnings
warnings.filterwarnings('ignore')
import numpy as np, cv2, torch
from PIL import Image
from transformers import SamModel, SamProcessor
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'
rules = sys.argv[1] if len(sys.argv) > 1 else W + r'\draft_pc\draft_rules_B_k5_d1.geojson'
mos = np.asarray(Image.open(W + r'\mosaic_L18.png').convert('RGB'))
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137
    return (x - xmin) / res, (ymax - y) / res
feats = json.load(open(rules))['features']
rp = np.array([to_px(*f['geometry']['coordinates']) for f in feats]); rw = [f['properties']['window'] for f in feats]
proc = SamProcessor.from_pretrained('facebook/sam-vit-base'); model = SamModel.from_pretrained('facebook/sam-vit-base').to('cuda').eval()
CELL, MARG = 400, 80
cache = []; t0 = time.time()
for w in (0,):
    ox, oy = 0, 0; sh, sw = mos.shape[:2]
    idx = list(range(len(rp)))
    for cy in range(0, sh, CELL):
        for cx in range(0, sw, CELL):
            cell = [i for i in idx if ox + cx <= rp[i, 0] < ox + cx + CELL and oy + cy <= rp[i, 1] < oy + cy + CELL]
            if not cell: continue
            x0, y0 = max(0, cx - MARG), max(0, cy - MARG); x1, y1 = min(sw, cx + CELL + MARG), min(sh, cy + CELL + MARG)
            img = Image.fromarray(mos[oy + y0:oy + y1, ox + x0:ox + x1])
            inp = proc(img, return_tensors='pt'); sc = float(inp['reshaped_input_sizes'][0][0]) / img.size[1]
            with torch.no_grad(): emb = model.get_image_embeddings(inp['pixel_values'].to('cuda'))
            near = [i for i in idx if ox + x0 <= rp[i, 0] < ox + x1 and oy + y0 <= rp[i, 1] < oy + y1]
            npx = np.array([[rp[i, 0] - ox - x0, rp[i, 1] - oy - y0] for i in near]); nx = np.clip(npx[:, 0].astype(int), 0, img.size[0] - 1); ny = np.clip(npx[:, 1].astype(int), 0, img.size[1] - 1)
            for s in range(0, len(cell), 48):
                chunk = cell[s:s + 48]
                pts = np.array([[rp[i, 0] - ox - x0, rp[i, 1] - oy - y0] for i in chunk], np.float32)
                tp = torch.tensor(pts * sc, dtype=torch.float32).view(1, len(chunk), 1, 2).to('cuda'); tl = torch.ones(1, len(chunk), 1, dtype=torch.long).to('cuda')
                with torch.no_grad(): out = model(image_embeddings=emb, input_points=tp, input_labels=tl, multimask_output=True)
                masks = proc.image_processor.post_process_masks(out.pred_masks.cpu(), inp['original_sizes'], inp['reshaped_input_sizes'])[0].numpy()   # (N,3,h,w) bool
                iou = out.iou_scores[0].cpu().numpy()                                                                                                  # (N,3)
                for k, i in enumerate(chunk):
                    cands = []
                    for m in range(3):
                        mk = masks[k, m]; a = int(mk.sum())
                        if a == 0: cands.append(None); continue
                        ys, xs = np.nonzero(mk); contains = int(mk[ny, nx].sum()) - 1
                        cnt, _ = cv2.findContours(mk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                        c = max(cnt, key=cv2.contourArea); c = cv2.approxPolyDP(c, 1.0, True)[:, 0, :].astype(float)
                        c[:, 0] += ox + x0; c[:, 1] += oy + y0
                        cands.append({'area_px': a, 'cx': float(xs.mean()) + ox + x0 + 0.5, 'cy': float(ys.mean()) + oy + y0 + 0.5, 'iou': float(iou[k, m]), 'contains': contains, 'poly': c.tolist()})
                    cache.append({'rule_index': i, 'window': rw[i], 'cands': cands})
            print(f'w{w} crop ({cx},{cy}) prompts so far {len(cache)} | {time.time()-t0:.0f}s', flush=True)
pickle.dump(cache, open(W + r'\draft_pc\sam_cache_ALL.pkl', 'wb'))
print('done: prompts', len(cache), 'time %.0fs' % (time.time() - t0), 'peak GPU memory %.2f GB' % (torch.cuda.max_memory_allocated() / 1e9))
