"""New bare birches (birch.py: skeleton, mesh) and heads of tree ferns (crowns) for a finished road: only their shapes in its litter.pack change, places, shadows and everything else stay.
    BUILD_DIR=scratch python rebare.py public/assets/monte/litter.pack [winter]        winter: grey bark of oaks and hornbeams, as in birch.make"""
import os, subprocess, sys, types
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../lib")); sys.modules["film"] = types.SimpleNamespace(STAGE=None)      # birch.py wants the folder of a road that is being made: here there is none
from birch import crowns, PONGA, HERE, skeleton, mesh, read_pack, write_pack, interleave, unorm, snorm, oct_encode
src, winter = sys.argv[1], "winter" in sys.argv[2:]; t = os.path.join(os.environ["BUILD_DIR"], "litter.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), src, t], check=True); M, A = read_pack(t); vb0, ib0 = A["vb"].reshape(-1, 20), A["ib"]; tone = (np.array([.62, .58, .54]), np.array([.95, .98, 1.0])) if winter else (np.ones(3), np.ones(3)); VB, IB, nv, ni = [], [], 0, 0; seeds = dict(birch_bare_a=1, birch_bare_b=2, birch_bare_c=5)
fern = "crown_a" in M["variants"]
for name, m in M["variants"].items():
    if name not in seeds:
        if fern and name.startswith("crown_"): continue
        if name.startswith("ponga_"): m["vary"] = PONGA
        for l in m.get("lods", []) if "of" not in m else []:
            for p in l["parts"]: u, j = np.unique(ib0[p["first"]:p["first"] + p["count"]], return_inverse=True); p["first"] = ni; VB.append(vb0[u]); IB.append((j.ravel() + nv).astype(np.uint32)); nv += len(u); ni += j.size
        continue
    h = m["height"]; sk = skeleton(seeds[name], h); L = [mesh(sk, h, l, seeds[name]) for l in range(4)]; P = np.concatenate([q[0] for l in L for q in l.values()]); lo, size = P.min(0) - .01, np.ptp(P, 0) + .02; bark = next(p for p in m["lods"][0]["parts"] if p["mat"] == "bark")
    for l, old in zip(L, m["lods"]):
        old["parts"], old["tris"] = [], 0
        for mat, (V, N, C, uv, F) in l.items():
            n = len(V); flex = np.clip(np.hypot(V[:, 0], V[:, 1]) / (.3 * h), 0, 1) * .6 * (V[:, 2] / h) if mat == "leaf" else 0 * V[:, 0]; VB.append(interleave(unorm(np.c_[(V - lo) / size, flex], 16), snorm(oct_encode(N), 8), np.stack([np.full(n, 215), np.full(n, 20 if mat == "leaf" else 0)], 1).astype(np.uint8), np.c_[C * tone[mat != "bark"], np.full(n, 200)].round().astype(np.uint8), uv.astype(np.float16))); IB.append((F + nv).astype(np.uint32).ravel()); nv += n; old["parts"].append({**(bark if mat == "bark" else {}), "mat": mat, "zlo": 0.0, "zhi": float(V[:, 2].max()), "first": ni, "count": int(F.size)}); ni += F.size; old["tris"] += len(F)
    m["lo"], m["size"] = lo.tolist(), size.tolist(); print(name, [l["tris"] for l in m["lods"]], "breadth", round(float(np.hypot(P[:, 0], P[:, 1]).max()), 2), "was", round(m["radius"], 2))
if fern: nv, ni = crowns(M["variants"], VB, IB, nv, ni)
write_pack(t, M, {**A, "vb": np.concatenate(VB), "ib": np.concatenate(IB)}, dict(vb="vertex", ib="index")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, src], check=True)
