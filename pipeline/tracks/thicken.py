"""Closes the cover on the banks of a finished road: where the ground beside it is steep and no plant stands on it, more ferns of the kinds that grow there already. Everything else in scatter.pack stays as it is; trees keep their numbers, so that they lean as before.

    STAGE=motu DEM=… BUILD_DIR=… OUT=public/assets/aotearoa python3 pipeline/tracks/thicken.py        once, after settle.py
Settings of the road: THICK = dict(kind=class, reach=how far from the middle of the road, steep=least slope, gap=metres between plants)."""
import os, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree
from plants import BUILD, HERE, OUT, R, TAU
from pack import read_pack, write_pack
from settle import HIDDEN, VEG, frame, header

LOW = ("fern", "bracken", "berry", "bush", "brake", "ponga", "beech", "stump", "boulder", "log")          # what covers the ground or takes the place

if __name__ == "__main__":
    c = R.c.THICK; f, t = os.path.join(OUT, "scatter.pack"), os.path.join(BUILD, "thicken.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f, t], check=True); m, a = read_pack(t)
    W = np.array(a["inst"]).reshape(-1, 16).copy().view(np.uint32); SD = np.array(a["sd"]).reshape(-1, 2); V = {**header(VEG), **header(os.path.join(OUT, "litter.pack"))}; q = next(x for x in m["classes"] if x["name"] == c["kind"]); rng = np.random.default_rng(41)
    if q.get("thick"): sys.exit("done before")
    # places: a loose grid along the road, only where the road is the nearest one and the ground is steep
    s, d = (x.ravel() for x in np.meshgrid(np.arange(-90, R.L + 90, c["gap"]), np.arange(-c["reach"], c["reach"], c["gap"]), indexing="ij")); s, d = s + rng.uniform(-.45, .45, len(s)) * c["gap"], d + rng.uniform(-.45, .45, len(s)) * c["gap"]
    i = (s > 0) & (s < R.L); s, d = s[i], d[i]; h = R._i(s, R.HEAD); P = R.centre(s)[:, :2] + d[:, None] * np.c_[np.cos(h), -np.sin(h)]; s1, d1 = R.sd(P); ok = np.abs(d1 - d) < .3; s, d, P = s1[ok], d1[ok], P[ok]; o = np.abs(d) - R.edge(s, np.where(d < 0, -1, 1)); ok = (o > .9) & (o < c["reach"]); s, d, P, o = s[ok], d[ok], P[ok], o[ok]
    _, gx, gy, _ = frame(P, np.full(len(P), .8)); ok = np.hypot(gx, gy) > c["steep"]; s, d, P, o = s[ok], d[ok], P[ok], o[ok]
    k = np.concatenate([np.arange(x["first"], x["first"] + x["count"]) for x in m["classes"] if x["name"] in LOW]); k = k[(W[k, 3] >> 8 & 255) > 20]; there = W[k, :2].copy().view(np.float32).astype(float); size = (W[k, 3] >> 8 & 255) / 100 * np.array([V[n]["radius"] if n in V else .5 for n in m["variants"]])[W[k, 3] >> 24]; big = size > 1.6
    near = cKDTree(there[~big]).query(P)[0]; trunk = cKDTree(there[big]).query(P)[0]; ok = (near > .72 * c["gap"]) & (trunk > .45); s, d, P, o = s[ok], d[ok], P[ok], o[ok]; n = len(P)
    v = rng.choice([x for x in q["variants"] if V[m["variants"][x]]["height"] > .4], n); H = np.array([V[x]["height"] if x in V else .3 for x in m["variants"]])[v]; B = np.array([V[x]["radius"] if x in V else .5 for x in m["variants"]])[v]; scale = rng.uniform(.95, 1.85, n) * np.clip(.55 + .3 * o, 0, 1)
    fit = [np.array(x) for x in frame(P, np.maximum(B * scale * .6, .05))]
    for _ in range(5):
        i = np.flatnonzero(fit[3] > HIDDEN * H * scale)
        if not len(i): break
        scale[i] *= .78
        for x, y in zip(fit, frame(P[i], np.maximum(B[i] * scale[i] * .6, .05))): x[i] = y
    ok = (fit[3] < 1.3 * HIDDEN * H * scale) & (H * scale > .13); s, d, P, v, scale, H = s[ok], d[ok], P[ok], v[ok], scale[ok], H[ok]; z0, gx, gy, _ = (x[ok] for x in fit); n = len(P)
    turn = rng.integers(0, 256, n); C, S = np.cos(turn / 256 * TAU), np.sin(turn / 256 * TAU); ax, ay = C * gx + S * gy, -S * gx + C * gy; u = q["tilt"]; tilt = [np.clip(np.round(x / u) + 8, 0, 15).astype(np.uint32) for x in (np.arctan(np.clip(ay, -1.4, 1.4)), -np.arctan(np.clip(ax, -1.4, 1.4)))]
    new = np.zeros((n, 4), np.uint32); new[:, :3] = (np.round(np.c_[P, z0 - .10 * H * scale] * 1024) / 1024).astype(np.float32).view(np.uint32); new[:, 3] = v.astype(np.uint32) << 24 | tilt[1] << 20 | tilt[0] << 16 | np.clip(np.round(scale * 100), 2, 255).astype(np.uint32) << 8 | turn.astype(np.uint32); sd = np.c_[np.round(s * 20), np.round(d * 200)].astype(SD.dtype)
    # into the cells of the class (ten metres of the road each, the last number is the end); the classes behind it move up
    first, end = q["first"], q["first"] + q["count"]; cells, start = len(q["cell"]), np.array(q["cell"]); old = np.repeat(np.arange(cells), np.diff(np.r_[start, end]))
    mine = np.clip(np.floor(s / m["cellSize"]) - m["firstCell"], 0, cells - 1).astype(int); all_ = np.r_[old, mine]; order = np.argsort(all_, kind="stable"); W = np.r_[W[:first], np.r_[W[first:end], new][order], W[end:]]; SD = np.r_[SD[:first], np.r_[SD[first:end], sd][order], SD[end:]]
    q["count"] += n; q["cell"] = [int(x) for x in first + np.searchsorted(all_[order], np.arange(cells))]; q["thick"] = n
    for x in m["classes"]:
        if x["first"] >= end and x is not q: x["first"] += n; x["cell"] = [y + n for y in x["cell"]]
    print(f"{q['name']}: {n} more, now {q['count']}; within 40 m of road each way at most {np.convolve(np.bincount((s / 10).astype(int)), np.ones(8)).max():.0f} more"); write_pack(t, m, dict(inst=W.view(np.uint8).reshape(-1, 16), sd=SD), dict(inst="vertex", sd="vertex")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, f], check=True)
