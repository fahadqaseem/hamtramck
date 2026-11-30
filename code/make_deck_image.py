"""make_deck_image.py - draw a crop of window 1 with the draft outlines, centre points and numbers (green = fits its street, orange = check, grey = not in a row)."""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont
H = 'D:/Pycharm Projects/anthropology/hamtramck'; W = H + '/work'; DP = W + '/draft_pc'
name = sys.argv[1]; out = sys.argv[2]
mg = json.load(open(W + '/mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return ((x - xmin) / res, (ymax - y) / res)
OX, OY = 3300, 5300; X0, Y0, X1, Y1 = 600, 500, 1500, 1100; S = 2
im = Image.open(W + '/w1_plain.jpg').convert('RGB').crop((X0, Y0, X1, Y1)).resize(((X1 - X0) * S, (Y1 - Y0) * S), Image.LANCZOS); d = ImageDraw.Draw(im)
try: ft = ImageFont.truetype('arialbd.ttf', 20)
except Exception: ft = ImageFont.load_default()
pol = {f['properties']['id']: f for f in json.load(open(DP + '/draft_polygons.geojson'))['features']}
for f in json.load(open(DP + f'/draft_numbers_{name}.geojson'))['features']:
    p = f['properties']; i = p['id']; cx, cy = to_px(*f['geometry']['coordinates']); cx -= OX; cy -= OY
    if not (X0 <= cx < X1 and Y0 <= cy < Y1): continue
    if i in pol:
        ring = [((to_px(*c)[0] - OX - X0) * S, (to_px(*c)[1] - OY - Y0) * S) for c in pol[i]['geometry']['coordinates'][0]]; d.line(ring + [ring[0]], fill=(130, 40, 200), width=2)
    x, y = (cx - X0) * S, (cy - Y0) * S; d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(200, 30, 30))
    if p.get('address_number'):
        col = {'fits its street': (20, 140, 40), 'check': (230, 120, 0)}.get(p.get('street_fit'), (90, 90, 90)); t = str(p['address_number'])
        d.text((x + 5, y - 10), t, fill=(255, 255, 255), font=ft, stroke_width=3, stroke_fill=(255, 255, 255)); d.text((x + 5, y - 10), t, fill=col, font=ft)
im.save(out, quality=88); print('saved', out, im.size)
