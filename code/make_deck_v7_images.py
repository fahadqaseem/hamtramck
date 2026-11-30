"""make_deck_v7_images.py - four detail pictures of the whole-map draft for the deck (deck_v6/img/detail_1..4.jpg): sharp-tile crops with outlines, centre points and numbers.
Four areas are chosen automatically, one in each part of the map, as the densest 200 x 112 mosaic-pixel area with good numbers. New files only."""
import os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; V = W + '/viewer_whole_v3'; OUT = H + '/deck_v6/img'
txt = open(V + '/data.js', encoding='utf-8').read().split('\n'); D = json.loads(next(l for l in txt if l.startswith('var DRAFT='))[len('var DRAFT='):].rstrip(';'))
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 26)
PURPLE, RED, GREEN, ORANGE = (122, 31, 162), (220, 30, 30), (46, 125, 50), (239, 108, 0)
R21 = H + '/sanborn_1949_1951_L21'; C0, R0 = 70577 * 2048, 96906 * 2048
def crop21(mx0, my0, mx1, my1):
    gx0, gy0, gx1, gy1 = int(C0 + mx0 * 8), int(R0 + my0 * 8), int(C0 + mx1 * 8), int(R0 + my1 * 8); img = np.full((gy1 - gy0, gx1 - gx0, 3), 255, np.uint8)
    for tr in range(gy0 // 256, (gy1 - 1) // 256 + 1):
        for tc in range(gx0 // 256, (gx1 - 1) // 256 + 1):
            for ext in ('png', 'jpg'):
                p = f'{R21}/r{tr // 8}_c{tc // 8}/r{tr}_c{tc}.{ext}'
                if os.path.exists(p):
                    try: a = np.asarray(Image.open(p).convert('RGBA'))
                    except Exception: break
                    a = np.where(a[..., 3:4] > 0, a[..., :3], 255); ty0, tx0 = tr * 256, tc * 256; y0, y1 = max(gy0, ty0), min(gy1, ty0 + 256); x0, x1 = max(gx0, tx0), min(gx1, tx0 + 256)
                    img[y0 - gy0:y1 - gy0, x0 - gx0:x1 - gx0] = a[y0 - ty0:y1 - ty0, x0 - tx0:x1 - tx0]; break
    return img
good = [b for b in D if b['n'] and b['cl'] in ('confident', 'likely')]; xs = [b['c'][0] for b in D]; ys = [b['c'][1] for b in D]
mx0, mx1, my0, my1 = min(xs), max(xs), min(ys), max(ys); cx, cy = (mx0 + mx1) / 2, (my0 + my1) / 2
quad = {'north': lambda b: b['c'][1] < my0 + (my1 - my0) * 0.28, 'west': lambda b: b['c'][0] < mx0 + (mx1 - mx0) * 0.35 and my0 + (my1 - my0) * 0.3 < b['c'][1] < my0 + (my1 - my0) * 0.7, 'centre': lambda b: abs(b['c'][0] - cx) < 700 and abs(b['c'][1] - cy) < 700, 'south': lambda b: b['c'][1] > my0 + (my1 - my0) * 0.72}
W_, H_ = 200, 112; picked = []
for k, f in quad.items():
    pts = [b for b in good if f(b)]; best = (0, None)
    for b in pts[::3]:
        x, y = b['c'][0] - 100, b['c'][1] - 56; n = sum(1 for q in pts if x <= q['c'][0] < x + W_ and y <= q['c'][1] < y + H_)
        if n > best[0] and all(math.hypot(x - px, y - py) > 250 for px, py in picked): best = (n, (x, y))
    x, y = best[1]; picked.append((x, y)); img = crop21(x, y, x + W_, y + H_); im = Image.fromarray(img).resize((960, 538), Image.LANCZOS); dr = ImageDraw.Draw(im); s = 960 / W_
    for b in D:
        bx, by = b['c']
        if not (x - 20 <= bx <= x + W_ + 20 and y - 20 <= by <= y + H_ + 20): continue
        if b['r']: dr.line([((p[0] - x) * s, (p[1] - y) * s) for p in b['r']], fill=PURPLE, width=3, joint='curve')
        px_, py_ = (bx - x) * s, (by - y) * s; dr.ellipse([px_ - 5, py_ - 5, px_ + 5, py_ + 5], fill=RED)
        if b['n'] and x <= bx <= x + W_ and y <= by <= y + H_:
            col = GREEN if b['cl'] in ('confident', 'likely') else ORANGE; t = b['n']; w = dr.textlength(t, font=FONT); dr.rectangle([px_ - w / 2 - 3, py_ - 38, px_ + w / 2 + 3, py_ - 4], fill=(255, 255, 255)); dr.text((px_ - w / 2, py_ - 40), t, fill=col, font=FONT)
    i = len(picked); im.save(f'{OUT}/detail_{i}.jpg', quality=90); print('detail', i, k, 'at', round(x), round(y), 'with', best[0], 'numbers')
