"""Trunks of the tree ferns of New Zealand after birch.py: brown fibres, scars of old fronds in a spiral and a foot that spreads, instead of a smooth dark pipe. Changes the points of ponga_* in OUT/litter.pack and nothing else; a second run finds its mark and stops.

    BUILD_DIR=… OUT=public/assets/aotearoa python3 pipeline/tracks/ponga.py"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../lib"))
from pack import read_pack, write_pack
GRID = ((11, 26), (8, 9), (5, 4), (3, 2))          # sides and rings of the levels of detail, as birch.py makes them

f, t = os.path.join(os.environ["OUT"], "litter.pack"), os.path.join(os.environ["BUILD_DIR"], "ponga.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f, t], check=True); m, a = read_pack(t); vb, ib = np.array(a["vb"]).reshape(-1, 20).copy(), np.array(a["ib"]).astype(np.uint32)
for k, name in enumerate(("ponga_a", "ponga_b", "ponga_c")):
    v = m["variants"][name]; r = np.random.default_rng(40 + k); lo, size = np.array(v["lo"]), np.array(v["size"]); new = []
    if v.get("scars"): sys.exit(f"{name} has its scars already")
    for l, (sides, rings) in zip(v["lods"], GRID):
        n = sides * rings + rings; p = l["parts"][0]; first = int(ib[p["first"]:p["first"] + p["count"]].min()); ids = slice(first, first + n); w = vb[ids]; assert len(w) == n and int(ib[p["first"]:p["first"] + p["count"]].max()) == first + n - 1
        P = w[:, :8].copy().view(np.uint16)[:, :3] / 65535 * size + lo; i, j = np.divmod(np.arange(n), sides + 1); j = j % sides; axis = np.stack([P[:, c].reshape(rings, -1)[:, :-1].mean(1) for c in (0, 1)], 1)[i]; z = P[:, 2]
        scar = ((i + 2 * j) % 3 == 0) if rings > 5 else np.zeros(n, bool); dice = r.uniform(.8, 1.2, (rings, sides))[i, j]; wide = (1 + .75 * np.exp(-z / .45)) * np.where(scar, 1.14, .97) if rings > 5 else 1 + .75 * np.exp(-z / .45)
        P[:, :2] = axis + (P[:, :2] - axis) * np.reshape(wide, (-1, 1)); C = np.array([92, 82, 70]) * (np.where(scar, 1.45, .72) if rings > 5 else np.full(n, .95))[:, None] * dice[:, None]; w[:, 12:15] = np.clip(C, 0, 255).round().astype(np.uint8); new.append((ids, P, w))
    A = np.concatenate([q[1] for q in new]); lo, size = A.min(0) - .01, np.ptp(A, 0) + .02; v.update(lo=lo.tolist(), size=size.tolist(), scars=True, vary=dict(tint0=[1.0, 1.0, 1.0], tint1=[1.04, 1.0, .94], bright=[1.8, 2.4]))
    for ids, P, w in new: q = w[:, :8].copy().view(np.uint16); q[:, :3] = np.round(np.clip((P - lo) / size, 0, 1) * 65535); w[:, :8] = q.view(np.uint8); vb[ids] = w
write_pack(t, m, {**a, "vb": vb, "ib": a["ib"]}, dict(vb="vertex", ib="index")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, f], check=True)
