"""block_repair.py - fix one-digit misreads using the order of house numbers along each side of a street.
usage: python block_repair.py BASE_NAME OUT_NAME [MAX_EDIT]
Buildings on one side of one street piece are sorted along the street. House numbers there rise (or fall) steadily and keep the same odd/even parity.
A number that falls outside the range set by its two neighbours is replaced by the value between them (same parity as the side) that differs from the reading by at most MAX_EDIT digits
(default 1); if no such value exists the reading is kept and marked "check". Street lines: OpenStreetMap (work/draft_pc/draft_streets_osm_w*.geojson give each building's street).
Reads work/draft_pc/draft_numbers_<BASE_NAME>.geojson, writes draft_numbers_<OUT_NAME>.geojson. The hand-made buildings are never used.
"""
import sys, json, math, re
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
base, outn = sys.argv[1], sys.argv[2]; MAXE = int(sys.argv[3]) if len(sys.argv) > 3 else 1
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
SUF = r'\b(AVENUE|AVE|STREET|ST|BOULEVARD|BLVD|COURT|CT|DRIVE|DR|ROAD|RD|PLACE|PL|WAY|EAST|WEST|NORTH|SOUTH|SERVICE|SVC)\b'
def norm(n): return re.sub(r'\s+', ' ', re.sub(SUF, '', re.sub(r'[^A-Za-z ]', ' ', n).upper())).strip()
KEEP = {'residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street', 'tertiary_link', 'secondary_link', 'primary_link'}
pieces = []   # (street_norm, piece_id, pts)
for w in json.load(open(H + r'\raw\osm_streets_hamtramck.json'))['elements']:
    t = w.get('tags', {})
    if t.get('highway') in KEEP and w.get('geometry'): pieces.append((norm(t['name']), w['id'], np.array([to_px(p['lon'], p['lat']) for p in w['geometry']])))
def locate(c, street):
    """nearest street piece of that name -> (piece_id, arc-length position, side)"""
    best = None
    for nm, pid, pts in pieces:
        if nm != street: continue
        acc = 0.0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]; ab = b - a; L = float(np.linalg.norm(ab)); u = max(0, min(1, float((c - a) @ ab) / max(L * L, 1e-9))); q = a + u * ab; d = float(np.linalg.norm(c - q))
            if best is None or d < best[0]: best = (d, pid, acc + u * L, 1 if (ab[0] * (c - q)[1] - ab[1] * (c - q)[0]) > 0 else -1)
            acc += L
    return None if best is None else best[1:]
street = {}
for n in (1, 2, 3):
    for f in json.load(open(DP + f'\\draft_streets_osm_w{n}.geojson'))['features']: street[f['properties']['id']] = norm(f['properties'].get('street_draft') or '')
feats = json.load(open(DP + f'\\draft_numbers_{base}.geojson'))['features']
groups = {}
for k, f in enumerate(feats):
    p = f['properties']; num = re.sub(r'\D', '', str(p.get('address_number') or ''))
    st = street.get(p['id'], '')
    if not num or not st or len(num) < 3: continue
    loc = locate(to_px(*f['geometry']['coordinates']), st)
    if loc is None or loc[1] is None: continue
    pid, t, side = loc; groups.setdefault((st, pid, side), []).append((t, k, int(num)))
def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        pr, d[0] = d[0], i
        for j, cb in enumerate(b, 1): pr, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, pr + (ca != cb))
    return d[len(b)]
changed = flagged = checked_groups = 0
for key, mem in groups.items():
    if len(mem) < 3: continue
    mem.sort(); nums = [m[2] for m in mem]; ts = [m[0] for m in mem]; checked_groups += 1
    # direction: do numbers rise or fall with the position along the street?
    sg = np.sign(np.corrcoef(ts, nums)[0, 1]) if len(set(nums)) > 1 else 1
    order = list(range(len(mem))) if sg >= 0 else list(range(len(mem) - 1, -1, -1))
    par = collections = None
    from collections import Counter
    par = Counter(n % 2 for n in nums).most_common(1)[0][0]
    for pos in range(1, len(order) - 1):
        i, a, b = order[pos], order[pos - 1], order[pos + 1]; prev, nxt, cur = nums[a], nums[b], nums[i]
        if prev > nxt: continue
        if prev - 2 <= cur <= nxt + 2: continue
        cands = [x for x in range(prev, nxt + 1) if x % 2 == par and lev(str(x), str(cur)) <= MAXE and x != cur]
        pr = feats[mem[i][1]]['properties']
        if len(cands) >= 1:
            new = min(cands, key=lambda x: (lev(str(x), str(cur)), abs(x - cur))); pr['address_number'] = str(new); pr['repaired'] = True; pr['check'] = True; pr['read_number_before_repair'] = str(cur); nums[i] = new; changed += 1
        else:
            pr['check'] = True; pr['block_order_note'] = f'number {cur} breaks the order between {prev} and {nxt}'; flagged += 1
json.dump({'type': 'FeatureCollection', 'features': feats}, open(DP + f'\\draft_numbers_{outn}.geojson', 'w'))
print(f'{base} -> {outn}: street sides checked {checked_groups} | numbers repaired {changed} | marked "check" only {flagged}')
