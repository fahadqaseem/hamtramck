"""finalize_addresses.py - write the draft address layer: one point per building with house number, draft street and a combined draft address.
Numbers: sheets first, else sharp-tile readings (draft_numbers_C1_...). Streets: draft_streets_w<N>.geojson (windows done so far; others stay blank).
Outputs in work/draft_pc: draft_addresses.csv and draft_addresses.geojson. Every row: source = "draft", with check flags. The hand-made buildings are not used.
"""
import json, csv, os
DP = r'D:\Pycharm Projects\anthropology\hamtramck\work\draft_pc'
base = json.load(open(DP + r'\draft_points.geojson'))['features']
nums = {f['properties']['id']: f['properties'] for f in json.load(open(DP + r'\draft_numbers_V4c_classes.geojson'))['features']}
st = {}
for w in (1, 2, 3):
    p = DP + f'\\draft_streets_osm_w{w}.geojson'
    if not os.path.exists(p): p = DP + f'\\draft_streets_w{w}.geojson'
    if os.path.exists(p): st.update({f['properties']['id']: f['properties'] for f in json.load(open(p))['features']})
AS = {}
if os.path.exists(DP + r'\draft_aerial_support.csv'):
    for r_ in csv.DictReader(open(DP + r'\draft_aerial_support.csv')): AS[r_['id']] = r_['aerial_support_0to1']
rows, feats = [], []
for f in base:
    b = f['properties']; i = b['id']; n = nums.get(i, {}); s = st.get(i, {})
    num = n.get('address_number') or ''; street = (s.get('street_draft') or '').title()
    src = str(n.get('sheet', '') or ''); nsrc = '' if not num else ('sharp map picture' if src.startswith('L') else 'map sheet')
    addr = f'{num} {street}'.strip() if num and street else ''
    row = {'id': i, 'lon': f['geometry']['coordinates'][0], 'lat': f['geometry']['coordinates'][1], 'address_number': num, 'street_draft': street, 'address_draft': addr,
           'number_confidence': n.get('number_confidence', '') if num else '', 'number_source': nsrc, 'number_check': bool(n.get('check', True)) if num else '', 'street_fit': n.get('street_fit', '') if num else '', 'number_class': n.get('number_class', '') if num else '',
           'street_check': bool(s.get('street_check', True)) if street else '', 'street_note': s.get('street_note', ''), 'building_confidence': b['confidence'],
           'aerial_support_0to1': AS.get(str(i), ''), 'source': "draft", 'window': b['window']}
    rows.append(row); feats.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': row})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(DP + r'\draft_addresses.geojson', 'w'))
with open(DP + r'\draft_addresses.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f'{len(rows)} buildings | with a number {sum(1 for r in rows if r["address_number"])} | with a street {sum(1 for r in rows if r["street_draft"])} | full draft address {sum(1 for r in rows if r["address_draft"])}')



