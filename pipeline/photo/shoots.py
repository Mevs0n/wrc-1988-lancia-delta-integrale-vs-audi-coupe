"""Leafy shoots of broad-leaved trees for the page of twigs.py: what a card shows is the last half metre of a branch, with its thin wood, its leaves in their real size, gaps between them, and light and shade. Replaces the cells of birch, alder, oak, evergreen oak and thorn tree; every other cell of the page stays as it is, because roads of their own hold copies of plants that point to it.

    python pipeline/photo/shoots.py SOURCES TWIGS OUT       SOURCES as in twigs.py, and shrub_01, searsia_lucida, tree_small_02 (Poly Haven, CC0); TWIGS = folder with twigs.npz; OUT gets the new twigs.npz and twig_*.avif"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N
SOURCES, OLD, OUT = sys.argv[1:4]; sys.argv = ["twigs.py", SOURCES, OUT]
import twigs as T
from twigs import CELL, C, LUM, srgb, source, cut, sizes, bend, along, Twig
rng = T.rng = np.random.default_rng(1988)


def lobed(s, n, deep):
    """The outline of an oak leaf, cut out of a photographed leaf with a whole rim: n rounded lobes on each side, narrow at the stalk, broadest above the middle."""
    h, w = s.shape[:2]; a = s[..., 3]; rows = np.nonzero(a.max(1) > .5)[0]; out = s.copy(); y0, y1 = rows[0], rows[-1]; ph = rng.uniform(-.2, .2, 2)
    for y in range(y0, y1 + 1):
        x = np.nonzero(a[y] > .5)[0]
        if len(x) < 3: continue
        t = (y1 - y) / (y1 - y0); mid = (x[0] + x[-1]) / 2; half = (x[-1] - x[0]) / 2; X = np.arange(w)
        for side, p in ((-1, ph[0]), (1, ph[1])):
            wave = abs(np.sin(np.pi * (t * n + p))) ** .55; keep = half * (1 - deep * (1 - wave) * np.clip(t * 6, 0, 1)) * (.42 + .62 * np.clip(t * 1.5, 0, 1)); o = (X - mid) * side; out[y, :, 3] *= np.where(o > 0, np.clip(keep - o + .5, 0, 1), 1)
    return out


def shoot(leaves, size, step, side, stem, spread=.95, droop=0.0, long=.86, thick=.0040, tilt=.55, bare=.10, bunch=0.0, sides=(.34, .16), weights=None, loose=0.0, miss=0.0):
    """One shoot: a bent axis with thinner ones left and right, leaves on all of them. droop bends every axis the same way (what hangs), bunch gathers the leaves at the tips as an oak does."""
    t = Twig(); lean = rng.choice((-1, 1)); main = bend((.5, .0), rng.uniform(-.10, .10), long, lean * (rng.uniform(.15, .45) + droop)); axes = [(main, bare, thick)]
    for i in range(side):                                                  # in pairs with air between them: seen from afar a shoot must not become one round blob
        u = .10 + .78 * (i // 2 * 2 + (i % 2) * .7 + rng.uniform(.1, .5)) / side; p, a = along(main, u); d = 1 if i % 2 else -1; axes.append((bend(p, a + d * rng.uniform(.55, 1.0), (sides[0] - sides[1] * u) * rng.choice((.62, 1.0, 1.35)) * rng.uniform(.9, 1.15) * 1.25, -d * rng.uniform(.1, .6) + lean * droop), .16, thick * .55))
    q = np.concatenate([a[0] for a in axes]); f = min(1, .49 / (np.abs(q[:, 0] - .5).max() + .75 * size), .99 / (q[:, 1].max() + .8 * size)); axes = [((q - (.5, 0)) * f + (.5, 0), b, r) for q, b, r in axes]; main = axes[0][0]; size, step = size * f, step * f      # nothing is cut off at the border of the cell
    jobs = []
    for q, first, _ in axes:
        l = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); n = max(2, int(l * (1 - first) / step))
        for i in range(n + 1):
            u = first + (1 - first) * (i / n) ** (1 / (1 + bunch)); p, a = along(q, min(u, .999)); d = 1 if i % 2 else -1; jobs.append((p, a + (rng.normal(0, .2) if i == n else d * rng.normal(spread, .25) * (1 - .35 * u)), size * rng.uniform(.62, 1.16)))
    jobs = [(p + rng.normal(0, loose, 2) * (.4, 1)[j % 2], a + rng.normal(0, loose * 9), l) for j, (p, a, l) in enumerate(jobs) if rng.random() > miss]      # leaves on stalks, some missing: small in the picture a shoot is a cloud with holes, not a hand with fingers
    order = rng.permutation(len(jobs)); half = len(order) // 2
    def put(i, low):                                                       # the lower half is darker: it lies in the shade of the upper one
        p, a, l = jobs[i]; T_ = rng.normal(0, tilt); t.leaf(leaves[rng.choice(len(leaves), p=weights)], p, l, a, T_, rng.normal(0, tilt * .8), rng.uniform(.70, 1.22) * (.80 if low else 1), rng.uniform(.75, 1.2), .50, rng.uniform(.85, 1.05), .55)
    [put(i, True) for i in order[:half]]
    for q, _, r in axes[1:]: t.stem(q, r, r * .45, stem)
    t.stem(main, thick, thick * .40, stem); [put(i, False) for i in order[half:]]; return t.done()


def main():
    s1 = source("shrub_01", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); m = lambda S, B, **k: [sizes(cut(S, q, **k)) for q in B]; box = lambda *v: tuple(int(x * 4.096) for x in v)
    # boxes read off the pages, in 500ths
    toothed = m(s1, [box(220, 5, 345, 205), box(370, 65, 443, 185), box(100, 205, 240, 405), box(355, 195, 465, 385)])
    sl = source("searsia_lucida", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); ts = source("tree_small_02", "_leaves_alpha.png", "_leaves_diff_2k.jpg", "_leaves_nor_gl_2k.jpg"); it = source("island_tree_01", "_leaves_alpha.png", "_leaves_diff_2k.jpg", "_leaves_nor_gl_2k.jpg")
    broad = [(338, 42, 692, 804), (740, 62, 990, 740), (1422, 42, 1672, 848), (444, 1180, 728, 2047), (866, 1234, 1150, 2047)]; oak = [sizes(lobed(cut(it, q), n, d)) for q, n, d in zip(broad[:3] + broad[3:], (4, 5, 4, 5, 4), (.50, .46, .52, .48, .50))]
    o = source("shrub_02", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); olive = m(o, [(1066, 598, 1390, 1858), (1364, 840, 1728, 1686), (1588, 720, 1930, 1676)]); ilex = m(it, broad)
    grey, brown = (.62, .52, .45), (.40, .27, .25)
    new = {0: shoot(toothed, .078, .0165, 9, brown, 1.1, droop=.35, thick=.0028, sides=(.50, .20), loose=.034, miss=.22), 1: shoot(toothed, .074, .0160, 9, brown, 1.1, droop=.55, thick=.0026, sides=(.52, .20), loose=.036, miss=.22),
           2: shoot(toothed, .100, .0175, 8, brown, 1.1, thick=.0045, sides=(.46, .18), loose=.032, miss=.15), 3: shoot(toothed, .096, .0170, 8, brown, 1.1, thick=.0045, sides=(.48, .18), loose=.034, miss=.15),
           6: shoot(oak, .122, .0165, 8, grey, 1.1, bunch=.6, thick=.0055, sides=(.46, .18), loose=.030, miss=.12), 7: shoot(oak, .116, .0165, 8, grey, 1.1, bunch=.6, thick=.0055, sides=(.48, .18), loose=.032, miss=.12),
           34: shoot(ilex, .084, .0110, 7, grey, 1.15, thick=.0045, sides=(.46, .18), loose=.032, miss=.12), 35: shoot(olive + ilex[1:3], .092, .0110, 7, grey, .85, thick=.0045, sides=(.46, .18), loose=.028, miss=.12),
           32: shoot(ilex, .062, .0085, 9, grey, 1.15, long=.92, thick=.0034, bare=.16, sides=(.52, .20), loose=.004, miss=.03), 33: shoot(ilex, .058, .0082, 9, grey, 1.15, long=.92, thick=.0032, bare=.16, sides=(.54, .22), loose=.004, miss=.03)}      # a thorn tree is the exception: feathers of tiny leaflets with sky between them, which stay feathers from afar
    D = np.load(os.path.join(OLD, "twigs.npz")); base, nrm = D["base"].copy(), D["nrm"].copy(); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    for i, c in new.items():
        a = c[..., 3] > .02; j = N.distance_transform_edt(~a, return_distances=False, return_indices=True); c2 = c[j[0], j[1]]; c2[..., 3] = c[..., 3]; k = (c2[..., :3] * c2[..., 3:4]).sum((0, 1)) / c2[..., 3].sum(); c2[..., :3] /= k; l = c2[..., :3] @ LUM; c2[..., :3] = l[..., None] + .45 * (c2[..., :3] - l[..., None]); n = c2[..., 4:7] / np.maximum(np.linalg.norm(c2[..., 4:7], axis=-1, keepdims=True), 1e-4)
        r = np.s_[i // 4 * CELL:(i // 4 + 1) * CELL, i % 4 * CELL:(i % 4 + 1) * CELL]; base[r] = u8(np.dstack([srgb(np.clip(c2[..., :3] * .4, 0, 1)), c2[..., 3]])); nrm[r] = u8(np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, c2[..., 7], c2[..., 8]])); print(i, "covers", round(float((c[..., 3] > .42).mean()), 3))
    os.makedirs(OUT, exist_ok=True); np.savez(os.path.join(OUT, "twigs.npz"), base=base, nrm=nrm)
    for a, k in ((base, "twig_base"), (nrm, "twig_nrm")): Image.fromarray(a).save(os.path.join(OUT, k + ".avif"), quality=82, subsampling="4:4:4", speed=6); print(k, os.path.getsize(os.path.join(OUT, k + ".avif")))


if __name__ == "__main__": main()
