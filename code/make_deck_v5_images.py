"""make_deck_v5_images.py - pictures for the new deck, written to hamtramck/deck_v5/img (new folder; nothing else is changed).
  closeup_w1.jpg      window-1 close-up on the sharp tiles: outlines, centre points, numbers (green = confident or likely, orange = check)
  overview_map.jpg    whole map: building outlines coloured by number class
  levels_compare.jpg  the same spot at level 18, level 20 and level 21
  sample_sheet_1..4.jpg  100 random outlines outside the hand-made windows, 25 per sheet, numbered (for the hand check) and sample_ids.json
Data: work/viewer_whole_v3/data.js (outlines, numbers, classes in mosaic pixels), level-21 tiles in sanborn_1949_1951_L21, mosaic_L18.png.
"""
import os, json, math, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; V = W + '/viewer_whole_v3'; OUT = H + '/deck_v5/img'; os.makedirs(OUT, exist_ok=True)
txt = open(V + '/data.js', encoding='utf-8').read().split('\n'); get = lambda n: json.loads(next(l for l in txt if l.startswith('var ' + n + '='))[len('var ' + n + '='):].rstrip(';'))
D = get('DRAFT'); L20 = get('L20'); WINS = get('WINS')
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 30); FS = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 22); FB = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 24)
PURPLE, RED, GREEN, ORANGE = (122, 31, 162), (220, 30, 30), (46, 125, 50), (239, 108, 0)
R21 = H + '/sanborn_1949_1951_L21'; C0, R0 = 70577 * 2048, 96906 * 2048     # level-21 global pixel of the mosaic's top-left corner; one mosaic pixel = 8 level-21 pixels
def crop21(mx0, my0, mx1, my1):
    gx0, gy0, gx1, gy1 = int(C0 + mx0 * 8), int(R0 + my0 * 8), int(C0 + mx1 * 8), int(R0 + my1 * 8)
    img = np.full((gy1 - gy0, gx1 - gx0, 3), 255, np.uint8)
    for tr in range(gy0 // 256, (gy1 - 1) // 256 + 1):
        for tc in range(gx0 // 256, (gx1 - 1) // 256 + 1):
            for ext in ('png', 'jpg'):
                p = f'{R21}/r{tr // 8}_c{tc // 8}/r{tr}_c{tc}.{ext}'
                if os.path.exists(p):
                    try: a = np.asarray(Image.open(p).convert('RGBA'))
                    except Exception: break
                    a = np.where(a[..., 3:4] > 0, a[..., :3], 255)
                    ty0, tx0 = tr * 256, tc * 256; y0, y1 = max(gy0, ty0), min(gy1, ty0 + 256); x0, x1 = max(gx0, tx0), min(gx1, tx0 + 256)
                    img[y0 - gy0:y1 - gy0, x0 - gx0:x1 - gx0] = a[y0 - ty0:y1 - ty0, x0 - tx0:x1 - tx0]; break
    return img
def cls_colour(b): return None if not b['n'] else (GREEN if b['cl'] in ('confident', 'likely') else ORANGE)
def draw_layer(im, mx0, my0, scale, region, numbers=True, width=3):
    dr = ImageDraw.Draw(im); x0, y0, x1, y1 = region
    for b in D:
        cx, cy = b['c']
        if not (x0 - 20 <= cx <= x1 + 20 and y0 - 20 <= cy <= y1 + 20): continue
        if b['r']: dr.line([((p[0] - mx0) * scale, (p[1] - my0) * scale) for p in b['r']], fill=PURPLE, width=width, joint='curve')
        x, y = (cx - mx0) * scale, (cy - my0) * scale; dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=RED)
        col = cls_colour(b)
        if numbers and col and x0 <= cx <= x1 and y0 <= cy <= y1:
            t = b['n']; w = dr.textlength(t, font=FONT); tx, ty = x - w / 2, y - 40
            dr.rectangle([tx - 3, ty - 2, tx + w + 3, ty + 34], fill=(255, 255, 255)); dr.text((tx, ty), t, fill=col, font=FONT)
# ---- 1. window-1 close-up on the sharp tiles: pick the densest numbered 200 x 112 mosaic-pixel area
w1 = WINS[0]; best = (0, None)
for gx in range(w1['x'] + 100, w1['x'] + w1['w'] - 300, 40):
    for gy in range(w1['y'] + 100, w1['y'] + w1['h'] - 200, 40):
        n = sum(1 for b in D if b['n'] and gx <= b['c'][0] < gx + 200 and gy <= b['c'][1] < gy + 112 and b['cl'] in ('confident', 'likely'))
        if n > best[0]: best = (n, (gx, gy))
gx, gy = best[1]; print('close-up area', gx, gy, 'with', best[0], 'good numbers')
img = crop21(gx, gy, gx + 200, gy + 112); sc = 1280 / img.shape[1]; im = Image.fromarray(img).resize((1280, int(img.shape[0] * sc)), Image.LANCZOS)
draw_layer(im, gx, gy, 1280 / 200, (gx, gy, gx + 200, gy + 112)); im.save(OUT + '/closeup_w1.jpg', quality=90); json.dump({'x': gx, 'y': gy}, open(OUT + '/closeup_area.json', 'w'))
# ---- 2. overview of the whole map
mos = Image.open(W + '/mosaic_L18.png').convert('RGB'); MW, MH = mos.size; S = 0.16
base = mos.resize((int(MW * S), int(MH * S)), Image.LANCZOS); ov = Image.new('RGBA', base.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
for b in D:
    col = {'confident': GREEN, 'likely': GREEN, 'check': ORANGE}.get(b['cl'], PURPLE)
    if b['r']: dr.polygon([(p[0] * S, p[1] * S) for p in b['r']], fill=col + (200,))
Image.alpha_composite(base.convert('RGBA'), ov).convert('RGB').save(OUT + '/overview_map.jpg', quality=90); print('overview', base.size)
# ---- 3. same spot at level 18, level 20 and level 21: a 56 x 40 mosaic-pixel area inside the close-up
sx, sy = gx + 70, gy + 35; wpx, hpx = 56, 40
l18 = np.asarray(mos)[sy:sy + hpx, sx:sx + wpx]; im18 = Image.fromarray(l18).resize((420, 300), Image.BICUBIC)
L = L20['w1']; sp = L['span']; r20 = np.full((hpx * 4, wpx * 4, 3), 255, np.uint8)
for yy in range(int((sy - L['oy']) // sp), int((sy + hpx - L['oy']) // sp) + 1):
    for xx in range(int((sx - L['ox']) // sp), int((sx + wpx - L['ox']) // sp) + 1):
        key = f"{L['r0'] + yy}_{L['c0'] + xx}"
        if key not in L['files']: continue
        t = np.asarray(Image.open(f'{V}/tiles20/w1/{key}.jpg').convert('RGB')); tx0 = int(round((L['ox'] + xx * sp - sx) * 4)); ty0 = int(round((L['oy'] + yy * sp - sy) * 4))
        a0, b0 = max(0, tx0), max(0, ty0); a1, b1 = min(wpx * 4, tx0 + 256), min(hpx * 4, ty0 + 256)
        if a1 > a0 and b1 > b0: r20[b0:b1, a0:a1] = t[b0 - ty0:b1 - ty0, a0 - tx0:a1 - tx0]
im20 = Image.fromarray(r20).resize((420, 300), Image.LANCZOS); im21 = Image.fromarray(crop21(sx, sy, sx + wpx, sy + hpx)).resize((420, 300), Image.LANCZOS)
sheet = Image.new('RGB', (1280, 360), (255, 255, 255)); d2 = ImageDraw.Draw(sheet)
for i, (im_, cap) in enumerate([(im18, 'Level 18  (0.6 m per pixel)'), (im20, 'Level 20  (0.15 m per pixel)'), (im21, 'Level 21  (0.075 m per pixel)')]):
    sheet.paste(im_, (10 + i * 428, 54)); d2.text((10 + i * 428, 14), cap, fill=(30, 30, 40), font=FB)
sheet.save(OUT + '/levels_compare.jpg', quality=92)
# ---- 4. hand-check sample: 100 random outlines outside the three hand-made windows
rest = [b for b in D if b['w'] == 'rest' and b['r']]; random.seed(5); pick = random.sample(rest, 100); ids = []
for s in range(4):
    sh = Image.new('RGB', (1250, 1250), (255, 255, 255)); dd = ImageDraw.Draw(sh)
    for k in range(25):
        b = pick[s * 25 + k]; ids.append(b['id']); cx, cy = b['c']; x0, y0 = cx - 32, cy - 32
        im_ = Image.fromarray(crop21(x0, y0, x0 + 64, y0 + 64)).resize((250, 250), Image.LANCZOS); d3 = ImageDraw.Draw(im_)
        d3.line([((p[0] - x0) * 250 / 64, (p[1] - y0) * 250 / 64) for p in b['r']], fill=PURPLE, width=3); d3.ellipse([125 - 4, 125 - 4, 125 + 4, 125 + 4], fill=RED)
        d3.rectangle([0, 0, 52, 30], fill=(255, 255, 255)); d3.text((4, 2), str(s * 25 + k + 1), fill=(0, 0, 0), font=FS)
        sh.paste(im_, ((k % 5) * 250, (k // 5) * 250))
    sh.save(f'{OUT}/sample_sheet_{s + 1}.jpg', quality=92)
json.dump(ids, open(OUT + '/sample_ids.json', 'w')); print('sample sheets written', len(ids))
