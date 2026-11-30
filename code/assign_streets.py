"""assign_streets.py - street name for each draft building of one window, from the street labels printed on the sharp tiles.
usage: python assign_streets.py WINDOW(1-3) MAX_DIST_PX MIN_SPREAD_PX
1. take the text lines read on the window (ocr_text_window.py), keep letters-only lines whose direction fits the street directions
2. merge spelling variants (edit distance) into one name each
3. a name counts as a street only if its labels are spread along a straight line (not clustered inside one factory)
4. each street becomes a polyline through its labels (ends extended); each building gets the nearest street within MAX_DIST_PX
Writes work/draft_pc/draft_streets_w<N>.geojson (all draft buildings of that window: street_draft, street_confidence, street_check) and prints the street list.
Scoring against the hand-made street field is in score_streets.py. The hand-made buildings are not used here.
"""
import sys, json, re, math, collections
import numpy as np
H = r'D:\Pycharm Projects\anthropology\hamtramck'; W = H + r'\work'; DP = W + r'\draft_pc'
wi, MAXD, SPREAD = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
import glob
L = []
for fp in sorted(glob.glob(W + f'\\ocr_tiles\\w{wi}_L20_text*.json')): L += json.load(open(fp))['lines']      # normal reading + any reading with the picture turned (cross streets)
def clean(t):
    t = re.sub(r'[^A-Za-z ]', ' ', t).upper().strip(); t = re.sub(r'\b(AV|MV|AVE|ST|BV|BLVD)\b', '', t).strip()
    nospace = t.replace(' ', '')
    if re.fullmatch(r'[A-Z]{6,}(AV|MV)', nospace): t = nospace[:-2]
    return re.sub(r'\s+', ' ', t).strip()
def aligned(a): a = a % 180; return 140 <= a <= 168 or 52 <= a <= 76          # the two street directions on this mosaic (about -26 and +64 degrees)
def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[len(b)]
items = []
for l in L:
    if l['conf'] < 0.6 or l['h_px20'] < 14 or not aligned(l['angle']) or not re.fullmatch(r'[A-Za-z .\-]{3,}', l['text']): continue
    n = clean(l['text'])
    ok = (len(n) >= 4 and (' ' not in n or all(len(w) >= 3 for w in n.split()))) or (len(n) == 3 and l['h_px20'] >= 28 and l['conf'] >= 0.8)   # two-word names and short big-print names too
    if ok: items.append((n, l))
freq = collections.Counter(n for n, _ in items); clusters = []        # each: canonical, members
for n, _ in freq.most_common():
    thr = 1 if len(n) <= 5 else 2
    for c in clusters:
        if lev(n, c['name']) <= thr: c['variants'].add(n); break
    else: clusters.append({'name': n, 'variants': {n}})
for c in clusters: c['labels'] = [l for n, l in items if n in c['variants']]
streets = []
for c in clusters:
    P = np.array([[l['mx'], l['my']] for l in c['labels']])
    if len(P) < 3: continue
    ang = math.radians(np.median([(l['angle'] % 180) for l in c['labels']])); d = np.array([math.cos(ang), math.sin(ang)])
    t = P @ d; perp = P @ np.array([-d[1], d[0]]); spread = t.max() - t.min()
    if spread < SPREAD: continue                                       # clustered in one place: a factory word, not a street
    # robust perpendicular position: keep the labels near the median line (a street name can repeat on a parallel street, which we cannot tell apart yet)
    keep = np.abs(perp - np.median(perp)) <= 60
    if keep.sum() < 3 or (t[keep].max() - t[keep].min()) < SPREAD: continue
    order = np.argsort(t[keep]); Pk = P[keep][order]
    best = max((l for l in c['labels']), key=lambda l: (l['conf'], len(clean(l['text']))))      # spelling shown = the most confident reading, not just the most frequent
    streets.append({'name': clean(best['text']) if len(clean(best['text'])) >= 4 else c['name'], 'variants': sorted(c['variants']), 'n': int(keep.sum()), 'dir': d, 'pts': Pk, 'angle': round(math.degrees(ang), 1), 'spread': round(float(spread)),
                    'perp': float(np.median(perp))})
# second pass: merge fragments of the same street (similar spelling or one a prefix of the other, same line on the map)
merged = True
while merged:
    merged = False
    for i in range(len(streets)):
        for j in range(i + 1, len(streets)):
            a, b = streets[i], streets[j]
            same_line = abs(a['perp'] - b['perp']) <= 70 and abs(a['angle'] - b['angle']) <= 6
            sim = lev(a['name'], b['name']) <= 3 or any(x.startswith(y[:4]) or y.startswith(x[:4]) for x in a['variants'] for y in b['variants'] if len(x) >= 4 and len(y) >= 4)
            if same_line and sim:
                big, small = (a, b) if a['n'] >= b['n'] else (b, a); allpts = np.vstack([big['pts'], small['pts']]); t = allpts @ big['dir']
                big['pts'] = allpts[np.argsort(t)]; big['n'] += small['n']; big['variants'] = sorted(set(big['variants']) | set(small['variants'])); big['spread'] = round(float(t.max() - t.min()))
                streets.pop(streets.index(small)); merged = True; break
        if merged: break
print('streets found:', len(streets))
for s in sorted(streets, key=lambda s: -s['n']): print(f"  {s['name']:12s} labels {s['n']:2d} spread {s['spread']:5d} px angle {s['angle']:6.1f}  variants {','.join(s['variants'][:5])}")
def seg_dist(p, a, b):
    ab = b - a; L2 = float(ab @ ab)
    t = 0 if L2 == 0 else max(0, min(1, float((p - a) @ ab) / L2)); return float(np.linalg.norm(p - (a + t * ab)))
def street_dist(p, s):
    pts = s['pts']; ext = 250
    chain = [pts[0] - s['dir'] * ext] + list(pts) + [pts[-1] + s['dir'] * ext]
    return min(seg_dist(p, np.array(chain[i]), np.array(chain[i + 1])) for i in range(len(chain) - 1))
mg = json.load(open(W + r'\mosaic_georef.json')); res = mg['resolution_map_units_per_px']; xmin = mg['xmin_topleft']; ymax = mg['ymax_topleft']
def to_px(lon, lat):
    x = lon * 20037508.342789 / 180; y = math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137; return np.array([(x - xmin) / res, (ymax - y) / res])
pts = json.load(open(DP + r'\draft_numbers_C1_sheets_then_tiles_any.geojson'))['features']
out = []; n_assigned = 0
for f in pts:
    p = f['properties']
    if p['window'] != f'w{wi}': continue
    c = to_px(*f['geometry']['coordinates']); ds = sorted((street_dist(c, s), s['name']) for s in streets)
    st, conf, chk = '', '', True
    if ds and ds[0][0] <= MAXD:
        st = ds[0][1]; d1 = ds[0][0]; d2 = ds[1][0] if len(ds) > 1 else d1 + 100; margin = (d2 - d1) / (d2 + d1 + 1e-9); conf = round(margin, 2); chk = bool(margin < 0.25); n_assigned += 1
    q = dict(p); q.update({'street_draft': st, 'street_confidence': conf, 'street_check': chk}); out.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': q})
# cross-street guard: buildings on streets whose names we could not read were being given the nearest labelled street. Each labelled street has a range of
# house numbers (taken from the draft itself: confident numbers on buildings clearly next to its labels). A building whose read number is far outside the
# range of its assigned street is probably on another street, so its street is left blank and flagged instead of being wrong.
rng = {}
for f in out:
    p = f['properties']; a = p.get('address_number')
    if p['street_draft'] and a and str(a).isdigit() and (p.get('number_confidence') or 0) >= 0.9 and not p['street_check']: rng.setdefault(p['street_draft'], []).append(int(a))
rng = {k: (np.percentile(v, 5), np.percentile(v, 95)) for k, v in rng.items() if len(v) >= 5}
print('house-number range per street (5th-95th percentile):', {k: (int(a), int(b)) for k, (a, b) in rng.items()})
blanked = 0
for f in out:
    p = f['properties']; a = p.get('address_number')
    if p['street_draft'] in rng and a and str(a).isdigit():
        lo, hi = rng[p['street_draft']]
        if int(a) < lo - 150 or int(a) > hi + 150:
            p['street_note'] = 'number outside the range of ' + p['street_draft'] + ': probably another street'; p['street_draft'] = ''; p['street_confidence'] = ''; p['street_check'] = True; blanked += 1
print('street left blank by the number-range guard:', blanked)
json.dump({'type': 'FeatureCollection', 'features': out}, open(DP + f'\\draft_streets_w{wi}.geojson', 'w'))
print(f'window {wi}: {len(out)} buildings, {n_assigned} got a street (within {MAXD:.0f} px of a street line)')
