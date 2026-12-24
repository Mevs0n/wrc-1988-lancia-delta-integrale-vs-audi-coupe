"""Plants with photographed twigs: the leaves in veg.pack, single coloured triangles, become cards with the pictures of twigs.py: of trees and shrubs the two finer levels, of grass, ferns and berries all of them. The impostors are taken again from the new trees.

    python pipeline/photo/cards.py TWIGS WORK [name ...]      TWIGS = folder with twigs.npz; WORK = folder for scratch files with vb.bin, ib.bin, meta.json (the old veg.pack, unpacked by unpack.mjs) and shoot (g++ -O3 -march=native -o WORK/shoot pipeline/photo/shoot.cpp)
Writes WORK/veg.raw (squeeze.mjs makes veg.pack of it) and WORK/imp_base.avif, imp_nrm.avif, imp_ao.avif.
A card stands where a cloud of old leaves was: their place, colour, sky visibility and translucency stay, so that seasons, countries and the light fitted to the film go on working. A card is folded along its stalk, bent, and cut close to the leaves."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from pack import write_pack, interleave, oct_encode, snorm, unorm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."); VEG = os.path.join(ROOT, "public/assets/veg"); GRID, ROWS, FOOT = 4, 10, .55
# cells of the page, length of a card in metres, leaf area of the cards / area of the old leaves, how much the twig follows the branch (1) or points away from the trunk (0), roll around the stalk, bend of the tip
KIND = dict(birch=((0, 1, 2, 3), .48, 1.25, .45, 1.1, .16), small_birch=((0, 1, 2, 3), .36, 1.25, .5, 1.1, .12), sapling=((0, 1, 2, 3), .20, 1.4, .5, 1.0, .10), rowan=((4, 5, 6, 7), .44, 1.25, .5, .9, .14), shrub=((4, 5, 6, 7), .32, 1.3, .5, 1.1, .10),
            spruce_edge=((8, 9, 10, 11), .80, 1.0, .7, .45, .14), spruce_deep=((8, 9, 10, 11), .85, 1.35, .7, .45, .16), young_spruce=((8, 9, 10, 11), .34, 1.05, .7, .6, .06), pine=((12, 13), .74, 1.2, .6, .9, .05))
# undergrowth: cells, how it grows (tuft = cards standing in the ground, frond = leaves bent outwards from the middle), number of cards per level, width / length, how far the outer ones lean
LOW = dict(grass_tall=((16, 17, 18, 19), "tuft", (30, 17, 9, 5, 3), 1.0, .5), grass_short=((20, 21, 22, 23), "tuft", (36, 20, 11, 6, 3), 1.1, .5), blueberry=((24, 25), "tuft", (34, 18, 9, 5, 2), .95, .8), lingonberry=((24, 25), "tuft", (26, 14, 7, 4, 2), 1.0, .9), heather=((30, 31), "tuft", (34, 18, 9, 5, 2), .85, .6), bracken=((26, 27), "frond", (10, 8, 6, 4, 2), .92, 0), fern=((28, 29), "frond", (13, 9, 6, 4, 2), .62, 0),
           moss=((20, 21, 22, 23), "tuft", (26, 15, 8, 4, 2), 1.0, .8), leaves=((14, 15), "lie", (130, 60, 26, 14, 8), 1, 0), leaf=((14, 15), "lie", (1, 1, 1, 1, 1), 1, 0))      # what were cushions of moss are low mats of old grass now
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); LUM = np.array([.2126, .7152, .0722])


def oct_decode(e): z = 1 - np.abs(e).sum(1); t = np.maximum(-z, 0)[:, None]; return unit(np.c_[e - np.where(e >= 0, t, -t), z])


class Cell:
    """What the cards need to know about a picture: how much of it is leaf, and its outline for a number of steps."""
    def __init__(s, a, i):
        n = len(a); s.i, m = i, a > .25; s.cover = float((a > .42).mean()); r = np.nonzero(m.any(1))[0]; s.lo, s.hi = 0.0, 1 - max(r[0] - 1, 0) / n; s.edge = {}
        for k in (1, 2, 4):
            v = np.linspace(s.lo, s.hi, k + 1); L, R = np.full(k + 1, .5), np.full(k + 1, .5); row = lambda x: int(np.clip(round((1 - x) * n), 0, n)); f = np.linspace(0, 1, 40)
            for _ in range(400):                                             # push the corners out until nothing sticks out
                worst = 0
                for j in range(k):
                    a0, a1 = row(v[j + 1]), row(v[j]); q = m[a0:a1]; y, x = np.nonzero(q)
                    if not len(x): continue
                    t = (1 - (y + a0 + .5) / n - v[j]) / (v[j + 1] - v[j]); x = (x + .5) / n
                    for E, d in ((L, (L[j] + (L[j + 1] - L[j]) * t) - x), (R, x - (R[j] + (R[j + 1] - R[j]) * t))):
                        b = d.argmax()
                        if d[b] > .004: worst = 1; g = -1 if E is L else 1; w = np.array([1 - t[b], t[b]]); E[j:j + 2] += g * d[b] * w / (w @ w) * 1.02
                if not worst: break
            s.edge[k] = (v, np.clip(L, .003, .5), np.clip(R, .5, .997))


def groups(P, w, k, rng):
    """k clouds of leaves (k-means with weights)."""
    c = P[rng.choice(len(P), k, replace=False, p=w / w.sum())]
    for _ in range(12):
        l = cKDTree(c).query(P, workers=-1)[1]; n = np.bincount(l, w, k); q = np.stack([np.bincount(l, w * P[:, j], k) for j in range(3)], 1); c = np.where(n[:, None] > 0, q / np.maximum(n, 1e-9)[:, None], P[rng.integers(len(P), size=k)])
    return cKDTree(c).query(P, workers=-1)[1]


def cards(T, kind, cells, axis, level, seed):
    """T: old leaves as triangles (place, colour, light ...). Returns columns of new vertices and triangles."""
    use, size, fill, follow, roll, bend = KIND[kind]; rng = np.random.default_rng(seed); steps, size, fill = (4, size, fill) if level == 0 else (2, size * 1.45, fill * 1.05); mean = np.mean([cells[i].cover for i in use]); k = int(np.clip(T["area"].sum() * fill / (size ** 2 * mean), 6, len(T["area"]) // 2)); l = groups(T["mid"], T["area"], k, rng); w = T["area"]; n = np.maximum(np.bincount(l, w, k), 1e-12); avg = lambda a: np.stack([np.bincount(l, w * a[:, j], k) for j in range(a.shape[1])], 1) / n[:, None]
    c = avg(T["mid"]); d = T["mid"] - c[l]; S = np.stack([np.bincount(l, w * d[:, i] * d[:, j], k) for i in range(3) for j in range(3)], 1).reshape(k, 3, 3) / n[:, None, None]; ev, E = np.linalg.eigh(S); ext = np.sqrt(np.maximum(ev.sum(1), 1e-9)); out = c - axis(c[:, 2]); out[:, 2] += .12 * np.linalg.norm(out[:, :2], axis=1); out = unit(out + rng.normal(0, .12, (k, 3)) * np.linalg.norm(out, axis=1, keepdims=True)); main = E[:, :, 2] * np.where((E[:, :, 2] * out).sum(1) < 0, -1, 1)[:, None]
    if kind in ("birch", "small_birch"): out[:, 2] -= .25
    a = unit(main * follow + unit(out) * (1 - follow) + rng.normal(0, .10, (k, 3))); up = np.array([0, 0, 1.0]); flat = E[:, :, 0] * np.where(E[:, 2, 0] < 0, -1, 1)[:, None]; m = unit(flat * .5 + up * .7 + .35 * unit(out)); m = unit(m - a * (m * a).sum(1, keepdims=True)); b = np.cross(a, m); t = rng.normal(0, roll, k)[:, None]; m, b = m * np.cos(t) + b * np.sin(t), b * np.cos(t) - m * np.sin(t)
    L = size * np.clip(ext / np.median(ext), .78, 1.3) * rng.uniform(.9, 1.12, k); L *= np.sqrt(k * size ** 2 / (L ** 2).sum()); col = avg(T["col"]); order = rng.permutation(len(l)); one = np.zeros(k, int); one[l[order]] = order; own = T["col"][one] if min(use) < 8 else .25 * T["col"][one] + .75 * (T["col"] * w[:, None]).sum(0) / w.sum(); col = own * ((col @ LUM) / np.maximum(own @ LUM, 1e-5))[:, None]        # the hue of one leaf: the mean of yellow and green ones is a brown that no season knows
    light = avg(T["light"]); flex = avg(T["flex"][:, None]); crown = unit(unit(avg(T["nrm"] * np.where((T["nrm"] * out[l]).sum(1) < 0, -1, 1)[:, None])) * .4 + unit(out) * .6 + up * .25); pick = rng.integers(len(use), size=k); mirror = rng.integers(0, 2, k) * 2 - 1; fold = rng.uniform(.12, .42, k); V, F, at = [], [], 0
    for q, i in enumerate(use):
        s = np.nonzero(pick == q)[0]; v, lo, hi = cells[i].edge[steps]
        if level == 0: uv = np.array([[x, y] for y, l_, h in zip(v, lo, hi) for x in (l_, .5, h)]); f = np.array([t for j in range(steps) for e in (0, 1) for t in ((3 * j + e, 3 * j + e + 1, 3 * j + e + 4), (3 * j + e, 3 * j + e + 4, 3 * j + e + 3))])
        else: uv = np.array([[x, y] for y, l_, h in zip(v, lo, hi) for x in (l_, h)]); f = np.array([t for j in range(steps) for t in ((2 * j, 2 * j + 1, 2 * j + 3), (2 * j, 2 * j + 3, 2 * j + 2))])
        x, y = (uv[:, 0] - .5)[None, :, None] * mirror[s][:, None, None], (uv[:, 1] - FOOT)[None, :, None]; z = np.abs(x) * fold[s][:, None, None] - bend * (y + FOOT) ** 2; e = lambda A: A[s][:, None]; pos = e(c) + e(L[:, None]) * (e(a) * y + e(b) * x + e(m) * z); n_ = len(uv); r = lambda A: np.repeat(A[s], n_, 0); page = np.array([(i % GRID + uv[:, 0]) / GRID, (i // GRID + 1 - uv[:, 1]) / ROWS]).T
        V.append(dict(pos=pos.reshape(-1, 3), nrm=r(crown), col=r(col), light=r(light), flex=r(flex)[:, 0], uv=np.tile(page, (len(s), 1)), rough=np.full(len(s) * n_, .55 if i < 8 else .62))); F.append((f[None] + at + np.arange(len(s))[:, None, None] * n_).reshape(-1, 3)); at += len(s) * n_
    return {k_: np.concatenate([q[k_] for q in V]) for k_ in V[0]}, np.concatenate(F), k


def fallen(T, m, cells, level, seed):
    """Leaves on the ground: every card is one leaf, not quite flat."""
    use, _, count, _, _ = LOW[m["kind"]]; rng = np.random.default_rng(seed); k = count[min(level, 4)]; one = k == count[0] == 1; rng2 = np.random.default_rng(seed - level); n0 = count[0]; R = m["radius"]; spot = rng2.uniform(-1, 1, (n0, 2)); spot = spot * np.linalg.norm(spot, axis=1, keepdims=True).clip(.2, 1) ** .4 * 1.25 * R; turn, size, tilt, lift, pick = rng2.uniform(0, 2 * np.pi, n0), rng2.uniform(.028, .052, n0) * (n0 / k) ** .36, rng2.normal(0, .32, (n0, 2)), rng2.uniform(.004, .030, n0), rng2.integers(2, size=n0); V, F = [], []; col = T["col"][rng2.choice(len(T["col"]), n0, p=T["area"] / T["area"].sum())]; old = rng2.random(n0) < .55; col = np.where(old[:, None], (col @ LUM)[:, None] * (1.35, .92, .55) * .55, col * .8) * rng2.uniform(.6, 1.15, (n0, 1))      # more than half of them are brown already
    if one: spot[:] = 0; size[:] = 1.5 * R; tilt *= .4; lift[:] = .012
    for i in range(k):
        c = cells[use[pick[i]]]; v, lo, hi = c.edge[1]; uv = np.array([[x, y] for y, a, b in zip(v, lo, hi) for x in (a, b)]); d = np.array([np.cos(turn[i]), np.sin(turn[i]), tilt[i, 0]]); b = np.array([-np.sin(turn[i]), np.cos(turn[i]), tilt[i, 1]]); p = np.r_[spot[i], lift[i]] + size[i] * ((uv[:, :1] - .5) * b + (uv[:, 1:] - .5) * d); p[:, 2] = np.maximum(p[:, 2], .002); n = np.cross(d, b); n = n / np.linalg.norm(n) * np.sign(n[2])
        V.append(dict(pos=p, nrm=np.tile(n, (4, 1)), col=np.tile(col[i], (4, 1)), light=np.tile((.85, .35), (4, 1)), flex=np.zeros(4), uv=np.array([(use[pick[i]] % GRID + uv[:, 0]) / GRID, (use[pick[i]] // GRID + 1 - uv[:, 1]) / ROWS]).T, rough=np.full(4, .6))); F.append(np.array([[0, 1, 3], [0, 3, 2]]) + 4 * i)
    return {q: np.concatenate([p[q] for p in V]) for q in V[0]}, np.concatenate(F), k


def low(T, m, cells, level, seed):
    """Cards of a small plant: like cards(), every corner takes the colour and the light of the old leaves around it."""
    if LOW[m["kind"]][1] == "lie": return fallen(T, m, cells, level, seed)
    use, way, count, wide, lean = LOW[m["kind"]]; rng = np.random.default_rng(seed); k = count[min(level, 4)]; steps = (4, 4, 2, 2, 1)[min(level, 4)] if way == "frond" else (2, 2, 2, 1, 1)[min(level, 4)]; P, w = T["mid"], T["area"]; R, H = np.quantile(np.hypot(P[:, 0], P[:, 1]), .93), np.quantile(P[:, 2], .98); z0 = min(0, np.quantile(P[:, 2], .01)); grow = (count[0] / k) ** .3; V, F, at = [], [], 0; tree = cKDTree(P); up = np.array([0, 0, 1.0]); turn = rng.uniform(0, 7)
    if way == "tuft": l = groups(P * (1, 1, .15), w, k, rng); foot = np.stack([np.bincount(l, w * P[:, j], k) / np.maximum(np.bincount(l, w, k), 1e-12) for j in (0, 1)], 1); grass = m["kind"].startswith(("grass", "moss")); foot = foot * (1.3 if grass else 1); tops = np.array([np.quantile(P[l == i, 2], .95) if (l == i).any() else H for i in range(k)])
    for i in range(k):
        c = cells[use[i % len(use)]]; v, lo, hi = c.edge[steps]; fold = level < 2; cols = 3 if fold else 2; uv = np.array([[x, y] for y, a, b in zip(v, lo, hi) for x in ((a, .5, b) if fold else (a, b))]); f = np.array([t for j in range(steps) for e in range(cols - 1) for t in ((cols * j + e, cols * j + e + 1, cols * j + e + cols + 1), (cols * j + e, cols * j + e + cols + 1, cols * j + e + cols))]); x, y = (uv[:, 0] - .5) * rng.choice((-1, 1)), uv[:, 1]
        if way == "tuft":
            o = foot[i] / max(R, .01); t = np.clip(np.linalg.norm(o), 0, 1) * lean + rng.uniform(0, .15); d = np.array([*(o / max(np.linalg.norm(o), 1e-6)), 0]); L = max(tops[i] - z0, .35 * H) * rng.uniform(1.0, 1.2) * (rng.uniform(.75, 1.25) * (1.15 - .4 * min(1, np.linalg.norm(o))) if grass else 1) / c.hi / np.cos(t) ** .5; a0, a1 = np.pi / 2 - t * .6, np.pi / 2 - t * 1.5; az = rng.uniform(0, np.pi); b = np.array([np.cos(az), np.sin(az), 0]); base = np.array([*foot[i], z0 - .10 * H]) - d * L * np.sin(t) * .45
        else: az = turn + i * 2.39996 + rng.normal(0, .15); d = np.array([np.cos(az), np.sin(az), 0]); b = np.array([-np.sin(az), np.cos(az), 0]); L = np.hypot(R, H) * rng.uniform(.85, 1.1); a0 = rng.uniform(.75, 1.40) if m["kind"] == "bracken" else rng.uniform(1.05, 1.35); a1 = a0 - (rng.uniform(1.4, 2.1) if m["kind"] == "bracken" else rng.uniform(1.1, 1.5)); base = d * .03 * R + up * z0; t = rng.normal(0, .55 if m["kind"] == "bracken" else .25)
        ang = a0 + (a1 - a0) * y; s, h = np.interp(y, q := np.linspace(0, 1, 33), np.cumsum(np.cos(a0 + (a1 - a0) * q)) / 33), np.interp(y, q, np.cumsum(np.sin(a0 + (a1 - a0) * q)) / 33); side = np.cos(ang)[:, None] * up - np.sin(ang)[:, None] * d; W = L * wide * grow; bb = b * np.cos(t) + up * np.sin(t) if way == "frond" else b; pos = base + L * (s[:, None] * d + h[:, None] * up) + W * (x[:, None] * bb) + (np.abs(x) * W * (.30 if way == "frond" else .22))[:, None] * (side if way == "frond" else np.cross(b, up)); hue = T["col"][rng.choice(len(P), p=w / w.sum())]; hue = hue / (hue @ LUM) * .5 + T["col"].mean(0) / (T["col"].mean(0) @ LUM) * .5; near = tree.query(pos, k=min(12, len(P)))[1]; nrm = np.tile(unit(up + .45 * d * (1 if way == "frond" else np.linalg.norm(o))), (len(pos), 1))
        V.append(dict(pos=pos, nrm=nrm, col=hue * ((T["col"][near].mean(1) * .5 + T["col"].mean(0) * .5) @ LUM / max(hue @ LUM, 1e-5))[:, None], light=np.c_[T["light"][near, 0].mean(1) * ((.45 + .55 * np.clip(y * 2.2, 0, 1)) if m["kind"] != "bracken" else np.clip(.30 + 1.05 * (pos[:, 2] - z0) / H, .30, 1.45)), np.full(len(pos), T["light"][:, 1].mean())], flex=np.quantile(T["flex"], .9) * y ** 1.5, uv=np.array([(use[i % len(use)] % GRID + uv[:, 0]) / GRID, (use[i % len(use)] // GRID + 1 - uv[:, 1]) / ROWS]).T, rough=np.full(len(pos), .55))); F.append(f + at); at += len(pos)
    return {q: np.concatenate([p[q] for p in V]) for q in V[0]}, np.concatenate(F), k


def main(twigs, work, only):
    D = np.load(os.path.join(twigs, "twigs.npz")); base, nrm = D["base"] / 255.0, D["nrm"] / 255.0; n = base.shape[1] // GRID; cells = [Cell(base[i // GRID * n:(i // GRID + 1) * n, i % GRID * n:(i % GRID + 1) * n, 3], i) for i in range(GRID * ROWS)]; base, nrm = base[:n * GRID], nrm[:n * GRID]
    half = lambda a: a.reshape(len(a) // 2, 2, len(a) // 2, 2, -1).mean((1, 3)); al = np.maximum(half(base[..., 3:]), 1e-4); page = np.dstack([half(lin(base[..., :3]) * 2.5 * base[..., 3:]) / al, half(base[..., 3:]), half((nrm[..., :2] * 2 - 1) * base[..., 3:]) / al, half(nrm[..., 2:] * base[..., 3:]) / al]); page.astype("<f4").tofile(os.path.join(work, "page.bin"))
    bark = np.asarray(Image.open(os.path.join(VEG, "bark_base.avif")).convert("RGB")); bark = np.asarray(bark).reshape(8, 1024, 1024, 3); lin(bark / 255.0).reshape(8, 256, 4, 256, 4, 3).mean((2, 4)).astype("<f4").tofile(os.path.join(work, "bark.bin"))
    vb = np.fromfile(os.path.join(work, "vb.bin"), np.uint8).reshape(-1, 20); ib = np.fromfile(os.path.join(work, "ib.bin"), "<u4"); M = json.load(open(os.path.join(work, "meta.json"))); page_ = {k: np.asarray(Image.open(os.path.join(work, "old_" + k + ".avif"))).copy() for k in ("base", "nrm", "ao")}; VB, IB, nv, ni = [], [], 0, 0
    def put(v, f): nonlocal nv, ni; first = ni; VB.append(v); IB.append((f + nv).astype(np.uint32).ravel()); nv += len(v); ni += f.size; return dict(first=first, count=int(f.size))
    def kept(p): i = ib[p["first"]:p["first"] + p["count"]]; u, j = np.unique(i, return_inverse=True); return {**p, **put(vb[u], j)}
    for name, m in M["variants"].items():
        if m["kind"] not in {**KIND, **LOW} or (only and name not in only):
            for l in m["lods"]: l["parts"] = [kept(p) for p in l["parts"]]
            continue
        lo, size = np.array(m["lo"]), np.array(m["size"]); place = lambda v: lo + size * (v[:, :6].copy().view("<u2").reshape(-1, 3) / 65535); shot = []; say = []
        def leaves(l):
            i = np.concatenate([ib[p["first"]:p["first"] + p["count"]] for p in l["parts"] if p["mat"] == "leaf"] + [np.zeros(0, ib.dtype)]).reshape(-1, 3); return i
        i = leaves(m["lods"][0]); g = vb[i[:, 0], 11] > 0; g |= not g.any(); t = i[g]; P = place(vb[t.ravel()]).reshape(-1, 3, 3); area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2 + 1e-9; q = vb[t[:, 0]]; T = dict(mid=P.mean(1), area=area, col=lin(vb[t][:, :, 12:15].mean(1) / 255), light=vb[t][:, :, 10:12].mean(1) / 255, flex=q[:, 6:8].copy().view("<u2")[:, 0] / 65535, nrm=oct_decode(q[:, 8:10].copy().view(np.int8) / 127.0))
        if m["kind"] == "moss": T["light"][:, 0] = T["light"][:, 0] * .3 + .62; T["col"] = T["col"] * .5 + np.array([.26, .29, .057]) * .5      # as light as the grass around it, a cushion is much darker
        wood = [p for p in m["lods"][0]["parts"] if p["mat"] == "bark"]
        if wood: w = place(vb[np.unique(np.concatenate([ib[p["first"]:p["first"] + p["count"]] for p in wood]))]); z = np.linspace(0, m["height"], 14); c = np.array([np.median(w[np.argsort(np.abs(w[:, 2] - x))[:24], :2], 0) for x in z]); axis = lambda h, z=z, c=c: np.c_[np.interp(h, z, c[:, 0]), np.interp(h, z, c[:, 1]), h - .25 * (h - .3 * m["height"]).clip(0)]
        else: axis = lambda h: np.c_[0 * h, 0 * h, h * .6]
        small = m["kind"] in LOW
        for level in range(len(m["lods"])) if small else (0, 1):
            l = m["lods"][level]; C, F, k = low(T, m, cells, level, sum(map(ord, name)) + level) if small else cards(T, m["kind"], cells, axis, level, sum(map(ord, name)) + level); C["pos"] = np.clip(C["pos"], lo - .3, lo + size + .3); i = leaves(l); w = i[(vb[i[:, 0], 11] == 0) & (not small)]; parts = []
            if level == 0: pad = .15 * size * small; lo2 = np.minimum(lo, C["pos"].min(0)) - pad; size2 = np.maximum(lo + size, C["pos"].max(0)) + pad - lo2
            C["pos"] = np.clip(C["pos"], lo2, lo2 + size2); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); v = interleave(unorm(np.c_[(C["pos"] - lo2) / size2, C["flex"]], 16), snorm(oct_encode(C["nrm"]), 8), u8(C["light"]), u8(np.c_[srgb(C["col"]), C["rough"]]), C["uv"].astype("<f2")); mid = C["pos"][F].mean(1)[:, 2]; bands = 3 if m["height"] > 5 and level == 0 else 1; cut = np.quantile(mid, np.linspace(0, 1, bands + 1)); band = np.clip(np.searchsorted(cut, mid) - 1, 0, bands - 1)
            for b in range(bands): f = F[band == b]; z = C["pos"][f.ravel(), 2]; u, j = np.unique(f, return_inverse=True); parts.append(dict(mat="card", zlo=round(float(z.min()), 3), zhi=round(float(z.max()), 3), **put(v[u], j.reshape(-1, 3))))
            def moved(i): u, j = np.unique(i, return_inverse=True); q = vb[u].copy(); q[:, :6] = unorm((place(q) - lo2) / size2, 16).astype("<u2").view(np.uint8).reshape(-1, 6); return q, j.reshape(-1, 3)
            if len(w): q, j = moved(w); z = place(vb[np.unique(w)])[:, 2]; parts.append(dict(mat="leaf", zlo=round(float(z.min()), 3), zhi=round(float(z.max()), 3), **put(q, j)))
            for p in l["parts"]:
                if p["mat"] != "leaf" and m["kind"] != "moss": parts.append({**p, **put(*moved(ib[p["first"]:p["first"] + p["count"]]))})
            if level == 0 and not small:
                for p in [p for p in l["parts"] if p["mat"] != "leaf"] + [None]:
                    i = w.ravel() if p is None else ib[p["first"]:p["first"] + p["count"]]; q = vb[i]; b = q[:, 11].astype(int) if p is None or p.get("tex2") is not None else np.full(len(i), p.get("tex", 255)); shot.append(np.c_[place(q), oct_decode(q[:, 8:10].copy().view(np.int8) / 127.0), lin(q[:, 12:15] / 255.0), q[:, 10] / 255.0, 0 * b, q[:, 15] / 255.0, q[:, 16:20].copy().view("<f2").reshape(-1, 2), np.full(len(i), -1) if p is None else np.where(b == 255, -1, b & 7), (b >> 3) / 31.0 if p is not None else 0 * b])
                f = F.ravel(); shot.append(np.c_[C["pos"][f], C["nrm"][f], C["col"][f], C["light"][f], C["rough"][f], C["uv"][f] * (1, ROWS / GRID), np.full(len(f), 100), np.zeros(len(f))])
            l["parts"] = parts; l["tris"] = sum(p["count"] for p in parts) // 3; say.append((k, l["tris"]))
        for l in [] if small else m["lods"][2:]: l["parts"] = [{**p, **put(*moved(ib[p["first"]:p["first"] + p["count"]]))} for p in l["parts"]]
        m["lo"], m["size"] = [round(float(x), 5) for x in lo2], [round(float(x), 5) for x in size2]
        if m["impostor"] is not None:
            I = M["impostors"][m["impostor"]]; A = np.concatenate(shot).astype("<f4"); w, h = I["w"] // 4, I["h"] // 2; f = os.path.join(work, name)
            with open(f + ".in", "wb") as o: o.write(np.array([len(A) // 3, w, h, 4], "<i4").tobytes() + np.array([I["size"][0] / 2, I["lo"][2], I["size"][2] / h, I["azimuth0"]], "<f4").tobytes() + A.tobytes())
            subprocess.run([os.path.join(work, "shoot"), f + ".in", os.path.join(work, "page.bin"), os.path.join(work, "bark.bin"), f + ".out"], check=True); R = np.fromfile(f + ".out", "<f4").reshape(8, h, w, 11); os.remove(f + ".in"); os.remove(f + ".out"); y, x = I["page"] * M["impostorPage"] + I["y"], I["x"]; s = np.s_[y:y + 2 * h, x:x + 4 * w]
            new = np.concatenate([np.concatenate(list(R[j:j + 4]), 1) for j in (0, 4)], 0); a = new[..., 10]; ob, oa = page_["base"][s] / 255.0, page_["ao"][s] / 255.0; was = ((lin(ob[..., :3]) @ LUM) * oa[..., 0] * ob[..., 3]).sum() / ob[..., 3].sum(); now = ((new[..., :3] @ LUM) * new[..., 6] * a).sum() / a.sum(); g = was / now; new[..., 6] *= g; say.append(("cover", round(float(a.mean() / ob[..., 3].mean()), 2), "light", round(float(g), 2)))
            from scipy.ndimage import distance_transform_edt as edt
            for j in range(8):
                r = np.s_[y + (j >> 2) * h:y + (j >> 2) * h + h, x + (j & 3) * w:x + (j & 3) * w + w]; q = R[j].copy(); q[..., 6] *= g; e = edt(q[..., 10] < .06, return_distances=False, return_indices=True); q[..., :10] = q[e[0], e[1], :10]; u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); page_["base"][r] = u8(np.dstack([srgb(np.clip(q[..., :3], 0, 1)), q[..., 10]])); page_["nrm"][r] = u8(np.dstack([unit(q[..., 3:6]) * .5 + .5, q[..., 9] / I["size"][0] + .5])); page_["ao"][r] = u8(q[..., 6:9])
        print(name, say, flush=True)
    M["doc"] = "docs/vegetation.md"; write_pack(os.path.join(work, "veg.raw"), M, dict(vb=np.concatenate(VB), ib=np.concatenate(IB)), dict(vb="vertex", ib="index")); print(nv, "vertices", ni // 3, "triangles")
    for k, q in (("base", 85), ("nrm", 82), ("ao", 82)): Image.fromarray(page_[k]).save(os.path.join(work, "imp_" + k + ".avif"), quality=q, subsampling="4:4:4", speed=6)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3:])
