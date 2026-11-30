"""build_outputs.py - P6: write the final PC draft layer, the review list with crop pictures and the window previews.
Inputs (all in work/draft_pc): draft_numbers_N7_d20_c80_r0.geojson (SAM buildings + numbers read from the sheets), draft_numbers_vision.geojson (vision-model candidates),
draft_sam_S2_15_3000_k2_polygons.geojson (outlines), material_draft.json (colour-based material).
Outputs: draft_points.csv/.geojson, draft_polygons.geojson, review_lowest_confidence.csv, review_crops/*.jpg, preview_w1..w3.jpg
Hard rules kept: every row has source = "draft"; the hand-made 304 are not used here.
"""
import json, math, csv, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return (x - xmin) / res, (ymax - y) / res
base = json.load(open(DP + r'\draft_numbers_N7_d20_c80_r0.geojson'))['features']
vis = {f['properties']['id']: f['properties'] for f in json.load(open(DP + r'\draft_numbers_vision.geojson'))['features']}
pol = {f['properties']['id']: f for f in json.load(open(DP + r'\draft_sam_S2_15_3000_k2_polygons.geojson'))['features']}
mat = {int(k): v for k, v in json.load(open(DP + r'\material_draft.json')).items()}
rows = []; pts = []; pols = []
for f in base:
    p = dict(f['properties']); i = p['id']; num = p.get('address_number') or ''
    v = vis.get(i, {})
    cand = v.get('address_number') if v.get('source_number') == 'vision model' else ''
    m = mat.get(i, ['', ''])
    ncf = p.get('number_confidence', '') if num else ''
    row = {'id': i, 'lon': round(f['geometry']['coordinates'][0], 7), 'lat': round(f['geometry']['coordinates'][1], 7), 'address_number': num,
           'number_confidence': ncf, 'confidence': p['confidence'], 'check': bool(p.get('check', True)), 'repaired': bool(p.get('repaired', False)),
           'source': "draft", 'window': p['window'], 'address_text': p.get('address_text', ''), 'sheet': p.get('sheet', ''),
           'address_number_vision_candidate': cand or '', 'material_draft': m[0], 'material_confidence': m[1], 'area_m2': p['area_m2']}
    rows.append(row)
    props = dict(row)
    pts.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': props})
    if i in pol: pols.append({'type': 'Feature', 'geometry': pol[i]['geometry'], 'properties': props})
json.dump({'type': 'FeatureCollection', 'features': pts}, open(DP + r'\draft_points.geojson', 'w'))
json.dump({'type': 'FeatureCollection', 'features': pols}, open(DP + r'\draft_polygons.geojson', 'w'))
cols = list(rows[0].keys())
with open(DP + r'\draft_points.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)
print('draft_points:', len(rows), '| with a number read from the sheets:', sum(1 for r in rows if r['address_number']), '| vision candidates (extra, not in address_number):', sum(1 for r in rows if r['address_number_vision_candidate']), '| polygons:', len(pols))
# review list: lowest combined confidence = building confidence x (number confidence, or 0.6 if no number)
for r in rows: r['review_score'] = round(r['confidence'] * (r['number_confidence'] if r['address_number'] != '' else 0.6), 3)
rev = sorted(rows, key=lambda r: r['review_score'])[:200]
mos = np.asarray(Image.open(W + r'\mosaic_L18.png').convert('RGB')); os.makedirs(DP + r'\review_crops', exist_ok=True)
try: font = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 22)
except Exception: font = ImageFont.load_default()
with open(DP + r'\review_lowest_confidence.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['rank', 'id', 'review_score', 'confidence', 'address_number', 'number_confidence', 'check', 'window', 'crop_file'])
    for k, r in enumerate(rev, 1):
        cx, cy = to_px(r['lon'], r['lat']); x0, y0 = int(cx) - 70, int(cy) - 70
        crop = Image.fromarray(mos[max(0, y0):y0 + 140, max(0, x0):x0 + 140]).resize((420, 420), Image.LANCZOS); d = ImageDraw.Draw(crop)
        if r['id'] in pol:
            ring = [to_px(*c) for c in pol[r['id']]['geometry']['coordinates'][0]]; d.line([((x - max(0, x0)) * 3, (y - max(0, y0)) * 3) for x, y in ring], fill=(128, 0, 200), width=2)
        d.text((6, 4), f"#{r['id']}  {r['address_number'] or 'no number'}", fill=(200, 0, 0), font=font)
        fn = f'review_{k:03d}_id{r["id"]}.jpg'; crop.save(DP + f'\\review_crops\\{fn}', quality=88)
        w.writerow([k, r['id'], r['review_score'], r['confidence'], r['address_number'], r['number_confidence'], r['check'], r['window'], fn])
print('review list: 200 buildings, crops in review_crops')
# previews of each window: outlines (purple) and the numbers read
for wi in (1, 2, 3):
    g = json.load(open(W + f'\\w{wi}_georef.json')); ox, oy = g['pixel_offset_in_mosaic']
    img = Image.fromarray(mos[oy:oy + 1500, ox:ox + 2000]); d = ImageDraw.Draw(img)
    for r in rows:
        if r['window'] != f'w{wi}': continue
        if r['id'] in pol:
            ring = [to_px(*c) for c in pol[r['id']]['geometry']['coordinates'][0]]; d.line([(x - ox, y - oy) for x, y in ring], fill=(128, 0, 200), width=2)
        if r['address_number']:
            cx, cy = to_px(r['lon'], r['lat']); d.text((cx - ox - 14, cy - oy - 10), r['address_number'], fill=(220, 0, 0) if r['check'] else (0, 130, 0), font=font)
    img.save(DP + f'\\preview_w{wi}.jpg', quality=90)
print('previews: preview_w1.jpg preview_w2.jpg preview_w3.jpg (green number = confident, red = check)')
