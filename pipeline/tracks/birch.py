"""Bare birches for the winter, made from a few rules, next to the small things of the road in OUT/litter.pack (the plants of the film have leaves). make() returns height and radius of every variant that stands in the stage."""
import os, subprocess, sys
import numpy as np
from film import STAGE as OUT
from pack import write_pack, read_pack, oct_encode, snorm, unorm, interleave
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../photo")); import broad; ASSETS = os.path.join(HERE, "../../public/assets"); BUILD = os.environ["BUILD_DIR"]; unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def raw(name):
    t = os.path.join(BUILD, name.replace("/", "_"))
    if not os.path.exists(t) or os.path.getmtime(t) < os.path.getmtime(os.path.join(ASSETS, name)): subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), os.path.join(ASSETS, name), t], check=True)
    return read_pack(t)


def skeleton(seed, H):
    """Trunk, limbs, branches, twigs as (points, radii, order): the crown of a birch as broad.py grows it, and on its thin wood the twigs that carry the leaves in summer."""
    r = np.random.default_rng(seed); S = broad.SHAPES["birch"] | dict(base=.14, belly=.30, foot=.30, trunk=.0085, wants=700, kill=2.6, keep=.9, rough=.12, lean=.025, heaps=22, hollow=.2); R = .23 * H; P, Q = broad.grow(r, H, R, S)
    main = np.nonzero(Q < 0)[0].tolist() + [i for i in range(1, len(Q)) if Q[i] == i - 1 and P[i, 2] > P[i - 1, 2] and np.hypot(*(P[i, :2] - P[i - 1, :2])) < .3 * (P[i, 2] - P[i - 1, 2]) and i < .95 / S.get("step", .026)]; P[:, 2] += 1.05 * np.hypot(P[:, 0] - np.interp(P[:, 2], P[main, 2], P[main, 0]), P[:, 1] - np.interp(P[:, 2], P[main, 2], P[main, 1])); P = P * (1, 1, H * .97 / P[:, 2].max())      # limbs of a birch go up steeply
    W, load = broad.thick(P, Q, S["trunk"] * H, .0034, .80); out = []
    for c, p, w in broad.chains(P, Q, W, load): out.append((p, w, 0 if Q[c[0]] < 0 else 1 if w[min(1, len(w) - 1)] > .012 else 2))
    thin = np.nonzero((load <= 6) & (Q >= 0))[0]; n = 1900; i = r.choice(thin, n); a = unit(P[i] - P[Q[i]]); foot = P[Q[i]] + (P[i] - P[Q[i]]) * r.random((n, 1)); d = unit(a * 1.15 + r.normal(0, .38, (n, 3)) + (0, 0, .05)); l = .046 * H * r.uniform(.4, 1.3, n) ** 1.2; u = np.array([0, .5, 1])
    for k in range(n): out.append((foot[k] + (d[k] * u[:, None] + np.array([0, 0, -.45]) * (u ** 2)[:, None] + r.normal(0, .09, (3, 3)) * np.sin(np.pi * u * .75)[:, None]) * l[k], .0030 * (1 - .75 * u) + .0010, 3))
    return out


BARK, LIMB, TWIG = np.array([176, 176, 170]), np.array([104, 88, 78]), np.array([88, 58, 52])
def mesh(sk, H, lod, seed):
    """-> parts {mat: (V, N, colour, uv, F)}. Far levels have fewer and wider twigs, so that the crown keeps its density."""
    r = np.random.default_rng(seed + lod); keep = {0: 1, 1: .55, 2: .22, 3: .012}; wide = {0: 1, 1: 1.5, 2: 3.0, 3: 9.0}; parts = {}; P_ = lambda m: parts.setdefault(m, [[], [], [], [], [], 0])
    for P, R, o in sk:
        if o == 3 and r.random() > keep[lod] or o == 2 and lod > 1 and r.random() > (.7 if lod == 2 else .12): continue
        if o == 0: k, mat = (12, 7, 5, 3)[lod], "bark"
        elif o == 1 and lod < 2: k, mat = (5, 3)[lod], "leaf"
        else: k, mat = 0, "leaf"
        if lod == 3: P, R = (P[::4], R[::4]) if o == 0 else (P[[0, -1]], R[[0, -1]])
        elif lod and o: P = P[::2] if len(P) > 3 else P[[0, -1]]; R = R[::2] if len(R) > 3 else R[[0, -1]]
        m = len(P); d = unit(np.gradient(P, axis=0)); s = unit(np.cross(d, (0.13, .27, 1.0))); b = np.cross(s, d); q = P_(mat); n0 = q[5]; col = BARK if o == 0 else LIMB * (1 - .3 * (o - 1)) if o < 3 else TWIG; col = np.clip(col * r.uniform(.85, 1.15), 0, 255)
        if k:
            a = np.arange(k + 1) / k * 2 * np.pi; ring = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * b[:, None]; V = P[:, None] + ring * R[:, None, None]; N = ring; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; uv = np.stack(np.broadcast_arrays((a / (2 * np.pi))[None], (L / 1.2)[:, None]), -1); i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing="ij"); e = (i * (k + 1) + j).ravel() + n0; F = np.concatenate([np.stack([e, e + k + 2, e + 1], 1), np.stack([e, e + k + 1, e + k + 2], 1)])
            t = np.cross(V[0, 1] - V[0, 0], V[1, 0] - V[0, 0]) @ N[0, 0]; F = F if t < 0 else F[:, ::-1]; c = np.broadcast_to(col, (m, k + 1, 3)).copy()
            if o == 0: g = np.clip(V[..., 2:3] / (.10 * H), 0, 1); c = c * (.45 + .55 * g); c *= 1 - .45 * np.clip((V[..., 2:3] / H - .55) / .4, 0, 1)
            V, N, c, uv = (x.reshape(-1, x.shape[-1]) for x in (V, N, c, uv))
        else:
            w = np.maximum(R, .0022) * (wide[lod] if o > 1 or lod < 3 else 5.0); V = np.repeat(P, 2, 0); N = np.repeat(d, 2, 0); c = np.broadcast_to(col, (len(V), 3)); uv = np.c_[np.stack([-w, w], 1).ravel(), np.full(len(V), -1.0)];      # a line, not a ribbon: leaf_vertex turns it to the viewer and never makes it thinner than a pixel (uv: half its width, the normal: its direction)
            i = np.arange(m - 1) * 2 + n0; F = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)])
        for a, x in zip(q, (V, N, c, uv, F)): a.append(x)
        q[5] += len(V)
    return {m: [np.concatenate(x) for x in q[:5]] for m, q in parts.items()}


def crown(seed, lod):
    """The head of a tree fern, foot at 0: fronds all round that rise, arch over and hang at their tips, and under them a skirt of dead ones. The unit is that of the ferns of the film (a frond of .75), scaled two to three times when it is set. -> V, N, colour, uv, F"""
    r = np.random.default_rng(seed); live, dead, k, wide = ((17, 9, 6, 3), (14, 7, 4, 3), (11, 5, 3, 2), (8, 4, 2, 2))[lod]; out = [[] for _ in range(5)]; at = 0
    for j in range(live + dead):
        old = j >= live; a = 2 * np.pi * (j + r.uniform(-.3, .3)) / (dead if old else live) + old * .4; L = r.uniform(.34, .46) if old else r.uniform(.66, .84); e0, e1 = (r.uniform(-.5, -.2), r.uniform(-1.5, -1.35)) if old else (r.uniform(.55, 1.2), r.uniform(-.65, -.25)); t = np.linspace(0, 1, k + 1); e = e0 + (e1 - e0) * t ** .8; h = np.array([np.cos(a), np.sin(a), 0]); side = np.array([-np.sin(a), np.cos(a), 0]); step = np.cos(e)[:, None] * h + np.sin(e)[:, None] * [0, 0, 1]; p = np.r_[np.zeros((1, 3)), np.cumsum((step[1:] + step[:-1]) / 2 * L / k, 0)] + .035 * h; up = np.cross(step, side) ; up = up * np.sign(up[:1, 2:3] + 1e-9)
        x = np.linspace(-.5, .5, wide); V = (p[:, None] + side * (x[None, :, None] * L * 1.05) - up[:, None] * (np.abs(x)[None, :, None] * L * .22)).reshape(-1, 3); N = unit(up[:, None] + side * (x[None, :, None] * .7) + (0, 0, .3)).reshape(-1, 3); q = int(r.integers(2)); uv = np.stack(np.broadcast_arrays((q + .5 + x[None]) / 4, (8 - .004 - .992 * t[:, None]) / 10), -1).reshape(-1, 2); i, m = (g.ravel() for g in np.meshgrid(np.arange(k), np.arange(wide - 1), indexing="ij")); f = i * wide + m + at
        out[0].append(V); out[1].append(N); out[2].append(np.broadcast_to(np.array((150, 104, 62) if old else (156, 148, 62)) * r.uniform(.82, 1.14), V.shape)); out[3].append(uv); out[4].append(np.concatenate([np.stack([f, f + 1, f + wide + 1], 1), np.stack([f, f + wide + 1, f + wide], 1)])); at += len(V)
    return [np.concatenate(o) for o in out]


def crowns(variants, vb, ib, nv, ni):
    """crown_a and crown_c with shapes of their own instead of a fern from the ground, which is a funnel."""
    for name, seed in (("crown_a", 3), ("crown_c", 8)):
        m = variants[name]; L = [crown(seed, l) for l in range(4)]; P = np.concatenate([q[0] for q in L]); lo, size = P.min(0) - .01, np.ptp(P, 0) + .02; lods = []; m.pop("of", None)
        for (V, N, C, uv, F), until in zip(L, (12, 28, 60, 100000)):
            n = len(V); flex = np.clip(np.hypot(V[:, 0], V[:, 1]) / .75, 0, 1) * .5; vb.append(interleave(unorm(np.c_[(V - lo) / size, flex], 16), snorm(oct_encode(N), 8), np.c_[np.clip(120 + 130 * np.hypot(V[:, 0], V[:, 1]), 0, 230), np.full(n, 89)].round().astype(np.uint8), np.c_[np.clip(C, 0, 255), np.full(n, 140)].round().astype(np.uint8), uv.astype(np.float16))); ib.append((F + nv).astype(np.uint32).ravel()); nv += n; lods.append(dict(tris=len(F), until=until, parts=[dict(mat="card", zlo=round(float(V[:, 2].min()), 3), zhi=round(float(V[:, 2].max()), 3), first=ni, count=int(F.size))])); ni += F.size
        m.update(lo=lo.tolist(), size=size.tolist(), lods=lods, impostor=None, far=230); print(name, [l["tris"] for l in lods], size.round(2))
    return nv, ni


PONGA = dict(tint0=[1.0, 1.0, 1.0], tint1=[1.06, 1.0, .90], bright=[1.5, 1.9])           # the fibres on the trunk of a tree fern: brown, not a black pipe
DEAD = dict(bracken=(1.52, 1.07, .56), grass=(1.45, 1.20, .78))


def make(south=False, winter=False, maquis=False):
    vm, _ = raw("veg/veg.pack"); vm["variants"].update(raw("veg/trees.pack")[0]["variants"] if maquis else {}); lm, la = raw("stage/litter.pack"); vb, ib = [la["vb"].reshape(-1, 20)], [la["ib"].astype(np.uint32)]; nv, ni = len(vb[0]), len(ib[0]); bark = next(p for p in vm["variants"]["birch_a"]["lods"][0]["parts"] if p["mat"] == "bark"); H = {k: (v["height"], v["radius"]) for k, v in vm["variants"].items()}
    if south:
        import south as S; lm["variants"].update(S.aliases(vm["variants"], winter, maquis)); H.update({k: H[v["of"]] for k, v in lm["variants"].items() if "of" in v}); nv, ni = S.walls(vb, ib, nv, ni, lm["variants"], H, winter or maquis)
    # gorse and bramble at the edge of a British wood: heather and blueberry, larger and in other colours
    V_ = vm["variants"]
    for new, old, tint in () if south else [(f"gorse_{q}", f"heather_{q}", (.50, .86, .62)) for q in "abc"] + [(f"bramble_{q}", f"blueberry_{q}", (.92, 1.0, .85)) for q in "abc"] + [(f"brake_{q}", f"bracken_{q}", (.64, 1.08, .74)) for q in "abc"]:
        v = V_[old]; lm["variants"][new] = dict(of=old, kind=new[:-2], height=v["height"], radius=v["radius"], vary={k: [a * b for a, b in zip(x, tint)] if k != "bright" else x for k, x in v.get("vary", dict(tint0=[1.11, 1.01, .94], tint1=[.89, .99, 1.06], bright=[.82, 1.18])).items()}); H[new] = H[old]
    bare = next(p for p in vm["variants"]["pine_a"]["lods"][0]["parts"] if p["mat"] == "bark") if winter else bark; tone = (np.array([.62, .58, .54]), np.array([.95, .98, 1.0])) if winter else (np.ones(3), np.ones(3))          # oaks and hornbeams: rough grey bark
    for name, seed, h in () if south and not winter and maquis != "vinter" else (("birch_bare_a", 1, 10.5), ("birch_bare_b", 2, 8.2), ("birch_bare_c", 5, 12.6)):
        sk = skeleton(seed, h); L = [mesh(sk, h, l, seed) for l in range(4)]; A = np.concatenate([q[0] for l in L for q in l.values()]); lo, size = A.min(0) - .01, np.ptp(A, 0) + .02; lods = []
        for l, until in zip(L, (16, 42, 95, 100000)):
            parts, tris = [], 0
            for mat, (V, N, C, uv, F) in l.items():
                flex = np.clip(np.hypot(V[:, 0], V[:, 1]) / (.3 * h), 0, 1) * .6 * (V[:, 2] / h) if mat == "leaf" else 0 * V[:, 0]; n = len(V); vb.append(interleave(unorm(np.c_[(V - lo) / size, flex], 16), snorm(oct_encode(N), 8), np.stack([np.full(n, 215), np.full(n, 20 if mat == "leaf" else 0)], 1).astype(np.uint8), np.c_[C * tone[mat != "bark"], np.full(n, 200)].round().astype(np.uint8), uv.astype(np.float16))); ib.append((F + nv).astype(np.uint32).ravel()); nv += n
                parts.append({**(bare if mat == "bark" else {}), "mat": mat, "zlo": 0.0, "zhi": float(V[:, 2].max()), "first": ni, "count": int(F.size)}); ni += F.size; tris += len(F)
            lods.append(dict(tris=tris, until=until, parts=parts))
        rad = float(np.hypot(A[:, 0], A[:, 1]).max()); lm["variants"][name] = dict(kind="birch", height=float(h), radius=max(rad, h / 2), lo=lo.tolist(), size=size.tolist(), lods=lods, impostor=None, far=320); H[name] = (h, rad); print(name, [q["tris"] for q in lods])
    if maquis == "bush":                                                                      # trunks of tree ferns: 3 m of dark fibres, wider at the foot, with the stumps of old fronds
        for name, seed in (("ponga_a", 1), ("ponga_b", 2), ("ponga_c", 3)):
            r = np.random.default_rng(seed); bend = r.normal(0, .10, 2); lods, A = [], []
            for sides, rings, until in ((11, 26, 14), (8, 9, 36), (5, 4, 80), (3, 2, 100000)):
                z = np.linspace(0, 3.0, rings); a = np.arange(sides + 1) / sides * 2 * np.pi; rad = (.105 + .075 * np.exp(-z / .35) + .02 * z / 3)[:, None] * (1 + (.16 * r.random((rings, sides + 1)) if sides > 5 else .08)); rad[:, -1] = rad[:, 0]; V = np.stack([rad * np.cos(a) + (bend[0] * (z / 3) ** 2)[:, None], rad * np.sin(a) + (bend[1] * (z / 3) ** 2)[:, None], np.repeat(z[:, None], sides + 1, 1)], -1).reshape(-1, 3); N = np.stack(np.broadcast_arrays(np.cos(a), np.sin(a), .25 * r.uniform(-1, 1, (rings, sides + 1))), -1).reshape(-1, 3); N = unit(N); i, j = (x.ravel() for x in np.meshgrid(np.arange(rings - 1), np.arange(sides), indexing="ij")); q = i * (sides + 1) + j; F = np.concatenate([np.stack([q, q + 1, q + sides + 2], 1), np.stack([q, q + sides + 2, q + sides + 1], 1)]); C = np.array([74, 60, 47]) * r.uniform(.6, 1.25, (len(V), 1)); uv = np.stack(np.broadcast_arrays(a / (2 * np.pi), z[:, None] / 1.1), -1).reshape(-1, 2); lods.append((V, N, C, uv, F, until)); A.append(V)
            A = np.concatenate(A); lo, size = A.min(0) - .01, np.ptp(A, 0) + .02; L = []
            for V, N, C, uv, F, until in lods: n = len(V); vb.append(interleave(unorm(np.c_[(V - lo) / size, 0 * V[:, 0]], 16), snorm(oct_encode(N), 8), np.stack([np.full(n, 215), np.zeros(n)], 1).astype(np.uint8), np.c_[C, np.full(n, 200)].round().astype(np.uint8), uv.astype(np.float16))); ib.append((F + nv).astype(np.uint32).ravel()); nv += n; L.append(dict(tris=len(F), until=until, parts=[{**bark, "mat": "bark", "zlo": 0.0, "zhi": 3.0, "first": ni, "count": int(F.size)}])); ni += F.size
            lm["variants"][name] = dict(kind="ponga", vary=PONGA, height=3.0, radius=1.6, lo=lo.tolist(), size=size.tolist(), lods=L, impostor=None, far=200); H[name] = (3.0, .2)
    if maquis == "bush": nv, ni = crowns(lm["variants"], vb, ib, nv, ni)
    # what has died in the autumn: the plants of the film with other colours, bracken like rust and grass like straw
    va = raw("veg/veg.pack")[1]; src, idx = va["vb"].reshape(-1, 20), va["ib"]
    for old, v in [] if south else list(vm["variants"].items()):
        tone = next((c for k, c in DEAD.items() if old.startswith(k)), None)
        if tone is None: continue
        ids = np.unique(np.concatenate([idx[p["first"]:p["first"] + p["count"]] for l in v["lods"] for p in l["parts"]])); new = src[ids].copy(); rgb = new[:, 12:15].astype(float); new[:, 12:15] = np.clip((rgb @ (.3, .59, .11))[:, None] * np.array(tone), 0, 255).round(); vb.append(new); lods = []
        for l in v["lods"]:
            parts = []
            for p in l["parts"]: ib.append((np.searchsorted(ids, idx[p["first"]:p["first"] + p["count"]]) + nv).astype(np.uint32)); parts.append({**p, "first": ni}); ni += p["count"]
            lods.append({**l, "parts": parts})
        nv += len(ids); lm["variants"][old + "_dead"] = {**v, "lods": lods}; H[old + "_dead"] = (v["height"], v["radius"])
    t = f"{BUILD}/litter.raw"; write_pack(t, lm, dict(vb=np.concatenate(vb), ib=np.concatenate(ib)), dict(vb="vertex", ib="index")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, os.path.join(OUT, "litter.pack")], check=True); H.update({k: (v["height"], v["radius"]) for k, v in lm["variants"].items() if k not in H}); return H
