"""Broad-leaved trees and bushes, grown instead of glued: a crown is a cloud of places that want light, branches grow towards them (space colonisation), every branch is as thick as what it carries, and the photographed shoots of shoots.py sit where the thin wood ends. Light inside the crown is measured by looking from each shoot at the sky through all the others.

    python pipeline/photo/broad.py TWIGS WORK [kind ...]        WORK holds old veg.pack and trees.pack as plain arrays (veg.raw0, trees.raw0: pipeline/tracks/unpack.mjs), bark.bin, shoot (g++ -O3 -march=native -o WORK/shoot pipeline/photo/shoot.cpp)
Only shapes: names, heights, breadths and mean colours of the old plants stay, so that the roads, their baked light and their tints go on working."""
import json, os, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
from multiprocessing import Pool
from trees import tube, sheet, pictures, firm
from cards import Cell, GRID, ROWS, VEG, unit, srgb, lin, oct_decode
from scipy.ndimage import distance_transform_edt as edt
from pack import read_pack, write_pack, interleave, oct_encode, snorm, unorm
UP = np.array([0, 0, 1.0])


def crown(r, H, R, S):
    """Places that want light. S: base of the crown, height of its broadest part (share of the crown), roundness above and below, how deep the gaps between its parts are, ragged: by how much some parts stay behind the outline."""
    n = 26000; q = r.uniform(-1, 1, (n, 3)); z = (q[:, 2] + 1) / 2; b, w = S["base"], S["belly"]; up = np.clip((z - w) / (1 - w), 0, 1); low = np.clip((w - z) / w, 0, 1); prof = np.where(z > w, (1 - up ** S["top"]) ** (1 / S["top"]) if S["top"] > 1 else (1 - up) ** S["top"], 1 - (1 - S["foot"]) * low ** 1.6)
    a = np.arctan2(q[:, 1], q[:, 0]); d = np.hypot(q[:, 0], q[:, 1]); ph = r.uniform(0, 6.3, 8); lob = 1 + S["lobes"] * (.6 * np.sin(2 * a + ph[0] + 3 * z) + .5 * np.sin(3 * a + ph[1] - 4 * z) + .35 * np.sin(5 * a + ph[2] + 7 * z)); keep = d < prof * lob * .86
    P = np.c_[q[:, :2] * R, b * H + z * (1 - b) * H][keep]; d = (d / np.maximum(prof * lob * .86, 1e-3))[keep]
    # parts of the crown: heaps around some centres, air between them
    k = S["heaps"]; c = P[r.permutation(len(P))[:k * 6]]; m = [0]; dist = np.linalg.norm(c - c[0], axis=1)
    while len(m) < k: j = int(dist.argmax()); m.append(j); dist = np.minimum(dist, np.linalg.norm(c - c[j], axis=1))
    t, of = cKDTree(c[m]).query(P, k=2); seam = (t[:, 1] - t[:, 0]) / t[:, 1]; keep = (seam > S["gaps"] * r.uniform(.3, 1.2, len(P))) & (d > S["hollow"] * r.random(len(P)) ** .5); P = P[keep]; g = np.random.default_rng(int(1e6 * abs(ph[0]))).uniform(1 - S.get("ragged", 0), 1, k)[of[keep, 0]][:, None]; foot = np.array([0, 0, b * H]); P = foot + (P - foot) * np.hstack([g, g, .35 + .65 * g]); return P[r.permutation(len(P))[:S.get("wants", 2600)]]


def thorn(r, H, R, S):
    """An umbrella thorn: one short trunk that forks into a fan of long bare limbs, on their ends thin flat plates of leaves in two or three storeys with sky between them. -> nodes, parents, how many of them are the trunk, places that want light."""
    n = 7; t = np.linspace(0, 1, n); a0 = r.uniform(0, 6.3); top = S["leader"] * H; N_ = list(np.c_[.035 * H * np.cos(a0) * np.sin(2.6 * t), .035 * H * np.sin(a0) * np.sin(2.6 * t), top * t]); Q = [-1] + list(range(n - 1)); A, plates = [], []; m = int(r.integers(5, 8))
    for i in range(m):
        a = a0 + 2 * np.pi * (i + r.uniform(-.28, .28)) / m; storey = i % 3; out = R * (.60, .40, .66)[storey] * r.uniform(.85, 1.1); z = H * ((.93, .97, .80)[storey] + r.uniform(-.03, .02)) - .10 * out ** 2 / R; plates.append((a, out, z, R * r.uniform(.30, .40), n - 1 - i % 3))
    for a, out, z, wide, foot in plates:
        p0 = N_[foot]; end = np.array([out * np.cos(a), out * np.sin(a), z - .05 * H]); mid = p0 + (end - p0) * (.42, .42, .58) + r.normal(0, .025 * H, 3); k = max(5, int(np.linalg.norm(end - p0) / (.05 * H))); last = foot; ids = []
        for u in np.linspace(0, 1, k + 1)[1:]: N_.append((1 - u) ** 2 * p0 + 2 * u * (1 - u) * mid + u ** 2 * end + r.normal(0, .006 * H, 3)); Q.append(last); last = len(N_) - 1; ids.append(last)
        for b, far, w in ((0, 0, wide), (r.uniform(1.4, 2.4) * r.choice([-1, 1]), .75, wide * .72), (r.uniform(2.4, 3.8), .80, wide * .60)):          # a plate and smaller ones beside it, a little higher or lower
            c = end + wide * far * np.array([np.cos(a + b), np.sin(a + b), 0]) + (0, 0, .05 * H + (far > 0) * r.uniform(-.06, .03) * H); q = r.uniform(-1, 1, (260, 2)); q = q[np.hypot(*q.T) < 1 - .22 * np.sin(3 * np.arctan2(q[:, 1], q[:, 0]) + a)]; A.append(np.c_[c[0] + w * q[:, 0], c[1] + w * q[:, 1], c[2] - .05 * H * (q ** 2).sum(1) + r.normal(0, .008 * H, len(q))])
    A = np.concatenate(A); return N_, Q, n, A[r.permutation(len(A))[:S["wants"]]]


def grow(r, H, R, S):
    """-> nodes, parents. The trunk first, then branches towards the light."""
    step = S.get("step", .026) * H; stems = S.get("stems", 1); N_, Q = [], []; A = crown(r, H, R, S); lean = r.normal(0, S["lean"], 2); own = "fan" in S
    if own: N_, Q, first, A = thorn(r, H, R, S)
    for s in range(0 if own else stems):
        top = S["leader"] * H * (r.uniform(.7, 1) if s else 1); n = max(3, int(top / step)); t = np.linspace(0, 1, n); ph = r.uniform(0, 6.3, 4); a = s * 2.4 + r.uniform(0, 1); out = (stems > 1) * S.get("splay", .3) * R
        x = np.c_[(lean[0] * t ** 1.5 + S["wind"] * (np.sin(3.1 * t + ph[0]) - np.sin(ph[0]) + .5 * np.sin(8 * t + ph[1]) - .5 * np.sin(ph[1]))) * H + out * np.cos(a) * t ** .8 + (stems > 1) * .04 * np.cos(a), (lean[1] * t ** 1.5 + S["wind"] * (np.sin(2.7 * t + ph[2]) - np.sin(ph[2]) + .5 * np.sin(7 * t + ph[3]) - .5 * np.sin(ph[3]))) * H + out * np.sin(a) * t ** .8 + (stems > 1) * .04 * np.sin(a), top * t]; k = len(N_); N_ += list(x); Q += [-1] + list(range(k, k + n - 1))
    first = first if own else len(N_); dirs = [np.zeros(3)] * first + [unit(N_[i] - N_[Q[i]]) for i in range(first, len(N_))]; reach, kill = S.get("reach", 9) * step, S.get("kill", 1.9) * step; crown0 = S.get("fork", S["base"] * .82) * H; used = set()
    for _ in range(160):
        P = np.array(N_); ok = np.nonzero((P[:, 2] > crown0) | (np.arange(len(P)) >= first))[0]; d, i = cKDTree(P[ok]).query(A); i = ok[i]; near = d < (reach if _ > 12 else 1e9); 
        if not near.any(): break
        v = np.zeros((len(P), 3)); np.add.at(v, i[near], unit(A[near] - P[i[near]])); w = np.unique(i[near]); old = np.array([dirs[j] for j in w]); u = unit(unit(v[w]) + S["keep"] * old + S["rise"] * UP + r.normal(0, S["rough"], (len(w), 3))); new = P[w] + step * u; far = cKDTree(P).query(new)[0] > .45 * step
        if not far.any(): break
        for p, j, e in zip(new[far], w[far], u[far]): N_.append(p); Q.append(int(j)); dirs.append(e)
        A = A[cKDTree(np.array(N_)).query(A)[0] > kill]
        if len(A) < 8: break
    P, Q = np.array(N_), np.array(Q); used = np.zeros(len(P), bool)                         # a trunk that nobody needed ends where its last branch leaves
    used[first:] = True
    for i in range(first, len(P)):
        j = Q[i]
        while j >= 0 and not used[j]: used[j] = True; j = Q[j]
    new = np.cumsum(used) - 1; Q = np.where(Q[used] >= 0, new[Q[used]], -1); return P[used], Q


def thick(P, Q, r_trunk, tip, e):
    """Pipe model: what a branch carries makes it thick."""
    a = np.zeros(len(P)); kids = np.bincount(Q[Q >= 0], minlength=len(P)); a[kids == 0] = 1; order = np.argsort(-depth(Q))
    for i in order:
        if Q[i] >= 0: a[Q[i]] += a[i]
    m = a[Q < 0].max(); return tip * (r_trunk / tip) ** (np.log(np.maximum(a, 1)) / np.log(m)) ** e, a


def depth(Q):
    d = np.zeros(len(Q), int)
    for i in range(len(Q)): d[i] = d[Q[i]] + 1 if Q[i] >= 0 and Q[i] < i else 0
    return d


def chains(P, Q, R, load):
    """Every branch from its fork to its tip, the heaviest child goes on, the others begin new ones."""
    kids = [[] for _ in P]; [kids[q].append(i) for i, q in enumerate(Q) if q >= 0]; out = []; todo = [(int(i), -1) for i in np.nonzero(Q < 0)[0]]
    while todo:
        i, of = todo.pop(); c = [of, i] if of >= 0 else [i]
        while kids[i]: k = sorted(kids[i], key=lambda j: -load[j]); todo += [(j, i) for j in k[1:]]; i = k[0]; c.append(i)
        p = P[c].copy(); w = R[c].copy()
        if of >= 0: w[0] = min(w[0], w[1] * 1.25)
        for _ in range(2): p[1:-1] = .5 * p[1:-1] + .25 * (p[:-2] + p[2:])
        out.append((c, p, w))
    return out


def sky(C, area, mid, rad, open_=.30):
    """How much of the sky a place sees through the leaves around it, and the way out of the leaves there."""
    h = max(rad / 16, .05); lo = C.min(0) - 3 * h; n = np.ceil((C.max(0) - lo) / h).astype(int) + 4; g = np.zeros(n); np.add.at(g, tuple(((C - lo) / h).astype(int).T), area / h ** 3); g = gaussian_filter(g, .8); at = lambda X: map_coordinates(g, ((X - lo) / h - .5).T, order=1, mode="constant"); i = np.arange(40) + .5; z = 1 - 1.35 * i / 40; a = i * 2.39996; D = np.c_[np.sqrt(1 - z ** 2) * np.cos(a), np.sqrt(1 - z ** 2) * np.sin(a), z]; w = np.where(z > 0, .35 + z, .12); T = np.zeros(len(C))
    for d, k in zip(D, w): s = sum(at(C + d * h * q) for q in np.arange(1.2, 26, 1.0)) * h; T += k * np.exp(-.42 * s)
    G = gaussian_filter(g, max(.55 / h * rad / 5, 1.2)); grad = np.stack([map_coordinates(x, ((C - lo) / h - .5).T, order=1) for x in np.gradient(G)], 1); return T / w.sum(), -unit(grad)


def shoots(r, P, Q, R, load, S, L0, n):
    """Where the photographed shoots start and where they point: on all thin wood, most of them near the tips."""
    ok = np.nonzero((load <= S.get("bears", 5)) & (Q >= 0))[0]; w = 1 / (load[ok] ** .5); i = r.choice(ok, n, p=w / w.sum()) if n > len(ok) else r.choice(ok, n, replace=False, p=w / w.sum()); ax = unit(P[i] - P[Q[i]]); foot = P[Q[i]] + (P[i] - P[Q[i]]) * r.uniform(.2, 1, (n, 1)); side = unit(np.cross(ax, r.normal(0, 1, (n, 3)))); tip = (load[i] == 1)[:, None] & (r.random((n, 1)) < .5); D = unit(ax * np.where(tip, 1.2, .55) + side * np.where(tip, .35, .85) + UP * S["hang"] + r.normal(0, .15, (n, 3))); return foot, D, L0 * r.uniform(.72, 1.22, n)


def cards(r, cells, use, foot, D, L, N, V, colour, trans, mid, level, order, share, steps, lie, tint):
    """Folded, bent cards; far away fewer and larger ones, always the same shoots."""
    n = len(foot); k = max(8, int(n * share)); s = np.sort(order[:k]); foot, D, N, V = foot[s], D[s], N[s], V[s]; L = L[s] * (n / k) ** .42; tint = tint[s]; up = unit(UP * lie + N * .5 + r.normal(0, .45, (k, 3))); m = unit(up - D * (up * D).sum(1, keepdims=True)); b = np.cross(D, m); fold, pick, flip = r.uniform(.15, .45, k), r.integers(len(use), size=k), r.integers(0, 2, k) * 2 - 1; out = []; at = 0; three = level == 0
    for q, i in enumerate(use):
        w = np.nonzero(pick == q)[0]
        if not len(w): continue
        v, lo, hi = cells[i].edge[steps]; uv = np.array([[x, y] for y, l, h in zip(v, lo, hi) for x in ((l, .5, h) if three else (l, h))]); c = 3 if three else 2; f = np.array([t for j in range(steps) for e in range(c - 1) for t in ((c * j + e, c * j + e + 1, c * j + e + c + 1), (c * j + e, c * j + e + c + 1, c * j + e + c))]); x, y = (uv[:, 0] - .5)[None, :, None] * flip[w][:, None, None], uv[:, 1][None, :, None]; g = lambda A: A[w][:, None]; nv = len(uv)
        off = g(L[:, None]) * (g(D) * y + g(b) * x + g(m) * (np.abs(x) * fold[w][:, None, None] - .16 * y ** 2)); nr = unit(g(N) + .55 * (off - g(L[:, None] * D) * .5) / g(L[:, None])); vis = g(V[:, None]) * (.58 + .52 * y)      # the foot of a shoot lies in the shade of the others
        out.append(((g(foot) + off).reshape(-1, 3), nr.reshape(-1, 3), np.c_[vis.reshape(-1), np.full(len(w) * nv, trans)], np.repeat(np.array(colour) * tint[w], nv, 0), np.tile(np.c_[(i % GRID + uv[:, 0]) / GRID, (i // GRID + 1 - uv[:, 1]) / ROWS], (len(w), 1)), (f[None] + at + np.arange(len(w))[:, None, None] * nv).reshape(-1, 3), np.repeat(s[w], nv))); at += len(w) * nv
    return [np.concatenate(q) for q in zip(*out)]


TIP = (.42, .33, .30)                                                                        # thin wood of a birch is brown, not white
# the shape of a crown. leader: how high the trunk goes on; fork: height of the lowest branch; rise: branches bend upwards; hang: shoots point down (< 0) or up; load: exponent of the thickness; leaf: length of a shoot in metres, number of shoots near by
OAK = dict(ragged=.22, base=.24, belly=.42, top=2.0, foot=.60, lobes=.22, heaps=22, gaps=.26, hollow=.80, leader=.42, lean=.02, wind=.010, keep=.35, rise=.03, rough=.20, trunk=.021, tip=.005, power=1.12, hang=.05, leaf=(.60, 2300), lie=.6)
SHAPES = dict(
    oak=OAK,
    holm={**OAK, **dict(ragged=.32, base=.20, belly=.45, foot=.70, heaps=20, gaps=.30, leaf=(.47, 2350), trunk=.026, leader=.34, lobes=.16)},
    olive={**OAK, **dict(base=.24, belly=.50, foot=.60, heaps=15, gaps=.34, leaf=(.46, 1900), trunk=.040, leader=.24, fork=.18, lobes=.28, hang=.0, wind=.03, rough=.28, bears=8)},
    birch={**OAK, **dict(clear=.45, ragged=.22, base=.20, belly=.36, top=1.35, foot=.45, lobes=.18, heaps=34, gaps=.32, hollow=.35, leader=.95, lean=.022, wind=.006, keep=.55, rise=.26, rough=.14, trunk=.0088, tip=.003, power=1.25, hang=-.95, leaf=(.42, 3000), lie=.0, bears=10)},
    birchling={**OAK, **dict(clear=.10, ragged=.40, base=.14, belly=.34, top=1.3, foot=.50, lobes=.24, heaps=20, gaps=.46, hollow=.15, leader=.93, lean=.035, wind=.012, keep=.60, rise=.34, rough=.15, trunk=.0066, tip=.0032, power=.95, hang=-.45, leaf=(.36, 1350), lie=.2, bears=8, wants=1500, fork=.10, pale=.024, cut=(.0050, .0105, .022), sides=((10, 7, 5, 3), (7, 5, 3, 3), (4, 3, 0, 0)))},      # a young one: a thin brown stem, white only at the foot, limbs that can be seen, light through all of it
    alder={**OAK, **dict(ragged=.34, base=.17, belly=.50, top=2.0, foot=.55, lobes=.26, heaps=24, gaps=.32, hollow=.62, leader=.50, fork=.16, lean=.025, wind=.013, keep=.45, rise=.14, rough=.20, trunk=.0145, tip=.004, hang=-.05, leaf=(.50, 2900), lie=.5, bears=7)},
    rowan={**OAK, **dict(base=.16, belly=.52, foot=.45, heaps=16, gaps=.26, hollow=.60, leader=.50, stems=2, splay=.16, rise=.20, trunk=.013, tip=.004, hang=.05, leaf=(.40, 900), lie=.55, wants=1300, bears=6)},
    thicket={**OAK, **dict(ragged=.74, base=.04, belly=.42, top=1.35, foot=.80, heaps=12, gaps=.44, hollow=.40, lobes=.46, leader=.60, stems=5, splay=.50, rise=.18, rough=.24, trunk=.011, tip=.0035, hang=.20, leaf=(.28, 1050), lie=.45, wants=1500, bears=6, fork=.04)},
    young={**OAK, **dict(ragged=.40, base=.10, belly=.40, top=1.5, foot=.45, heaps=9, gaps=.24, hollow=.30, leader=.92, stems=1, keep=.5, rise=.25, trunk=.011, tip=.003, hang=.10, leaf=(.20, 200), lie=.4, wants=420, bears=8, fork=.06)},
    acacia={**OAK, **dict(fan=1, shares=(1, .70, .62), base=.6, leader=.27, fork=.62, keep=.55, rise=.02, rough=.16, trunk=.026, tip=.0045, power=.95, hang=.04, leaf=(.46, 3300), lie=1.9, wants=2200, step=.034, fine=(1, 1, 1), bears=8, sides=((10, 7, 5, 3), (7, 5, 3, 0), (5, 3, 3, 0)), cut=(.0115, .020, .026))},
    jungle={**OAK, **dict(base=.44, belly=.40, foot=.55, heaps=26, gaps=.28, hollow=.75, leader=.66, fork=.36, lean=.015, wind=.012, trunk=.0135, tip=.007, hang=.10, leaf=(.98, 2700), lie=.8, rise=.10)})


def tree(name, S, H, R, seed, cells, use, colour, trans, bark, shares=(1, .42, .26), sides=((12, 8, 6, 4), (7, 5, 3, 0), (4, 3, 0, 0)), cut=(.0115, .024, .038)):
    """-> for each level: parts (material, place, normal, light, colour, uv, roughness, triangles, flexibility). R: nothing sticks out further from the foot. colour: one for all, or a function of the places that gives one to each shoot."""
    sides, cut, shares = S.get("sides", sides), S.get("cut", cut), S.get("shares", shares); r = np.random.default_rng(seed); P, Q = grow(r, H, R, S); L0, n = S["leaf"]; n = int(n * np.clip(H / 3, .55, 1)); f = (H - .22 * L0) / P[:, 2].max(); P = P * (1, 1, f); R_, load = thick(P, Q, S["trunk"] * H, S["tip"], S["power"]); foot, D, L = shoots(r, P, Q, R_, load, S, L0, n); trunk = P[np.nonzero(Q == np.arange(-1, len(Q) - 1))[0]]; trunk = trunk[:np.argmax(trunk[:, 2]) + 1]; clear = S.get("clear", 0) * np.clip(1.6 - 1.6 * foot[:, 2] / H, 0, 1)
    if S.get("clear"): off = foot[:, :2] - np.c_[np.interp(foot[:, 2], trunk[:, 2], trunk[:, 0]), np.interp(foot[:, 2], trunk[:, 2], trunk[:, 1])]; ok = np.linalg.norm(off, axis=1) > clear; foot, D, L = foot[ok], D[ok], L[ok]; n = len(foot)        # the lower trunk is seen between the shoots, not cut to pieces by them
    if "fan" in S: ok = foot[:, 2] > .71 * H; foot, D, L = foot[ok], D[ok], L[ok]; n = len(foot)        # under the plates of a thorn tree there is only bare wood
    far = np.quantile(np.hypot(*(foot + D * L[:, None]).T[:2]), .998); f = np.array([R * .97 / far, R * .97 / far, 1]); P = P * f; foot = foot * f; B = chains(P, Q, R_, load)
    C = foot + D * L[:, None] * .5; cover = np.mean([cells[i].cover for i in use]); mid = np.array([*C[:, :2].mean(0), np.quantile(C[:, 2], .35)]); V, N = sky(C, cover * L ** 2, mid, R); N = unit(N + .35 * unit(C - mid)); V = np.clip(.12 + 1.08 * V, .12, 1); order = r.permutation(n); col = colour(r, C) if callable(colour) else np.array(colour) * r.uniform(.80, 1.20, (n, 1)) * (1 + r.normal(0, .05, (n, 3))); tint = col * (.86 + .24 * np.clip((V[:, None] - .3) / .5, 0, 1)); tex, tile, factor, second = (*bark, None)[:4]; say = f"{name} branches {len(B)} light {np.round(np.quantile(V, (.1, .5, .9)), 2)}"
    lods = []; thin = min(1, H / 3.5); fine = S.get("fine", (2, 2, 1))
    for level in range(3):
        out = [[] for _ in range(5)]; at = 0
        for c, p, w in B:
            keep = w > (.006 if Q[c[0]] < 0 else max(cut[level] * thin, .0048)); k = int(keep.sum())
            if k < 2: continue
            p, w = p[:k + 1], w[:k + 1].copy(); big = w[min(1, len(w) - 1)] / thin; s = sides[level][0 if big > .09 else 1 if big > .045 else 2 if big > .018 else 3] or 3 * (Q[c[0]] < 0)
            if not s: continue
            if Q[c[0]] < 0: w = w * (1 + .60 * np.exp(-p[:, 2] / (.022 * H)))
            if len(p) > 3: j = np.unique(np.r_[np.arange(0, len(p) - 1, (1, 2, 4)[level] if s < 12 else (1, 1, 3)[level]), len(p) - 1]); p, w = p[j], w[j]
            w[-1] *= .4 if k < len(c) else 1; q = list(tube(p, w, s, factor, tile)); q[2] = q[2] * (np.repeat(TIP + (1 - np.array(TIP)) * np.clip((w - S.get("pale", .012)) / .030, 0, 1)[:, None], s + 1, 0) if tex == 1 else 1); [out[i].append(x + at if i == 4 else x) for i, x in enumerate(q)]; at += len(q[0])
        v, nr, c, uv, F = (np.concatenate(x) for x in out); seen = np.clip(cKDTree(C).query(v, k=6)[1], 0, n - 1); vis = np.where(v[:, 2] < np.quantile(C[:, 2], .01), .72, np.clip(V[seen].mean(1) * 1.05, .2, .9)) * np.clip(.55 + v[:, 2] / 1.2, 0, 1); code = np.full(len(v), tex)
        if second is not None: code = code + 8 * np.round(31 * np.clip(1.15 - v[:, 2] / (.10 * H) + .5 * np.sin(v[:, 2] * 7 + 2 * np.arctan2(nr[:, 1], nr[:, 0])), 0, 1)).astype(int)
        m = dict(mat="bark", tex=tex); m.update({} if second is None else dict(tex2=second)); parts = [(m, v, nr, np.c_[vis, code / 255], c, uv, np.full(len(v), .85), F, 0 * vis)]
        q = cards(np.random.default_rng(seed * 10 + level), cells, use, foot, D, L, N, V, 1.0, trans, mid, level, order, shares[level], fine[level], S["lie"], tint); v = q[0]; flex = np.clip(np.linalg.norm(v[:, :2], axis=1) / R, 0, 1) * .45 + .35 * np.clip(v[:, 2] / H, 0, 1); parts.append((dict(mat="card"), v, q[1], np.clip(q[2], 0, 1), srgb(q[3]), q[4], np.full(len(v), .55), q[5], flex)); lods.append(parts); say += f" {sum(len(p[7]) for p in parts)}"
    print(say, flush=True); return lods


# Which old plant becomes what: shape, seed, cells of the page, light that goes through the leaves, bark (layer of bark.py, metres of one picture, factor, second layer at the foot). The bushes and birches keep the colours of the old leaves, leaf by leaf
GREY, BUSHY, PLATES, WHITE = (2, (.9, 1.0), (.95, .94, .90)), (2, (.9, 1.0), (.70, .62, .53)), (4, (1.6, 2.0), (.86, .86, .84)), (1, (.42, .5), (.80, .81, .78), 2)
VEG_KINDS = {**{f"birch_{c}": ("birch", s, (0, 1), .45, WHITE) for c, s in zip("abc", (4, 5, 16))}, "birch_d": ("birchling", 27, (0, 1), .45, WHITE), "small_birch_a": ("thicket", 9, (0, 1), .45, BUSHY), "small_birch_b": ("thicket", 19, (0, 1), .45, BUSHY), "rowan_a": ("rowan", 7, (4, 5), .45, BUSHY), "rowan_b": ("rowan", 17, (4, 5), .45, BUSHY),
             "shrub_a": ("thicket", 8, (2, 3), .45, BUSHY), "shrub_b": ("thicket", 18, (2, 3), .45, BUSHY), "shrub_c": ("thicket", 28, (2, 3), .45, BUSHY), "sapling_a": ("young", 10, (2, 3), .45, BUSHY), "sapling_b": ("young", 20, (0, 1), .45, BUSHY), "sapling_c": ("young", 30, (2, 3), .45, BUSHY)}
ILEX, OLEA, ROBUR = ((34,), (.080, .098, .036), .20, PLATES), ((35,), (.119, .133, .083), .22, PLATES), ((6, 7), (.115, .142, .045), .30, PLATES)
SOUTH = {"olive_a": ("holm", 2, *ILEX), "olive_b": ("olive", 9, *OLEA), "olive_c": ("oak", 21, *ROBUR), "olive_d": ("olive", 5, *OLEA), "olive_e": ("holm", 13, *ILEX), **{f"acacia_{c}": ("acacia", s, (32, 33), (.074, .086, .034), .32, PLATES) for c, s in zip("abcde", (5, 12, 17, 8, 26))}, **{f"jungle_{c}": ("jungle", s, (36, 37), (.062, .083, .030), .40, (2, (1.4, 1.8), (.70, .66, .59))) for c, s in zip("abcde", (4, 11, 23, 7, 31))}}
ALDER = {f"alder_{c}": (b, "alder", s, (2, 3), (.40, .33, .040), .42, GREY) for c, b, s in zip("abc", ("birch_a", "birch_b", "birch_c"), (6, 15, 25))}      # new ones, as high, as wide and of the same mean colour as these birches: a road can take one for the other
u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); half2 = lambda q: q[:, 16:20].copy().view("<f2").reshape(-1, 2).astype(float)


class Old:
    """A pack as plain arrays."""
    def __init__(s, path): s.meta, a = read_pack(path); s.vb, s.ib = a["vb"].reshape(-1, 20), a["ib"]
    def part(s, p): return s.vb[s.ib[p["first"]:p["first"] + p["count"]]]
    def place(s, m, q): return np.array(m["lo"]) + np.array(m["size"]) * (q[:, :6].copy().view("<u2").reshape(-1, 3) / 65535)
    def corners(s, m, p, cell, card=101):
        """The triangles of a part as shoot.cpp reads them."""
        q = s.part(p); leaf = p["mat"] == "card"; uv = half2(q); return np.c_[s.place(m, q), oct_decode(q[:, 8:10].copy().view(np.int8) / 127.0), lin(q[:, 12:15] / 255.0), q[:, 10] / 255.0, q[:, 11] / 255.0 * leaf, q[:, 15] / 255.0, cell(uv) if leaf else uv, np.full(len(q), card) if leaf else q[:, 11] & 7, 0 * uv[:, 0] if leaf else (q[:, 11] >> 3) / 31.0]


class New:
    """A pack that is being written."""
    def __init__(s): s.vb, s.ib, s.nv, s.ni = [], [], 0, 0
    def put(s, v, f): first = s.ni; s.vb.append(v); s.ib.append((f + s.nv).astype(np.uint32).ravel()); s.nv += len(v); s.ni += f.size; return dict(first=first, count=int(f.size))
    def keep(s, old, m):
        for l in m["lods"]:
            for p in l["parts"]: u, j = np.unique(old.ib[p["first"]:p["first"] + p["count"]], return_inverse=True); p.update(s.put(old.vb[u], j.reshape(-1, 3)))
    def tree(s, m, lods, until):
        """The levels of a new tree. Returns them as an old plant so that its picture can be taken."""
        A = np.concatenate([p[1] for l in lods for p in l]); lo = A.min(0) - .02; size = np.ptp(A, 0) + .04; m["lo"], m["size"] = [[round(float(x), 5) for x in q] for q in (lo, size)]; m["lods"] = []
        for parts, t in zip(lods, until):
            l = dict(tris=sum(len(p[7]) for p in parts), until=t, parts=[])
            for q, v, nr, light, c, uv, rough, F, flex in parts: l["parts"].append({**q, "zlo": round(float(v[:, 2].min()), 3), "zhi": round(float(v[:, 2].max()), 3), **s.put(interleave(unorm(np.c_[(v - lo) / size, flex], 16), snorm(oct_encode(nr), 8), u8(light), u8(np.c_[c, rough]), uv.astype("<f2")), F)})
            m["lods"].append(l)
    def seen(s): o = Old.__new__(Old); o.vb, o.ib = np.concatenate(s.vb), np.concatenate(s.ib); return o
    def save(s, path, meta): write_pack(path, meta, dict(vb=np.concatenate(s.vb), ib=np.concatenate(s.ib)), dict(vb="vertex", ib="index")); print(path, s.nv, "vertices", s.ni // 3, "triangles")


CELLS = {}
def job(a):
    name, kind, H, R, seed, use, colour, trans, bark = a
    if isinstance(colour, tuple) and len(colour) == 2:                                    # the old leaves: the colour of one of those around this place, drawn towards the most common hue of the plant (a bush is not a bunch of flowers), with their brightness evened out a little
        P, c = colour; lum = c @ (.2126, .7152, .0722); hue = c / lum[:, None]; c = (.35 * hue + .65 * np.median(hue, 0)) * lum[:, None]; t = cKDTree(P / (R, R, H)); colour = lambda r, C: (lambda q: q * ((c @ (.2126, .7152, .0722)).mean() / (q @ (.2126, .7152, .0722)))[:, None] ** .6)(c[t.query(C / (R, R, H), k=12)[1][np.arange(len(C)), r.integers(12, size=len(C))]])
    return tree(name, SHAPES[kind], H, R, seed, CELLS, use, colour, trans, bark, (1, .42, .26) if name in SOUTH or name in ALDER else (1, .38, .14))      # the forest pack draws its last level only in reflections


def main(twigs, work):
    D = np.load(os.path.join(twigs, "twigs.npz")); base, nrm = D["base"], D["nrm"]; n = base.shape[1] // GRID; CELLS.update({i: Cell(base[i // GRID * n:(i // GRID + 1) * n, i % GRID * n:(i % GRID + 1) * n, 3] / 255.0, i) for i in sorted({i for k in (VEG_KINDS, SOUTH) for q in k.values() for i in q[2]})}); far = lambda m: float(np.abs(np.r_[m["lo"][:2], np.add(m["lo"][:2], m["size"][:2])]).max())
    veg, south = Old(os.path.join(work, "veg.raw0")), Old(os.path.join(work, "trees.raw0")); V, S = veg.meta["variants"], south.meta["variants"]; jobs = []
    for name, (kind, seed, use, trans, bark) in VEG_KINDS.items(): m = V[name]; q = np.concatenate([veg.part(p) for p in m["lods"][0]["parts"] if p["mat"] == "card"]); jobs.append((name, kind, m["height"], far(m), seed, use, (veg.place(m, q)[::3], lin(q[::3, 12:15] / 255.0)), trans, bark))
    for name, (kind, *q) in SOUTH.items(): jobs.append((name, kind, S[name]["height"], far(S[name]), *q))
    for name, (like, kind, *q) in ALDER.items(): m = V[like]; S[name] = dict(kind="alder", height=m["height"], radius=m["radius"], far=400, vary=m["vary"]); jobs.append((name, kind, m["height"], far(m), *q))
    with Pool(3) as p: made = dict(zip([j[0] for j in jobs], p.map(job, jobs, 1)))
    # the forest pack: all other plants stay as they are
    o = New()
    for name, m in V.items(): o.tree(m, made[name], [l["until"] for l in m["lods"]]) if name in VEG_KINDS else o.keep(veg, m)
    veg.meta["doc"] = "docs/vegetation.md"; o.save(os.path.join(work, "veg.raw"), veg.meta); new = o.seen(); cut = n * GRID; half = lambda a: a.reshape(len(a) // 2, 2, len(a) // 2, 2, -1).mean((1, 3)); b, k = base[:cut] / 255.0, nrm[:cut] / 255.0; al = np.maximum(half(b[..., 3:]), 1e-4); np.dstack([half(lin(b[..., :3]) * 2.5 * b[..., 3:]) / al, half(b[..., 3:]), half((k[..., :2] * 2 - 1) * b[..., 3:]) / al, half(k[..., 2:] * b[..., 3:]) / al]).astype("<f4").tofile(os.path.join(work, "page.bin")); page = {k: np.asarray(Image.open(os.path.join(work, "old_" + k + ".avif"))).copy() for k in ("base", "nrm", "ao")}
    with Pool(3) as p: shots = p.starmap(shoot, [(work, name, veg.meta["impostors"][V[name]["impostor"]], np.concatenate([new.corners(V[name], p_, lambda uv: uv * (1, ROWS / GRID)) for p_ in V[name]["lods"][0]["parts"]])) for name in VEG_KINDS], 1)
    for name, R in zip(VEG_KINDS, shots):
        I = veg.meta["impostors"][V[name]["impostor"]]; w, h = I["w"] // 4, I["h"] // 2; y, x = I["page"] * veg.meta["impostorPage"] + I["y"], I["x"]
        for j, q in enumerate(R):
            r = np.s_[y + (j >> 2) * h:y + (j >> 2) * h + h, x + (j & 3) * w:x + (j & 3) * w + w]
            for k in page: page[k][r] = q[k]
    for k, q in (("base", 85), ("nrm", 82), ("ao", 82)): Image.fromarray(page[k]).save(os.path.join(work, f"imp_{k}.avif"), quality=q, subsampling="4:4:4", speed=6)
    # the trees of the south and the alders: all pictures are taken again
    o = New(); need = sorted({int(i) for q in [*SOUTH.values()] for i in q[2]} | {12, 13, 38, 39} | {2, 3}); sheet(dict(base=base, nrm=nrm), need, work)
    def cell(uv): q = uv * (GRID, ROWS); mid = np.repeat(np.floor(q.reshape(-1, 3, 2).mean(1)), 3, 0); at = np.searchsorted(need, mid[:, 1] * GRID + mid[:, 0]); return (q - mid + np.c_[at % 4, at // 4]) / 4
    for name, m in S.items(): o.tree(m, made[name], (16, 36, 80)) if name in made else o.keep(south, m)
    new = o.seen(); shots = []
    for i, (name, m) in enumerate(S.items()): A = np.concatenate([new.corners(m, p, cell, 100 + (name in made)) for p in m["lods"][0]["parts"]]); m["impostor"] = i; shots.append((name, m["size"][2], float(np.hypot(A[:, 0], A[:, 1]).max()), m["lo"][2], A))
    south.meta["impostors"] = pictures(work, shots); o.save(os.path.join(work, "trees.raw"), south.meta)


def shoot(work, name, I, A):
    """Eight views, in the frames of the old pictures."""
    w, h = I["w"] // 4, I["h"] // 2; f = os.path.join(work, name); A = A.astype("<f4")
    with open(f + ".in", "wb") as o: o.write(np.array([len(A) // 3, w, h, 4], "<i4").tobytes() + np.array([I["size"][0] / 2, I["lo"][2], I["size"][2] / h, I["azimuth0"]], "<f4").tobytes() + A.tobytes())
    subprocess.run([os.path.join(work, "shoot"), f + ".in", os.path.join(work, "page.bin"), os.path.join(work, "bark.bin"), f + ".out"], check=True); R = np.fromfile(f + ".out", "<f4").reshape(8, h, w, 11); os.remove(f + ".in"); os.remove(f + ".out"); out = []
    for q in R: e = edt(q[..., 10] < .06, return_distances=False, return_indices=True); a = q[..., 10].copy(); q = q[e[0], e[1]]; a = firm(a, q[..., 7]); out.append(dict(base=u8(np.dstack([srgb(np.clip(q[..., :3], 0, 1)), a])), nrm=u8(np.dstack([unit(q[..., 3:6]) * .5 + .5, q[..., 9] / I["size"][0] + .5])), ao=u8(q[..., 6:9])))
    print(name, w, h, "cover", round(float(R[..., 10].mean()), 2), flush=True); return out


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
