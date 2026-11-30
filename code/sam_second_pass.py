"""sam_second_pass.py - recall test: a second outline pass on ground the first pass left uncovered (window 1 only; PyTorch process; hand-made buildings are not used).
usage: python sam_second_pass.py WINDOW OUT_NAME [BASE_NAME=S2_15_3000_k2] [STEP_PX=12] [MIN_M2=40] [MAX_M2=1500] [MIN_IOU=0.85] [MAX_OVERLAP=0.2]
1. Cover mask = all first-pass outlines (grown by 2 px).  2. Prompt points on a grid (STEP_PX) over uncovered ground that is inside the map and not dark ink.
3. SAM returns 3 masks per point; the best-scoring one with area between MIN_M2 and MAX_M2, score >= MIN_IOU and overlap with the cover mask < MAX_OVERLAP is kept.
4. Kept masks are accepted greedily by score; a mask that overlaps already accepted new masks by 20% or more is dropped.
Writes draft_pc/draft_sam_<OUT_NAME>.geojson / _polygons.geojson = first-pass buildings + accepted new ones (property pass = 1 or 2).
"""
import sys, os, json, math, time, warnings
warnings.filterwarnings('ignore')
import numpy as np, cv2, torch
from PIL import Image
from transformers import SamModel, SamProcessor
Image.MAX_IMAGE_PIXELS = None
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
win = int(sys.argv[1]); outn = sys.argv[2]; base = sys.argv[3] if len(sys.argv) > 3 else 'S2_15_3000_k2'
STEP = int(sys.argv[4]) if len(sys.argv) > 4 else 12; MINM = float(sys.argv[5]) if len(sys.argv) > 5 else 40; MAXM = float(sys.argv[6]) if len(sys.argv) > 6 else 1500
MINI = float(sys.argv[7]) if len(sys.argv) > 7 else 0.85; MAXO = float(sys.argv[8]) if len(sys.argv) > 8 else 0.2
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']; ground = res * math.cos(math.radians(42.39)); px_m2 = ground * ground
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return (x - xmin) / res, (ymax - y) / res
def lonlat(px, py):
    x = xmin + px * res; y = ymax - py * res; return x / 20037508.342789 * 180, math.degrees(2 * math.atan(math.exp(y / 6378137)) - math.pi / 2)
g = json.load(open(W + f'/w{win}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']; sw, sh = g['size_px']
mos = np.asarray(Image.open(W + '/mosaic_L18.png').convert('RGB'))[oy:oy + sh, ox:ox + sw].copy(); valid = (np.asarray(Image.open(W + '/mosaic_mapmask.png'))[oy:oy + sh, ox:ox + sw] > 0)
hsv = cv2.cvtColor(mos, cv2.COLOR_RGB2HSV); notdark = hsv[..., 2] >= 0.35 * 255
P1 = json.load(open(f'{DP}/draft_sam_{base}.geojson'))['features']; G1 = json.load(open(f'{DP}/draft_sam_{base}_polygons.geojson'))['features']
P1 = [f for f in P1 if f['properties']['window'] == f'w{win}']; ids1 = {f['properties']['id'] for f in P1}; G1 = [f for f in G1 if f['properties']['id'] in ids1]
cover = np.zeros((sh, sw), np.uint8)
for f in G1:
    pts = (np.array([to_px(*c) for c in f['geometry']['coordinates'][0]]) - [ox, oy]); cv2.fillPoly(cover, [np.round(pts).astype(np.int32)], 1)
cover = cv2.dilate(cover, np.ones((5, 5), np.uint8)); print('first-pass buildings', len(P1), '| covered share of window %.1f%%' % (100 * cover.mean()), flush=True)
gy, gx = np.mgrid[STEP // 2:sh:STEP, STEP // 2:sw:STEP]; ok = (cover[gy, gx] == 0) & valid[gy, gx] & notdark[gy, gx]; PX = np.stack([gx[ok], gy[ok]], 1).astype(np.float32); print('prompt points', len(PX), flush=True)
proc = SamProcessor.from_pretrained('facebook/sam-vit-base'); model = SamModel.from_pretrained('facebook/sam-vit-base').to('cuda').eval()
CELL, MARG = 400, 80; new = []; t0 = time.time()
for cy in range(0, sh, CELL):
    for cx in range(0, sw, CELL):
        sel = PX[(PX[:, 0] >= cx) & (PX[:, 0] < cx + CELL) & (PX[:, 1] >= cy) & (PX[:, 1] < cy + CELL)]
        if len(sel) == 0: continue
        x0, y0 = max(0, cx - MARG), max(0, cy - MARG); x1, y1 = min(sw, cx + CELL + MARG), min(sh, cy + CELL + MARG)
        img = Image.fromarray(mos[y0:y1, x0:x1]); inp = proc(img, return_tensors='pt'); sc = float(inp['reshaped_input_sizes'][0][0]) / img.size[1]
        with torch.no_grad(): emb = model.get_image_embeddings(inp['pixel_values'].to('cuda'))
        for s in range(0, len(sel), 48):
            ch = sel[s:s + 48]; pts = ch - [x0, y0]
            tp = torch.tensor(pts * sc, dtype=torch.float32).view(1, len(ch), 1, 2).to('cuda'); tl = torch.ones(1, len(ch), 1, dtype=torch.long).to('cuda')
            with torch.no_grad(): out = model(image_embeddings=emb, input_points=tp, input_labels=tl, multimask_output=True)
            masks = proc.image_processor.post_process_masks(out.pred_masks.cpu(), inp['original_sizes'], inp['reshaped_input_sizes'])[0].numpy(); iou = out.iou_scores[0].cpu().numpy()
            for k in range(len(ch)):
                best = None
                for m in range(3):
                    mk = masks[k, m]; a = int(mk.sum()) * px_m2
                    if a < MINM or a > MAXM or iou[k, m] < MINI: continue
                    full = np.zeros((sh, sw), bool); full[y0:y1, x0:x1] = mk
                    if (full & (cover > 0)).sum() / max(full.sum(), 1) >= MAXO: continue
                    if best is None or iou[k, m] > best[0]: best = (float(iou[k, m]), mk, a)
                if best:
                    mk = best[1]; cnt, _ = cv2.findContours(mk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); c = max(cnt, key=cv2.contourArea); c = cv2.approxPolyDP(c, 1.0, True)[:, 0, :].astype(float)
                    c[:, 0] += x0; c[:, 1] += y0; new.append((best[0], c, best[2]))
    print(f'cell ({cx},{cy}) candidates {len(new)} | {time.time()-t0:.0f}s', flush=True)
new.sort(key=lambda t: -t[0]); taken = np.zeros((sh, sw), np.uint8); acc = []
for iou, c, a in new:
    m = np.zeros((sh, sw), np.uint8); cv2.fillPoly(m, [np.round(c).astype(np.int32)], 1); n = max(int(m.sum()), 1)
    if (m & taken).sum() / n >= 0.2: continue
    taken |= m; acc.append((iou, c, a))
print('candidates', len(new), '-> accepted new buildings', len(acc), flush=True)
pts_out = json.load(open(f'{DP}/draft_sam_{base}.geojson'))['features']; pol_out = json.load(open(f'{DP}/draft_sam_{base}_polygons.geojson'))['features']
for f in pts_out + pol_out: f['properties']['pass'] = 1
nid = max(f['properties']['id'] for f in pts_out) + 1
for iou, c, a in acc:
    cx_, cy_ = c.mean(0)[0], c.mean(0)[1]; m = np.zeros((sh, sw), np.uint8); cv2.fillPoly(m, [np.round(c).astype(np.int32)], 1); ys, xs = np.nonzero(m); cx_, cy_ = xs.mean() + 0.5, ys.mean() + 0.5
    props = {'id': nid, 'confidence': round(iou, 3), 'area_m2': round(a, 1), 'source': "draft", 'window': f'w{win}', 'method': 'sam2:' + outn, 'pass': 2}; nid += 1
    lo, la = lonlat(cx_ + ox, cy_ + oy); pts_out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lo, la]}, 'properties': props})
    ring = [list(lonlat(x + ox, y + oy)) for x, y in c]
    if len(ring) >= 3: pol_out.append({'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [ring + [ring[0]]]}, 'properties': props})
json.dump({'type': 'FeatureCollection', 'features': pts_out}, open(f'{DP}/draft_sam_{outn}.geojson', 'w')); json.dump({'type': 'FeatureCollection', 'features': pol_out}, open(f'{DP}/draft_sam_{outn}_polygons.geojson', 'w'))
print('written draft_sam_%s (%d buildings)' % (outn, len(pts_out)), 'time %.0fs' % (time.time() - t0))
