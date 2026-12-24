"""Trees of the south for the rallies that are driven far from Norway: umbrella pine, olive, umbrella thorn, a tree of the rain forest. Made from a few rules; the leaves are the photographed twigs of twigs.py (last two rows of the page).

    python pipeline/photo/trees.py TWIGS WORK      -> WORK/trees.raw, then node pipeline/lib/squeeze.mjs WORK/trees.raw public/assets/veg/trees.pack
The game puts them in the place of the spruces and pines (src/render/scatter.ts: STAND_INS). From 80 m on they are pictures (WORK/south_base.avif, south_nrm.avif, south_ao.avif -> public/assets/veg), made by shoot like those of veg.pack: it needs bark.bin, which cards.py writes into WORK."""
import os, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
from cards import Cell, GRID, ROWS, FOOT, unit, srgb, lin
from pack import write_pack, interleave, oct_encode, snorm, unorm

UP = np.array([0, 0, 1.0]); UNTIL = (16, 36, 80); SHARE = (1, .60, .34); FINE = (1, .55, .22); PAGE = 2048          # metres up to which a level is drawn; share of the cards, the others are larger instead (FINE: trees with many small cards near by)


def tube(P, R, sides, factor, uvs):
    """A piece of trunk or limb. factor: colour of the vertices, a factor to the picture of the bark. uvs: metres of one picture around and along."""
    d = unit(np.gradient(P, axis=0)); s = unit(np.cross(d, (.13, .27, .05) if abs(d[0, 2]) > .8 else UP)); b = np.cross(s, d); a = np.arange(sides + 1) / sides * 2 * np.pi; ring = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * b[:, None]; V = P[:, None] + ring * R[:, None, None]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    uv = np.stack(np.broadcast_arrays(a[None] * max(R[0], .05) / uvs[0], L[:, None] / uvs[1]), -1); i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); e = (i * (sides + 1) + j).ravel(); F = np.concatenate([np.stack([e, e + sides + 2, e + 1], 1), np.stack([e, e + sides + 1, e + sides + 2], 1)]); t = np.cross(V[0, 1] - V[0, 0], V[1, 0] - V[0, 0]) @ ring[0, 0]; F = F if t < 0 else F[:, ::-1]
    return V.reshape(-1, 3), ring.reshape(-1, 3), np.repeat(np.array(factor)[None], V.shape[0] * V.shape[1], 0), uv.reshape(-1, 2), F


def limb(r, p, d, length, r0, r1, rise, n=6, rough=.05):
    """A bent branch: from p in the direction d, `rise` bends it upwards (or down)."""
    t = np.linspace(0, 1, n)[:, None]; w = np.cumsum(r.normal(0, rough, (n, 3)), 0) * length / n ** .5; w[0] = 0; return p + (d * t + UP * rise * t ** 2) * length + w, (r0 + (r1 - r0) * t[:, 0] ** .8)


def umbrella_pine(r, H):
    lean = r.normal(0, .055, 2) * H; wind = r.uniform(.008, .024) * H; t = np.linspace(0, 1, 9); T = np.c_[lean[0] * t ** 2 + wind * np.sin(4 * t + r.uniform(0, 6)), lean[1] * t ** 2 + wind * np.sin(3 * t + r.uniform(0, 6)), .78 * H * t]; T[0] *= (0, 0, 1); T[:, :2] -= T[0, :2]; W = [(T, .0165 * H * (1 - .55 * t) + .03 * np.exp(-t * 14), 0)]; top = T[-1]; R, C, D = r.uniform(.27, .43) * H, [], []
    for i in range(11): a = i * 2.4 + r.normal(0, .2); e = r.uniform(.45, 1.1); q = T[-1 - (i % 3)] + (0, 0, 0); P, w = limb(r, q, np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e) * .8]), R * r.uniform(.6, .95), .0075 * H, .015, .16); P[:, 2] = q[2] + (P[:, 2] - q[2]) * (top[2] + .075 * H - q[2]) / max(P[-1, 2] - q[2], .1); W.append((P, w, 1))
    n = 1600; a, u = r.uniform(0, 2 * np.pi, n), np.sqrt(r.random(n)); lump = 1 + .13 * np.sin(5 * a + r.uniform(0, 6)) + .06 * np.sin(9 * a); z = np.sqrt(np.maximum(1 - u ** 2, 0)); C = np.c_[top[0] + R * u * lump * np.cos(a), top[1] + R * u * lump * np.sin(a), top[2] + .055 * H + .165 * H * z - r.random(n) ** 2 * .075 * H]; D = unit(np.c_[np.cos(a) * u, np.sin(a) * u, .55 + .5 * z] + r.normal(0, .35, (n, 3)))
    return W, C, D, .56 * np.ones(n), np.clip(.42 + .55 * (C[:, 2] - top[2]) / (.19 * H), .25, .95)


def olive(r, H):
    W, tips = [], []; foot = np.linspace(0, 1, 5); T = np.c_[.05 * H * np.sin(3 * foot + r.uniform(0, 6)), .05 * H * np.sin(2 * foot + r.uniform(0, 6)), .25 * H * foot]; T[:, :2] -= T[0, :2]; W.append((T, .052 * H * (1 - .30 * foot) + .03 * H * np.exp(-foot * 7), 0))
    for i in range(4):
        a = i * 1.6 + r.normal(0, .3); e = r.uniform(.75, 1.15); P, w = limb(r, T[-1], np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]), H * r.uniform(.34, .46), .027 * H, .010 * H, .05, 6, .10); W.append((P, w, 1))
        for k in range(5): b = a + r.normal(0, .9); f = r.uniform(.2, .9); Q, w = limb(r, P[r.integers(2, 6)], np.array([np.cos(b) * np.cos(f), np.sin(b) * np.cos(f), np.sin(f)]), H * r.uniform(.18, .30), .009 * H, .004, 0); W.append((Q, w, 2)); tips.append(Q[-1])
    tips = np.array(tips); n = 680; k = r.integers(len(tips), size=n); off = unit(r.normal(0, 1, (n, 3))) * r.random((n, 1)) ** .4 * .155 * H * (1.1, 1.1, .85); C = tips[k] + off; mid = np.array([*tips[:, :2].mean(0), .55 * H]); D = unit(unit(C - mid) + .5 * unit(off) + r.normal(0, .35, (n, 3))); far = np.linalg.norm((C - mid) / (.44 * H, .44 * H, .40 * H), axis=1); return W, C, D, .52 * np.ones(n), np.clip(.15 + .75 * far, .22, .95) * np.clip(.55 + .6 * (C[:, 2] / H), .5, 1)


def umbrella_thorn(r, H):
    W, C, D, V = [], [], [], []; t = np.linspace(0, 1, 5); T = np.c_[.05 * H * t ** 2 * r.normal(0, 1), .05 * H * t ** 2 * r.normal(0, 1), r.uniform(.17, .36) * H * t]; W.append((T, .026 * H * (1 - .3 * t) + .012 * H * np.exp(-t * 8), 0)); m = int(r.integers(3, 7)); wide = r.uniform(.85, 1.25)
    for i in range(m):
        a = i * 2 * np.pi / m + r.normal(0, .25); e = r.uniform(.62, 1.15); P, w = limb(r, T[-1 - (i % 2)], np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]), H * wide * r.uniform(.48, .66), .0135 * H, .005 * H, -.06, 7, .05); P[:, 2] *= (.93 + .05 * r.random()) * H / P[-1, 2] * np.linspace(0, 1, 7) + (1 - np.linspace(0, 1, 7)); W.append((P, w, 1))
        for k in range(9):                                                                # flat layers of leaves on thin branches that spread like the ribs of an umbrella
            b = a + r.normal(0, .75); Q, w = limb(r, P[4 + k % 3], np.array([np.cos(b), np.sin(b), .10]), H * r.uniform(.14, .32), .0045 * H, .004, .0); W.append((Q, w, 2)); n = 150; u, g = .165 * H * np.sqrt(r.random(n)), r.uniform(0, 2 * np.pi, n); c = np.c_[Q[-1, 0] + u * np.cos(g), Q[-1, 1] + u * np.sin(g), Q[-1, 2] + .012 * H - .10 * u ** 2 / H + r.normal(0, .019 * H, n)]; C.append(c); D.append(unit(np.c_[np.cos(g), np.sin(g), .10 + 0 * g] + r.normal(0, .30, (n, 3)) * (1, 1, .5))); V.append(np.clip(.70 + r.normal(0, .12, n), .4, .95))
    C, D, V = (np.concatenate(q) for q in (C, D, V)); return W, C, D, .29 * np.ones(len(C)), V


def forest_giant(r, H):
    W, tips = [], []; t = np.linspace(0, 1, 9); T = np.c_[.02 * H * np.sin(3 * t), .02 * H * np.sin(4 * t + 1) - .02 * H * np.sin(1), .72 * H * t]; W.append((T, .0115 * H * (1 - .5 * t) + .012 * H * np.exp(-t * 22), 0))
    for i in range(13): a = i * 2.4 + r.normal(0, .3); k = 4 + i % 5; e = r.uniform(.35, 1.0); P, w = limb(r, T[k], np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]), H * r.uniform(.20, .33), .0075 * H, .02, .08); W.append((P, w, 1)); tips += [P[-1], P[3]]
    tips = np.array(tips); n = 2300; k = r.integers(len(tips), size=n); off = unit(r.normal(0, 1, (n, 3))) * r.random((n, 1)) ** .4 * .130 * H * (1.2, 1.2, .8); C = tips[k] + off; mid = np.array([0, 0, .62 * H]); D = unit(unit(C - mid) * .8 + unit(off) + r.normal(0, .3, (n, 3))); far = np.linalg.norm((C - mid) / (.36 * H, .36 * H, .36 * H), axis=1); return W, C, D, .64 * np.ones(n), np.clip(.30 + .60 * far, .30, .95) * np.clip(.35 + .75 * C[:, 2] / H, .4, 1)


# cells of the page; bark: layer (bark.py: 2 grey with lichen, 4 plates of a pine), tile, factor (sRGB, so .9 darkens by a fifth); colour of the leaves (linear), how much light goes through them; how flat the cards lie; height and seeds of the variants
KINDS = dict(pinea=(umbrella_pine, (12, 13, 38, 39), (4, (2.0, 2.4), (.93, .89, .85)), (.047, .055, .024), .16, .25, ((11.5, 3), (9.2, 8), (13.0, 14), (10.2, 6), (12.4, 22))),
             olive=(olive, (34, 35), (4, (1.3, 1.6), (.90, .95, .97)), (.120, .134, .084), .22, .15, ((4.9, 2), (4.2, 9), (5.6, 21), (3.6, 5), (5.2, 13))),
             acacia=(umbrella_thorn, (32, 33), (4, (1.4, 1.6), (.86, .84, .80)), (.074, .086, .034), .32, .55, ((6.4, 5), (5.2, 12), (7.4, 17), (6.9, 8), (4.6, 26))),
             jungle=(forest_giant, (36, 37), (2, (1.4, 1.8), (.92, .91, .88)), (.062, .083, .030), .40, .30, ((16.5, 4), (13.5, 11), (19.0, 23), (15.0, 7), (20.5, 31))))


def leaves(r, cells, use, C, D, S, V, level, lie, colour, trans, mid, fine):
    """Cards at the places C along the directions D."""
    n = len(C); k = max(6, int(n * (FINE if fine else SHARE)[level])); s = np.sort(r.permutation(n)[:k]); C, D, V = C[s], D[s], V[s]; L = S[s] * (n / k) ** .5 * r.uniform(.85, 1.15, k); steps = (2 if fine else 4, 2, 1, 1)[level]; up = unit(UP * (lie + .12) + r.normal(0, .55 * (1 - .7 * lie), (k, 3)) + .25 * D); m = unit(up - D * (up * D).sum(1, keepdims=True)); b = np.cross(D, m); fold, pick, flip = r.uniform(.12, .40, k), r.integers(len(use), size=k), r.integers(0, 2, k) * 2 - 1; tone = r.uniform(.72, 1.25, (k, 1)) * (1 + r.normal(0, .06, (k, 3))); out = []; at = 0
    for q, i in enumerate(use):
        w = np.nonzero(pick == q)[0]
        if not len(w): continue
        v, lo, hi = cells[i].edge[steps]; three = level == 0; uv = np.array([[x, y] for y, l, h in zip(v, lo, hi) for x in ((l, .5, h) if three else (l, h))]); c = 3 if three else 2; f = np.array([t for j in range(steps) for e in range(c - 1) for t in ((c * j + e, c * j + e + 1, c * j + e + c + 1), (c * j + e, c * j + e + c + 1, c * j + e + c))]); x, y = (uv[:, 0] - .5)[None, :, None] * flip[w][:, None, None], (uv[:, 1] - FOOT)[None, :, None]; g = lambda A: A[w][:, None]; pos = g(C) + g(L[:, None]) * (g(D) * y + g(b) * x + g(m) * (np.abs(x) * fold[w][:, None, None] - .12 * (y + FOOT) ** 2)); nv = len(uv); rep = lambda A: np.repeat(A[w], nv, 0)
        out.append((pos.reshape(-1, 3), rep(unit(unit(C - mid) + .5 * UP)), rep(np.c_[V, np.full(k, trans)]), rep(np.array(colour) * tone), np.tile(np.c_[(i % GRID + uv[:, 0]) / GRID, (i // GRID + 1 - uv[:, 1]) / ROWS], (len(w), 1)), (f[None] + at + np.arange(len(w))[:, None, None] * nv).reshape(-1, 3))); at += len(w) * nv
    return [np.concatenate(q) for q in zip(*out)]


def sheet(D, need, work):
    """shoot reads a page of 4 x 4 twigs, linear colour * 2.5, coverage and normal at half size: here the ones that these trees use."""
    n = D["base"].shape[1] // GRID; cut = lambda a: np.concatenate([np.concatenate([a[i // GRID * n:(i // GRID + 1) * n, i % GRID * n:(i % GRID + 1) * n] / 255.0 if i >= 0 else np.zeros((n, n, a.shape[2])) for i in row], 1) for row in np.reshape(list(need) + [-1] * (16 - len(need)), (4, 4))])
    half = lambda a: a.reshape(len(a) // 2, 2, len(a) // 2, 2, -1).mean((1, 3)); base, nrm = cut(D["base"]), cut(D["nrm"]); al = np.maximum(half(base[..., 3:]), 1e-4); np.dstack([half(lin(base[..., :3]) * 2.5 * base[..., 3:]) / al, half(base[..., 3:]), half((nrm[..., :2] * 2 - 1) * base[..., 3:]) / al, half(nrm[..., 2:] * base[..., 3:]) / al]).astype("<f4").tofile(os.path.join(work, "sheet.bin"))


def corners(need, m, v, nr, light, c, uv, rough, F):
    """The triangles of one part as shoot.cpp reads them."""
    f, n = F.ravel(), F.size; leaf = m["mat"] == "card"; t = m.get("tex", 0)
    q = uv[f].astype(float)
    if leaf: q *= (GRID, ROWS); mid = np.floor(q.reshape(-1, 3, 2).mean(1)); at = np.searchsorted(need, mid[:, 1] * GRID + mid[:, 0]); q = (q - np.repeat(mid, 3, 0) + np.repeat(np.c_[at % 4, at // 4], 3, 0)) / 4
    return np.c_[v[f], nr[f], lin(np.clip(c[f], 0, 1)), light[f, 0], light[f, 1] if leaf else np.zeros(n), rough[f], q, np.full(n, 100 if leaf else t & 7), np.full(n, 0 if leaf else (t >> 3) / 31)]


def firm(a, through):
    """How much of a pixel of a far picture is covered. A limb thinner than a pixel becomes a string of beads there and noise eats it: wood (no light goes through) is drawn a little wider, with soft edges."""
    return np.maximum(a, np.clip(gaussian_filter(np.where(through < .05, a, 0), .62) * 2.1, 0, 1))


def pictures(work, shots):
    """Eight views of each tree on one page. As many pixels per metre as fit, small trees get more: the thin limbs of an acacia fall to pieces first."""
    def place(ppm):
        x = y = row = 0; at = []
        for name, H, half, foot, _ in sorted(shots, key=lambda s: -s[1]):
            w, h = (max(16, int(np.ceil(k * ppm * (9 / H) ** .45 / 8)) * 8) for k in (2 * half, H))
            if x + 4 * w > PAGE: x, y, row = 0, y + row, 0
            at.append((name, x, y, w, h)); x += 4 * w; row = max(row, 2 * h)
        return at if y + row <= PAGE and max(q[1] + 4 * q[3] for q in at) <= PAGE else None
    ppm = next(p for p in np.arange(30, 3, -.1) if place(p)); at = {q[0]: q[1:] for q in place(ppm)}; print(round(ppm, 1), "pixels per metre"); page = {k: np.zeros((PAGE, PAGE, c), np.uint8) for k, c in (("base", 4), ("nrm", 4), ("ao", 3))}; metas = []; u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    for name, H, half, foot, A in shots:
        x, y, w, h = at[name]; f = os.path.join(work, name); A = A.astype("<f4")
        with open(f + ".in", "wb") as o: o.write(np.array([len(A) // 3, w, h, 4], "<i4").tobytes() + np.array([half, foot, H / h, np.pi / 8], "<f4").tobytes() + A.tobytes())
        subprocess.run([os.path.join(work, "shoot"), f + ".in", os.path.join(work, "sheet.bin"), os.path.join(work, "bark.bin"), f + ".out"], check=True); R = np.fromfile(f + ".out", "<f4").reshape(8, h, w, 11); os.remove(f + ".in"); os.remove(f + ".out")
        for j, q in enumerate(R):
            r = np.s_[y + (j >> 2) * h:y + (j >> 2) * h + h, x + (j & 3) * w:x + (j & 3) * w + w]; e = edt(q[..., 10] < .06, return_distances=False, return_indices=True); a = q[..., 10]; q = q[e[0], e[1]]; a = firm(a, q[..., 7])
            page["base"][r] = u8(np.dstack([srgb(np.clip(q[..., :3], 0, 1)), a])); page["nrm"][r] = u8(np.dstack([unit(q[..., 3:6]) * .5 + .5, q[..., 9] / (2 * half) + .5])); page["ao"][r] = u8(q[..., 6:9])
        metas.append(dict(name=name, lo=[-half, -half, foot], size=[2 * half, 2 * half, H], center=[0, 0, foot + H / 2], radius=float(np.hypot(half, H / 2)), views=8, azimuth0=round(np.pi / 8, 4), page=0, x=x, y=y, w=4 * w, h=2 * h)); print(name, w, h, "cover", round(float(R[..., 10].mean()), 2))
    for k, q in (("base", 80), ("nrm", 76), ("ao", 76)): Image.fromarray(page[k]).save(os.path.join(work, f"south_{k}.avif"), quality=q, subsampling="4:4:4", speed=6)
    return metas


def main(twigs, work):
    D = np.load(os.path.join(twigs, "twigs.npz")); base = D["base"] / 255.0; n = base.shape[1] // GRID; need = sorted({i for k in KINDS.values() for i in k[1]}); cells = {i: Cell(base[i // GRID * n:(i // GRID + 1) * n, i % GRID * n:(i % GRID + 1) * n, 3], i) for i in need}; VB, IB, VAR, nv, ni = [], [], {}, 0, 0; shots = []; sheet(D, need, work); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    for kind, (grow, use, (tex, tile, factor), colour, trans, lie, sizes) in KINDS.items():
        for letter, (H, seed) in zip("abcde", sizes):
            W, C, Dn, S, V = grow(np.random.default_rng(seed), H); mid = np.r_[C[:, :2].mean(0), C[:, 2].min()]; lods = []; everything = []
            for level in range(3):
                r = np.random.default_rng(seed * 10 + level); parts = []; bark = [[], [], [], [], []]; at = 0
                for P, R, o in W:
                    if o > (2, 1, 1, kind != "jungle")[level]: continue
                    q = tube(P if level < 2 else P[[0, len(P) // 2, -1]], R if level < 2 else R[[0, len(P) // 2, -1]], ((12, 7, 5), (8, 4, 3), (5, 3, 3), (4, 3, 3))[level][o], factor, tile); [bark[i].append(x + at if i == 4 else x) for i, x in enumerate(q)]; at += len(q[0])
                v, nr, c, uv, F = (np.concatenate(x) for x in bark); parts.append((dict(mat="bark", tex=tex), v, nr, np.c_[np.clip(.35 + .5 * np.linalg.norm(v - mid, axis=1) / H, .35, .85), np.full(len(v), tex / 255)], c, uv, np.full(len(v), .85), F)); q = leaves(r, cells, use, C, Dn, S, V, level, lie, colour, trans, mid, kind != "olive"); parts.append((dict(mat="card"), q[0], q[1], q[2], srgb(q[3]), q[4], np.full(len(q[0]), .55), q[5])); lods.append(parts); everything.append(np.concatenate([p[1] for p in parts]))
            A = np.concatenate(everything); lo, size = A.min(0) - .02, np.ptp(A, 0) + .04; L = []
            for level, parts in enumerate(lods):
                l = dict(tris=0, until=UNTIL[level], parts=[])
                for m, v, nr, light, c, uv, rough, F in parts:
                    flex = np.clip(np.hypot(v[:, 0], v[:, 1]) / (.4 * H), 0, 1) * .5 * np.clip(v[:, 2] / H, 0, 1) if m["mat"] == "card" else 0 * v[:, 0]; VB.append(interleave(unorm(np.c_[(v - lo) / size, flex], 16), snorm(oct_encode(nr), 8), u8(light), u8(np.c_[c, rough]), uv.astype("<f2"))); IB.append((F + nv).astype(np.uint32).ravel()); nv += len(v); l["parts"].append({**m, "zlo": round(float(v[:, 2].min()), 3), "zhi": round(float(v[:, 2].max()), 3), "first": ni, "count": int(F.size)}); ni += F.size; l["tris"] += len(F)
                L.append(l)
            shots.append((f"{kind}_{letter}", float(size[2]), float(np.hypot(A[:, 0], A[:, 1]).max()), float(lo[2]), np.concatenate([corners(need, *p) for p in lods[0]])))
            VAR[f"{kind}_{letter}"] = dict(kind=kind, height=H, radius=float(np.hypot(A[:, 0], A[:, 1]).max()), lo=lo.tolist(), size=size.tolist(), lods=L, impostor=len(VAR), far=400, vary=dict(tint0=[1.10, 1.02, .92], tint1=[.92, .99, 1.04], bright=[.82, 1.18])); print(kind, letter, [l["tris"] for l in L], "radius", round(VAR[f"{kind}_{letter}"]["radius"], 2))
    write_pack(os.path.join(work, "trees.raw"), dict(doc="docs/vegetation.md", variants=VAR, impostors=pictures(work, shots), impostorPages=1), dict(vb=np.concatenate(VB), ib=np.concatenate(IB)), dict(vb="vertex", ib="index")); print(nv, "vertices", ni // 3, "triangles")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
