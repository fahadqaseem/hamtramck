"""combine_numbers2.py - fill gaps: take PRIMARY number where it has one, else SECONDARY (optionally only if read at least MINREAD times).
usage: python combine_numbers2.py NAME PRIMARY SECONDARY [MINREAD]    (names of draft_numbers_<X>.geojson files)  -> draft_numbers_NAME.geojson
Each filled building keeps the source in 'sheet' (copied from the secondary file) and is marked check when read only once. Hand-made buildings are not used."""
import sys, json
DP = r'D:\Pycharm Projects\anthropology\hamtramck\work\draft_pc'
name, a_n, b_n = sys.argv[1:4]; minread = int(sys.argv[4]) if len(sys.argv) > 4 else 1
A = json.load(open(f'{DP}\\draft_numbers_{a_n}.geojson'))['features']; B = json.load(open(f'{DP}\\draft_numbers_{b_n}.geojson'))['features']
n = 0
for a, b in zip(A, B):
    p = a['properties']; q = b['properties']
    assert p['id'] == q['id']
    if not p.get('address_number') and q.get('address_number') and q.get('read_times', 1) >= minread:
        p.update({'address_number': q['address_number'], 'address_text': q.get('address_text', ''), 'number_confidence': q['number_confidence'], 'check': q['check'] or q.get('read_times', 1) < 2,
                  'sheet': q['sheet'], 'read_times': q.get('read_times', 1)}); n += 1
json.dump({'type': 'FeatureCollection', 'features': A}, open(f'{DP}\\draft_numbers_{name}.geojson', 'w'))
print(name, 'filled from', b_n, ':', n)
