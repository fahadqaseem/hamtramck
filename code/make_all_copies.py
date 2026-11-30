"""make_all_copies.py - writes detect_rules_all.py and sam_outlines_all.py (whole-map copies of detect_rules.py and sam_outlines.py). The originals are not changed."""
import io
BS = chr(92)
def lines(p): return io.open(p, encoding='utf-8', newline=None).read().split('\n')
# ---- colour rule
L = lines('detect_rules.py'); out = []; i = 0
while i < len(L):
    if L[i].startswith('for w in (1, 2, 3):'):
        out += ["WR = []", "for q in (1, 2, 3):",
                "    g = json.load(open(W + '" + BS + BS + "w' + str(q) + '_georef.json')); WR.append((q, g['pixel_offset_in_mosaic'][0], g['pixel_offset_in_mosaic'][1], g['size_px'][0], g['size_px'][1]))",
                "def wlabel(x, y):", "    for q, a, b, c, d in WR:", "        if a <= x < a + c and b <= y < b + d: return 'w' + str(q)", "    return 'rest'",
                "for w in (0,):", "    ox, oy = 0, 0; sh, sw = mos.shape[:2]"]
        i += 2; continue
    s = L[i].replace("'window': f'w{w}'", "'window': wlabel(ox + cx, oy + cy)").replace("draft_rules_{name}.geojson", "draft_rules_ALL_{name}.geojson")
    out.append(s); i += 1
io.open('detect_rules_all.py', 'w', encoding='utf-8', newline='\n').write('# whole-map copy of detect_rules.py (same rule, whole mosaic; window label w1-w3 inside the test windows, else rest)\n' + '\n'.join(out))
# ---- SAM
L = lines('sam_outlines.py'); out = []; i = 0
while i < len(L):
    if L[i].startswith('for w in (1, 2, 3):'):
        out += ["for w in (0,):", "    ox, oy = 0, 0; sh, sw = mos.shape[:2]", "    idx = list(range(len(rp)))"]; i += 3; continue
    s = L[i].replace("'window': f'w{w}', 'cands'", "'window': rw[i], 'cands'").replace('sam_cache.pkl', 'sam_cache_ALL.pkl')
    out.append(s); i += 1
io.open('sam_outlines_all.py', 'w', encoding='utf-8', newline='\n').write('# whole-map copy of sam_outlines.py (every rule point on the level-18 mosaic; cache sam_cache_ALL.pkl)\n' + '\n'.join(out))
print('written')
