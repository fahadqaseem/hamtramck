#!/usr/bin/env python3
"""score_draft.py - score a draft building layer against the hand-made 1949-1951 buildings.
Shared scoring, so different drafts are compared fairly. numpy only.
draft file: GeoJSON, lon/lat (EPSG:4326). Point features, or Polygon/MultiPolygon (the centroid is used).
optional properties: address_number (e.g. "2496"), confidence (0..1).
Only the area inside the given windows is scored (a draft exists only there).
Split: the mosaic is cut into 1000 x 1000 px blocks; a block is TUNE if (bx+by) is even, TEST if odd.
"""
import argparse, json, math
import numpy as np

R = 6378137.0
LAT0 = 42.39
GROUND = math.cos(math.radians(LAT0))          # map units -> ground metres
MATCH_M, ZONE_M = 5.0, 60.0

def merc(lon, lat):
    return lon * 20037508.342789 / 180.0, math.log(math.tan((90 + lat) * math.pi / 360.0)) * R

def ring_centroid(ring):
    o = ring[0].copy()                      # work relative to the first vertex: the raw map coordinates are ~1e7 and the shoelace sum loses precision
    ring = ring - o
    x, y = ring[:, 0], ring[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    a = cr.sum() / 2.0
    if abs(a) < 1e-9:
        return ring.mean(axis=0) + o, 0.0
    return np.array([((x + x1) * cr).sum() / (6 * a), ((y + y1) * cr).sum() / (6 * a)]) + o, abs(a)

def feat_centroid(geom):
    t = geom["type"]
    if t == "Point":
        return np.array(merc(*geom["coordinates"][:2]))
    parts = [geom["coordinates"]] if t == "Polygon" else geom["coordinates"]
    cs, ws = [], []
    for poly in parts:
        ring = np.array([merc(lo, la) for lo, la in poly[0]])
        c, a = ring_centroid(ring)
        cs.append(c); ws.append(max(a, 1e-6))
    ws = np.array(ws)
    return (np.array(cs) * ws[:, None]).sum(axis=0) / ws.sum()

def digits(v):
    s = "".join(ch for ch in str(v) if ch.isdigit())
    return str(int(s)) if s else None

def load(path, truth=False):
    gj = json.load(open(path))
    pts, props = [], []
    for f in gj["features"]:
        if not f.get("geometry"):
            continue
        pts.append(feat_centroid(f["geometry"])); props.append(f.get("properties") or {})
    return np.array(pts), props

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--truth", required=True); ap.add_argument("--draft", required=True)
    ap.add_argument("--mosaic", required=True); ap.add_argument("--windows", nargs="+", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    mg = json.load(open(a.mosaic)); res = mg["resolution_map_units_per_px"]
    mx0, my0 = mg["xmin_topleft"], mg["ymax_topleft"]
    wins = []
    for w in a.windows:
        g = json.load(open(w)); W, H = g["size_px"]
        x0, y0 = g["xmin_topleft"], g["ymax_topleft"]
        wins.append((x0 + 5 * res, x0 + (W - 5) * res, y0 - (H - 5) * res, y0 - 5 * res))
    def in_win(p):
        return any(w[0] <= p[0] <= w[1] and w[2] <= p[1] <= w[3] for w in wins)
    def split(p):
        bx, by = int((p[0] - mx0) / res // 1000), int((my0 - p[1]) / res // 1000)
        return "tune" if (bx + by) % 2 == 0 else "test"
    T, Tp = load(a.truth); D, Dp = load(a.draft)
    keep_t = [i for i in range(len(T)) if in_win(T[i])]
    keep_d = [i for i in range(len(D)) if in_win(D[i])]
    T, Tp = T[keep_t], [Tp[i] for i in keep_t]; D, Dp = D[keep_d], [Dp[i] for i in keep_d]
    tnums = []
    for p in Tp:
        s = {digits(p.get(k)) for k in ("house_num", "house_num2", "house_num3", "house_num4", "house_num5", "house_num6")}
        tnums.append({x for x in s if x})
    pairs = []
    if len(D) and len(T):
        dist = np.hypot(T[:, None, 0] - D[None, :, 0], T[:, None, 1] - D[None, :, 1]) * GROUND
        ti, di = np.where(dist <= MATCH_M)
        order = np.argsort(dist[ti, di])
        usedT, usedD = set(), set()
        for k in order:
            t, d = ti[k], di[k]
            if t in usedT or d in usedD:
                continue
            usedT.add(t); usedD.add(d); pairs.append((t, d, dist[t, d]))
    matched_t = {t: (d, m) for t, d, m in pairs}; matched_d = {d for _, d, _ in pairs}
    zone_d = set()
    if len(D) and len(T):
        dz = np.hypot(D[:, None, 0] - T[None, :, 0], D[:, None, 1] - T[None, :, 1]) * GROUND
        zone_d = set(np.where(dz.min(axis=1) <= ZONE_M)[0])
    out = {}
    for name in ("tune", "test", "all"):
        ts = [i for i in range(len(T)) if name == "all" or split(T[i]) == name]
        ds = [i for i in range(len(D)) if name == "all" or split(D[i]) == name]
        found = [i for i in ts if i in matched_t]
        errs = [matched_t[i][1] for i in found]
        zd = [i for i in ds if i in zone_d]
        zm = [i for i in zd if i in matched_d]
        with_num = [i for i in found if str(Dp[matched_t[i][0]].get("address_number") or "").strip()]
        right = [i for i in with_num if digits(Dp[matched_t[i][0]].get("address_number")) in tnums[i]]
        out[name] = {
            "hand_made_buildings": len(ts), "found_within_5m": len(found),
            "recall": round(len(found) / len(ts), 3) if ts else None,
            "median_error_m": round(float(np.median(errs)), 2) if errs else None,
            "draft_points": len(ds), "draft_in_60m_zone": len(zd),
            "zone_precision_lower_bound": round(len(zm) / len(zd), 3) if zd else None,
            "found_with_a_number": len(with_num), "number_coverage": round(len(with_num) / len(found), 3) if found else None,
            "number_correct": len(right), "number_accuracy_when_given": round(len(right) / len(with_num), 3) if with_num else None,
            "number_correct_of_all_hand_made": round(len(right) / len(ts), 3) if ts else None,
        }
    for k, v in out.items():
        print(f"[{k}] " + " | ".join(f"{a_}={b_}" for a_, b_ in v.items()))
    print("note: zone precision is a LOWER bound, because the hand-made set is incomplete even inside the zone.")
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()
