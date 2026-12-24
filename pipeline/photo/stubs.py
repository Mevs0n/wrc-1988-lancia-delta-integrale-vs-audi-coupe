"""Dead branches and stubs on the bare part of the trunks of spruces and pines: without them a trunk is a turned post. Changes spruce_* and pine_* in veg.pack and nothing else, so it can follow any change of the other plants.

    node pipeline/photo/unpack.mjs public/assets/veg/veg.pack WORK        python3 pipeline/photo/stubs.py WORK        node pipeline/lib/squeeze.mjs WORK/veg.raw public/assets/veg/veg.pack
Level 0 (up to 20 m) gets all of them, level 1 (up to 45 m) the longer ones and half of the stubs, a quarter thicker, or they are thinner than a pixel. A second run changes nothing."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from pack import write_pack, interleave, oct_encode, snorm, unorm
from trees import limb, tube
# from, up to (share of the height), how many of them on a tree, share of the long ones, metres of a long one
HOW = dict(pine=(.05, .56, 34, .30, (.35, 1.15)), spruce_deep=(.06, .62, 46, .50, (.35, 1.30)), spruce_edge=(.05, .25, 10, .3, (.3, .7)))
u8 = lambda a: np.clip(np.round(np.asarray(a, float) * 255), 0, 255).astype(np.uint8)


def trunk(vb, ib, m):
    """Middle and radius of the trunk by height, from the vertices of its bark close to the axis."""
    lo, size = np.array(m["lo"]), np.array(m["size"]); i = np.unique(np.concatenate([ib[p["first"]:p["first"] + p["count"]] for p in m["lods"][0]["parts"] if p["mat"] == "bark"])); v = lo + vb[i, :8].copy().view("<u2")[:, :3] / 65535 * size; z = np.round(v[:, 2], 1); at = np.unique(z); at = at[[(z == q).sum() >= 4 for q in at]]
    return at, np.array([v[z == q, :2].mean(0) for q in at]), np.array([np.median(np.linalg.norm(v[z == q, :2] - v[z == q, :2].mean(0), axis=1)) for q in at])


def main(work):
    M = json.load(open(f"{work}/meta.json")); vb = np.fromfile(f"{work}/vb.bin", np.uint8).reshape(-1, 20); ib = np.fromfile(f"{work}/ib.bin", np.uint32); V, I, nv, ni = [vb], [ib], len(vb), len(ib)
    for k, (name, m) in enumerate(M["variants"].items()):
        if m["kind"] not in HOW or m.get("stubs"): continue
        a, b, n, long_, span = HOW[m["kind"]]; r = np.random.default_rng(900 + k); H = m["height"]; at, mid, rad = trunk(vb, ib, m); lo, size = np.array(m["lo"]), np.array(m["size"]); bark = next(p for p in m["lods"][0]["parts"] if p["mat"] == "bark"); parts = [[], []]
        for i in range(n):
            z = H * (a + (b - a) * r.random() ** .7); c = np.array([np.interp(z, at, mid[:, 0]), np.interp(z, at, mid[:, 1]), z]); R = np.interp(z, at, rad); az = i * 2.4 + r.normal(0, .5); e = r.normal(-.05, .25); d = np.array([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)]); far = r.random() < long_; L = r.uniform(*span) if far else r.uniform(.08, .34); w = r.uniform(.012, .024) if far else r.uniform(.014, .032); second = far or i % 2 == 0
            for level in ((0, 1) if second else (0,)):
                q = np.random.default_rng(i); g_ = 1 + .25 * level; P, W = limb(q, c + d * R * .75, d, L, w * 1.5 * g_, w * (.35 if far else .8) * g_, -.18 if far else 0, (4, 3)[level] if far else 2, .10); parts[level].append(tube(P, W, (4, 3)[level], (1, 1, 1), (.5, .6)))
                if far and level == 0:
                    for s in (.45, .7): p = P[0] * (1 - s) + P[-1] * s; g = d + q.normal(0, .6, 3); parts[0].append(tube(*limb(q, p, g / np.linalg.norm(g), L * .38, w * .55, w * .2, -.1, 2), 3, (1, 1, 1), (.5, .6)))
        for level, t in enumerate(parts):
            at_, F, v, nr, uv = 0, [], [], [], []
            for q in t: F.append(q[4] + at_); at_ += len(q[0]); v.append(q[0]); nr.append(q[1]); uv.append(q[3])
            v, nr, uv, F = (np.concatenate(x) for x in (v, nr, uv, F)); x = np.clip((v - lo) / size, 0, 1); grey = np.where(v[:, 2:] < .3 * H, (.80, .78, .76), (.86, .78, .70))
            V.append(interleave(unorm(np.c_[x, 0 * x[:, 0]], 16), snorm(oct_encode(nr), 8), u8(np.c_[np.full(len(v), .62), np.full(len(v), 0 / 255)]), u8(np.c_[grey, np.full(len(v), .92)]), uv.astype("<f2"))); I.append((F + nv).astype(np.uint32).ravel()); nv += len(v)
            m["lods"][level]["parts"].append(dict(mat="bark", zlo=round(float(v[:, 2].min()), 3), zhi=round(float(v[:, 2].max()), 3), first=ni, count=int(F.size), tex=0)); ni += F.size; m["lods"][level]["tris"] += len(F)
        m["stubs"] = True; print(f"{name:16s} trunk {rad[0]:.2f} m, {[sum(len(q[4]) for q in t) for t in parts]} triangles")
    write_pack(f"{work}/veg.raw", M, dict(vb=np.concatenate(V), ib=np.concatenate(I)), dict(vb="vertex", ib="index"))


if __name__ == "__main__": main(sys.argv[1])
