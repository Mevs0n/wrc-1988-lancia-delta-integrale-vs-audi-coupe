"""Pictures of twigs, put together from photographed leaves and needles (Poly Haven, CC0): one page of 4 x 10 cells (trees above, undergrowth below them, trees of the south in the last two rows) for the cards of cards.py.

    python pipeline/photo/twigs.py SOURCES OUT          SOURCES = folder with the textures of the Poly Haven models shrub_03, shrub_04, fir_tree_01, pine_tree_01, fern_02, grass_medium_01, jacaranda_tree, shrub_02, island_tree_01 (2k)
Every twig grows upwards from the middle of the lower edge of its cell. twig_base.avif: colour relative to the mean of the leaves x .4 (sRGB), alpha. twig_nrm.avif: normal x (to the right), y (up), translucency, light that its neighbours leave."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N

SRC, OUT = sys.argv[1:3]; CELL, SS = 512, 2; C = CELL * SS; rng = np.random.default_rng(7)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
LUM = np.array([.2126, .7152, .0722])


def source(name, alpha, diff, nor):
    f = lambda k: Image.open(os.path.join(SRC, name, "textures", name + k)); a = np.asarray(f(alpha).convert("L")) / 255.0
    return np.dstack([lin(np.asarray(f(diff).convert("RGB")) / 255.0), a, np.asarray(f(nor).convert("RGB")) / 127.5 - 1]).astype(np.float32)


def cut(S, box, mean=None, turn=0):
    """One leaf of a page: premultiplied colour relative to its mean, alpha, normal. It stands on its stalk."""
    x0, y0, x1, y1 = box; s = S[max(y0 - 4, 0):y1 + 4, max(x0 - 4, 0):x1 + 4].copy(); L, n = N.label(s[..., 3] > .15)
    if n > 1: big = 1 + np.argmax(N.sum(s[..., 3], L, range(1, n + 1))); s[..., 3] *= N.binary_dilation(L == big, iterations=2)
    if turn: s = np.rot90(s, turn).copy(); q = s[..., 4:6].copy(); s[..., 4], s[..., 5] = (-q[..., 1], q[..., 0]) if turn == 1 else (q[..., 1], -q[..., 0])
    a = s[..., 3:4]; m = (s[..., :3] * a).sum((0, 1)) / a.sum() if mean is None else mean; s[..., :3] /= (.35 * m + .65 * m @ LUM * np.array([.72, 1.13, .52]) / (np.array([.72, 1.13, .52]) @ LUM)); return s


def sizes(s):
    """The same leaf in smaller and smaller sizes, for a clean picture at any length."""
    out = [s]
    while min(out[-1].shape[:2]) > 24:
        p = out[-1]; a = p[..., 3:4]; q = np.dstack([p[..., :3] * a, a, p[..., 4:] * a]); h, w = p.shape[0] // 2 * 2, p.shape[1] // 2 * 2; q = q[:h, :w].reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3)); b = np.maximum(q[..., 3:4], 1e-4); out.append(np.dstack([q[..., :3] / b, q[..., 3:4], q[..., 4:] / b]))
    return out


class Twig:
    def __init__(s): s.I = np.zeros((C, C, 8), np.float32); s.I[..., 6] = 1; s.ao = np.ones((C, C), np.float32); s.k = 0     # colour, alpha, normal, translucency
    def leaf(s, L, at, length, angle, roll=0.0, pitch=0.0, bright=1.0, trans=1.0, shade=.45, wide=1.0, worn=0.0):
        """at: foot in the cell (0..1, y up). angle: 0 = up, clockwise. roll, pitch: how far it turns away from the picture plane."""
        full = L[0].shape[0]; f = length * C / full; k = int(np.clip(np.floor(np.log2(max(1 / f, 1))), 0, len(L) - 1)); P = L[k]; h, w = P.shape[:2]; f = length * C / h; fx, fy = f * np.cos(roll) * wide, f * np.cos(pitch); c, n = np.cos(angle), np.sin(angle); ox, oy = at[0] * C, (1 - at[1]) * C
        col = np.nonzero(P[-max(3, h // 40):, :, 3].sum(0) > .1)[0]; foot = col.mean() if len(col) else w / 2
        q = np.array([[-foot * fx, 0], [(w - foot) * fx, 0], [-foot * fx, h * fy], [(w - foot) * fx, h * fy]]); X = q[:, 0] * c + q[:, 1] * n + ox; Y = oy - (-q[:, 0] * n + q[:, 1] * c); x0, x1, y0, y1 = [int(v) for v in (max(X.min() - 1, 0), min(X.max() + 2, C), max(Y.min() - 1, 0), min(Y.max() + 2, C))]
        if x1 <= x0 or y1 <= y0: return
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5; dx, dy = xx - ox, oy - yy; u = (dx * c - dy * n) / fx + foot; v = h - (dx * n + dy * c) / fy; R = np.stack([N.map_coordinates(P[..., j], [v - .5, u - .5], order=1, mode="constant") for j in range(7)], -1)
        a = np.clip(R[..., 3:4], 0, 1); t = np.array([np.sin(roll), np.sin(pitch)]); nx, ny = R[..., 4] + t[0], R[..., 5] + t[1]; X_, Y_ = (u - foot) / (w / 2), 1 - v / h
        if worn:                                                             # no leaf is flat, even and whole: it is curled, its rim and some spots have turned brown, insects were there
            nx, ny = nx + X_ * rng.uniform(.15, .75), ny + (Y_ - .5) * rng.uniform(-.9, .9); q_ = N.gaussian_filter(rng.standard_normal(a.shape[:2]), max(1.5, fx * w * .05)); q_ /= q_.std() + 1e-9; old = np.clip(worn * rng.uniform(0, 1.6) * (np.abs(X_) ** 3 + np.clip(Y_ * 2 - 1, 0, 1) ** 2) + .35 * q_ - .55, 0, 1)[..., None]; R[..., :3] = R[..., :3] * (1 - old) + old * R[..., :3] * (1.05, .62, .55); a = a * (q_ < rng.choice((9, 2.6, 2.1)))[..., None]
        W = np.dstack([R[..., :3] * bright, np.ones_like(a), nx * c + ny * n, -nx * n + ny * c, np.full_like(a, 1) * np.cos(roll) * np.cos(pitch), np.full_like(a, trans)])
        # what lies below gets less light, most of it close to the edge of the upper leaf
        m = np.zeros((C, C), np.float32); m[y0:y1, x0:x1] = a[..., 0]; r = max(2, length * C * .06); z = 4 * int(r) + 2; b = np.s_[max(y0 - z, 0):y1 + z, max(x0 - z, 0):x1 + z]; s.ao[b] *= 1 - shade * N.gaussian_filter(m[b], r); s.ao[y0:y1, x0:x1] = s.ao[y0:y1, x0:x1] * (1 - a[..., 0]) + a[..., 0]
        T = s.I[y0:y1, x0:x1]; al = T[..., 3:4]; na = a + al * (1 - a); s.I[y0:y1, x0:x1] = np.where(na > 1e-4, (W * a + T * al * (1 - a)) / np.maximum(na, 1e-4), T); s.I[y0:y1, x0:x1, 3:4] = na
    def stem(s, pts, w0, w1, colour):
        """A thin branch through points."""
        p = np.array(pts); n = 60; t = np.linspace(0, 1, n); q = np.stack([np.interp(t, np.linspace(0, 1, len(p)), p[:, j]) for j in (0, 1)], 1); yy, xx = np.mgrid[:C, :C]; X, Y = (xx + .5) / C, 1 - (yy + .5) / C; best = np.full((C, C), 9.0); side = np.zeros((C, C))
        for i in range(n - 1):
            a, d = q[i], q[i + 1] - q[i]; r = w0 + (w1 - w0) * t[i]; g = 1.5 * r + 2 / C; bx = np.s_[max(int((1 - max(a[1], q[i + 1][1]) - g) * C), 0):int((1 - min(a[1], q[i + 1][1]) + g) * C) + 1, max(int((min(a[0], q[i + 1][0]) - g) * C), 0):int((max(a[0], q[i + 1][0]) + g) * C) + 1]
            x, y = X[bx] - a[0], Y[bx] - a[1]; l = d @ d + 1e-12; k = np.clip((x * d[0] + y * d[1]) / l, 0, 1); ex, ey = x - k * d[0], y - k * d[1]; e = np.hypot(ex, ey) / r; o = e < best[bx]; best[bx] = np.where(o, e, best[bx]); side[bx] = np.where(o, np.sign(ex * d[1] - ey * d[0]) * np.minimum(e, 1), side[bx])
        m = best < 1; d = q[-1] - q[0]; d = d / np.hypot(*d); grain = 1 + .25 * (N.gaussian_filter(rng.standard_normal((C, C)), 1.5) * 4); v = np.dstack([np.array(colour)[None, None] * np.ones((C, C, 1)) * grain[..., None], np.ones((C, C, 1)), side * d[1], -side * d[0], np.sqrt(np.maximum(1 - side ** 2, .05)), np.zeros((C, C))]); s.I[m] = v[m]; s.ao[m] = 1
    def blade(s, q, wide, colour, shade=.38):
        """A blade of grass along the points q: thin, pointed, folded along its rib. colour(t) from the foot to the tip."""
        n = len(q); g = wide * C * .5 + 2; P = np.stack([q[:, 0] * C, (1 - q[:, 1]) * C], 1); x0, y0 = np.maximum(np.floor(P.min(0) - g - 14), 0).astype(int); x1, y1 = np.minimum(np.ceil(P.max(0) + g + 14), C).astype(int)
        if x1 <= x0 or y1 <= y0: return
        best = np.full((y1 - y0, x1 - x0), 9.0); T, side, nx, ny = (np.zeros_like(best) for _ in range(4))
        for i in range(n - 1):
            a, b = P[i], P[i + 1]; t = i / (n - 1); r = max(wide * C * .5 * min(1, .55 + 3 * t) * (1 - t ** 2.2), .55); bx0, by0 = np.maximum(np.floor(np.minimum(a, b) - r - 1), (x0, y0)).astype(int); bx1, by1 = np.minimum(np.ceil(np.maximum(a, b) + r + 1), (x1, y1)).astype(int)
            if bx1 <= bx0 or by1 <= by0: continue
            yy, xx = np.mgrid[by0:by1, bx0:bx1] + .5; d = b - a; l = d @ d + 1e-9; k = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / l, 0, 1); ex, ey = xx - a[0] - k * d[0], yy - a[1] - k * d[1]; e = np.hypot(ex, ey) / r; w = np.s_[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]; o = e < best[w]; u = d / np.sqrt(l); sd = np.sign(ex * u[1] - ey * u[0])
            for M, v in ((T, t + k / (n - 1)), (side, sd * np.minimum(e, 1)), (nx, u[1] * sd), (ny, u[0] * sd)): M[w] = np.where(o, v, M[w])
            best[w] = np.where(o, e, best[w])
        m = (best < 1).astype(np.float32); w = np.s_[y0:y1, x0:x1]; s.ao[w] *= 1 - shade * N.gaussian_filter(m, 5); s.ao[w] = np.where(m > 0, 1, s.ao[w]); c = colour(T) * (1 + .16 * (np.abs(side) < .22) - .10 * (side > .22))[..., None]; f = .45 * (side != 0); z = np.dstack([c, m, nx * f, ny * f, np.sqrt(1 - f * f), np.ones_like(m)]); s.I[w] = np.where(m[..., None] > 0, z, s.I[w])
    def done(s):
        I = s.I.copy(); a = I[..., 3:4]; ao = s.ao; q = np.dstack([I[..., :3] * a, a, I[..., 4:] * a, ao[..., None] * a]).reshape(CELL, SS, CELL, SS, -1).mean((1, 3)); b = np.maximum(q[..., 3:4], 1e-4); return np.dstack([q[..., :3] / b, q[..., 3:4], q[..., 4:] / b])


def bend(p0, angle, length, curve, n=12):
    """Points of a curved branch: angle 0 = up, clockwise."""
    p = [np.array(p0, float)]
    for i in range(n): a = angle + curve * i / n; p.append(p[-1] + length / n * np.array([np.sin(a), np.cos(a)]))
    return np.array(p)


def along(p, t): i = t * (len(p) - 1); j = min(int(i), len(p) - 2); return p[j] + (p[j + 1] - p[j]) * (i - j), np.arctan2(*(p[j + 1] - p[j]))


def broadleaf(leaves, size, step, spread, stem, sides=3, tilt=.6, tip=1.0, weights=None):
    """A branch with side twigs, alternate leaves on all of them; the lower layers first."""
    T = Twig(); main = bend((.5, 0), rng.uniform(-.12, .12), .80, rng.uniform(-.35, .35)); twigs = [(main, .15)]
    for i in range(sides * 2): t = .14 + .62 * (i + rng.uniform(.1, .9)) / (sides * 2); p, a = along(main, t); d = 1 if i % 2 else -1; twigs.append((bend(p, a + d * rng.uniform(.65, 1.0), (.42 - .30 * t) * rng.uniform(.85, 1.15), -d * rng.uniform(.1, .5)), .12))
    jobs = []
    for q, first in twigs[1:] + twigs[:1]:
        l = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); n = max(2, int(l * (1 - first) / step))
        for i in range(n + 1): t = first + (1 - first) * i / n; p, a = along(q, min(t, .999)); d = 1 if i % 2 else -1; jobs.append((p, a + (0 if i == n else d * rng.normal(spread, .22)), size * rng.uniform(.50, 1.22) * (1 - .25 * t * tip)))
    order = rng.permutation(len(jobs)); half = len(order) * 2 // 5
    put = lambda i: T.leaf(leaves[rng.choice(len(leaves), p=weights)], jobs[i][0], jobs[i][2], jobs[i][1], rng.normal(0, tilt), rng.normal(0, tilt * .8), rng.uniform(.55, 1.45), rng.uniform(.7, 1.25), .62, rng.uniform(.8, 1.05), 1.0)
    [put(i) for i in order[:half]]
    for q, _ in twigs[1:]: T.stem(q, .0030, .0014, stem)
    T.stem(main, .0055, .0020, stem); [put(i) for i in order[half:]]; return T.done()


def conifer(parts, size, n, spread, lean, stem, tilt=.35):
    """A branch of photographed shoots: flat like a fan."""
    T = Twig(); main = bend((.5, 0), rng.uniform(-.08, .08), .72, rng.uniform(-.25, .25)); jobs = []
    for i in range(n): t = .05 + .93 * i / n; p, a = along(main, t); d = 1 if i % 2 else -1; jobs.append((p, a + d * rng.normal(spread, .12) * (1 - .35 * t), size * (1.12 - .55 * t) * rng.uniform(.85, 1.12)))
    p, a = along(main, .97); jobs.append((p, a, size * .75))
    for i in rng.permutation(len(jobs) - 1): p, a, l = jobs[i]; T.leaf(parts[rng.integers(len(parts))], p, l, a, rng.normal(0, tilt), rng.normal(lean, tilt * .6), rng.uniform(.82, 1.15), .35, .38)
    T.stem(main, .006, .003, stem); p, a, l = jobs[-1]; T.leaf(parts[0], p, l, a, 0, .1, 1.05, .35); return T.done()


def tuft(n, reach, size, curve, wide, heads=(), culms=0):
    """Grass as it stands at a road: thin arching blades, dry ones between green ones, stalks with flowers above them."""
    T = Twig(); jobs = [(0, l) for l in np.sort(rng.beta(2, 1.6, n) * (size[1] - size[0]) + size[0])[::-1]]; [jobs.insert(rng.integers(len(jobs) // 2 + 1), (1, rng.uniform(.70, .93))) for _ in range(culms)]
    for kind, l in jobs:
        x = np.clip(rng.normal(0, reach), -.40, .40); d = np.sign(x + rng.normal(0, .12)); lean = x * 1.1 + rng.normal(0, .16); u = rng.random(); straw = u < (.6 if kind else .34); tone = rng.uniform(.58, 1.42); c = np.array([1.38, 1.04, 1.22]) * 1.15 if straw else np.array([1.05, .80, .82]) * .75 if u > .95 else np.array([rng.uniform(.82, 1.16), 1, rng.uniform(.75, 1.25)]); foot = np.array([1.30, 1.04, 1.20]); tip = c * ((1.25, .95, .95) if rng.random() < .4 else (1, 1, 1))
        colour = lambda t: tone * (foot * (1 - np.clip(t * 4, 0, 1))[..., None] + np.clip(t * 4, 0, 1)[..., None] * (c + (tip - c) * np.clip(t * 2 - 1, 0, 1)[..., None]))
        q = bend((.5 + x, -.01), lean * (.5 if kind else 1), l, d * (rng.uniform(.05, .5) if kind else rng.uniform(*curve)), 16)
        out = np.nonzero((q[:, 0] < .015) | (q[:, 0] > .985))[0]
        if len(out): q = bend((.5 + x, -.01), lean * .4, l * .7, d * .4, 16)
        q[:, 0] = np.clip(q[:, 0], .012, .988)
        if kind: T.blade(q, .0036, colour); a = along(q, .97); T.leaf(heads[rng.integers(len(heads))], a[0] - .10 * np.array([np.sin(a[1]), np.cos(a[1])]), rng.uniform(.13, .20), a[1], rng.normal(0, .5), 0, rng.uniform(.8, 1.2), .6, .2)
        else: T.blade(q, wide * rng.uniform(.6, 1.35), colour)
    return T.done()


def frond(pinnae, n, profile, angle, stem, foot=.10, wide=1.0):
    """A leaf of a fern: small fronds left and right of a stalk."""
    T = Twig(); main = bend((.5, 0), rng.uniform(-.04, .04), .93, rng.uniform(-.12, .12)); J = [(t, d) for t in np.linspace(foot, .985, n) for d in (-1, 1)]
    for t, d in J: p, a = along(main, t); T.leaf(pinnae[rng.integers(len(pinnae))], p, max(profile((t - foot) / (1 - foot)), .03) * rng.uniform(.9, 1.08), a + d * (angle[0] + (angle[1] - angle[0]) * t + rng.normal(0, .05)), rng.normal(0, .25), rng.uniform(0, .3), rng.uniform(.85, 1.15), .9, .25, wide)
    T.stem(main, .0055, .0015, stem); return T.done()


def bracken(leaves, stem):
    """Bracken is no single fern leaf: a triangle of side fronds, each of them feathered again and pointed. Light shows between them and between their leaflets, their tips hang towards the tip of the leaf."""
    side = [sizes(frond(leaves, 23, lambda t, w=w: w * np.clip(1.06 - t, 0, 1) ** .75 * np.clip(.6 + 4 * t, 0, 1), (1.38, .95), stem, .03, 2.1)[..., :8]) for w in (.150, .165, .140)]; T = Twig(); main = bend((.5, 0), rng.uniform(-.04, .04), .95, rng.uniform(-.14, .14)); J = []
    for i, t in enumerate(.14 + .85 * (1 - (1 - np.linspace(0, 1, 19)) ** 1.30)): J += [(t + rng.uniform(0, .016), d) for d in (-1, 1)]
    for t, d in J: k = (t - .14) / .85; p, a = along(main, min(t, .999)); T.leaf(side[rng.integers(3)], p, max(.49 * max(1 - k, 0) ** .95, .03) * rng.uniform(.82, 1.06), a + d * (1.30 - .50 * k + rng.normal(0, .09)), rng.normal(0, .30), rng.uniform(0, .35), rng.uniform(.78, 1.20), .9, .30, 1.0)
    T.stem(main, .0042, .0015, stem); return T.done()


def heath(parts, stem):
    """Heather: thin stalks with needles all around them."""
    T = Twig()
    for i in range(13):
        q = bend((.5 + rng.normal(0, .05), 0), rng.normal(0, .32), rng.uniform(.55, .93), rng.normal(0, .25)); T.stem(q, .0040, .0016, stem)
        for t in np.linspace(.22, .98, 22): p, a = along(q, t); T.leaf(parts[rng.integers(len(parts))], p, .085 * (1.15 - .5 * t), a + rng.choice((-1, 1)) * rng.normal(.45, .15), rng.normal(0, .4), .2, rng.uniform(.8, 1.2), .35, .3)
    return T.done()


if __name__ == "__main__":
    b = source("shrub_03", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); m = lambda S, B: [sizes(cut(S, q)) for q in B]
    birch = m(b, [(63, 636, 637, 1327), (978, 1236, 1534, 1932), (650, 247, 1059, 738), (861, 777, 1279, 1212)])
    r = source("shrub_04", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); oval = m(r, [(483, 1313, 671, 1875), (770, 1433, 980, 1898), (886, 823, 1095, 1288), (1130, 1402, 1302, 1802)])
    f = source("fir_tree_01", "_twig_alpha.png", "_twig_diff_2k.jpg", "_twig_nor_gl_2k.jpg"); fir = m(f, [(625, 819, 1320, 1589), (1298, 926, 1961, 1700), (1336, 82, 1921, 755), (387, 95, 878, 638)])
    p = source("pine_tree_01", "_twig_alpha.png", "_twig_diff.jpg", "_twig_nor_gl.jpg"); pine = m(p, [(72, 90, 450, 905)])
    e = source("fern_02", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); fern = m(e, [(641, 50, 933, 1564), (180, 228, 482, 1944)])
    brown = (.42, .24, .26); cells = [broadleaf(birch, .100, .039, .95, brown, 4) for _ in range(4)] + [broadleaf(oval, .106, .034, .85, brown, 4, .45) for _ in range(4)]
    cells += [conifer(fir, .33, 13, .95, .15, (.55, .32, .30)) for _ in range(4)] + [conifer(pine, .36, 9, .75, 0, (.75, .45, .40), .3) for _ in range(2)]
    g1 = source("grass_medium_01", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); box = lambda x0, y0, x1, y1: tuple(int(round(v * 3.1163)) for v in (x0, y0, x1, y1))
    g1[..., 3] *= N.gaussian_filter(((g1[..., :3] @ LUM) > .035).astype(np.float32), .7) > .5; g1[..., :3] = (g1[..., :3] @ LUM)[..., None] * (1.25, .98, .62); heads = m(g1, [box(553, 6, 592, 100), box(604, 4, 648, 106), box(318, 196, 388, 352), box(443, 188, 464, 337), box(612, 148, 656, 348)])
    for L in (birch[1], oval[1]): T = Twig(); T.leaf(L, (.5, .02), .94, 0); cells.append(T.done())       # single leaves that have fallen
    for i in range(4): cells.append(tuft((95, 120, 80, 150)[i], (.13, .10, .16, .12)[i], ((.25, .86), (.45, .92), (.2, .75), (.3, .8))[i], ((.3, 1.7), (.1, 1.0), (.8, 2.4), (.4, 1.6))[i], (.0085, .0075, .0095, .007)[i], heads, (10, 16, 5, 8)[i]))
    for i in range(4): cells.append(tuft((130, 170, 110, 140)[i], (.16, .13, .17, .15)[i], ((.16, .74), (.3, .82), (.14, .6), (.2, .7))[i], ((.4, 2.0), (.2, 1.4), (.8, 2.6), (.4, 2.2))[i], (.0125, .0105, .0135, .0115)[i], heads, (0, 4, 0, 2)[i]))
    cells += [broadleaf(oval, .135, .040, .9, (.55, .60, .25), 3, .5) for _ in range(2)] + [bracken(fern, (.62, .70, .40)) for _ in range(2)] + [frond(fern, 30, lambda t: .24 * np.sin(np.pi * np.clip(.12 + .9 * t, 0, 1)) ** .8, (1.40, .85), (.45, .42, .22), .08) for _ in range(2)] + [heath(fir, (.45, .30, .24)) for _ in range(2)]
    # the south (trees.py): the feathered leaves of an acacia, an olive, a tree of the rain forest, the tufts of an umbrella pine
    j = source("jacaranda_tree", "_leaves_alpha.png", "_leaves_diff_2k.jpg", "_leaves_nor_gl_2k.jpg"); feather = [sizes(cut(j, q, turn=k)) for q, k in (((330, 46, 2026, 966), 1), ((502, 1208, 2047, 2038), 3))]
    o = source("shrub_02", "_Alpha.png", "_diff_2k.jpg", "_nor_gl_2k.jpg"); olive = m(o, [(1066, 598, 1390, 1858), (1364, 840, 1728, 1686), (1588, 720, 1930, 1676)])
    b = source("island_tree_01", "_leaves_alpha.png", "_leaves_diff_2k.jpg", "_leaves_nor_gl_2k.jpg"); broad = m(b, [(338, 42, 692, 804), (740, 62, 990, 740), (1422, 42, 1672, 848), (444, 1180, 728, 2047), (866, 1234, 1150, 2047)])
    cells += [broadleaf(feather, .36, .105, .85, brown, 3, .35) for _ in range(2)] + [broadleaf(olive, .150, .036, .62, (.75, .72, .62), 4, .5) for _ in range(2)] + [broadleaf(broad, .215, .062, .85, brown, 3, .5) for _ in range(2)] + [conifer(pine, .40, 17, .85, 0, (.75, .45, .40), .45) for _ in range(2)]
    # on a card of 1.5 m a feather of an umbrella thorn is as long as a hand, not as an arm: many small ones, close together (last, so that the dice of the other cells stay as they were)
    cells[32:34] = [broadleaf(feather, .155, .021, .95, brown, 6, .45) for _ in range(2)]
    P = np.zeros((10 * CELL, 4 * CELL, 9), np.float32)
    for i, c in enumerate(cells):
        a = c[..., 3] > .02; j = N.distance_transform_edt(~a, return_distances=False, return_indices=True); c2 = c[j[0], j[1]]; c2[..., 3] = c[..., 3]; k = (c2[..., :3] * c2[..., 3:4]).sum((0, 1)) / c2[..., 3].sum(); c2[..., :3] /= .9 * k + .1 * (k @ LUM); P[i // 4 * CELL:(i // 4 + 1) * CELL, i % 4 * CELL:(i % 4 + 1) * CELL] = c2; print(i, "covers", round(float(c[..., 3].mean()), 3))
    u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); base = u8(np.dstack([srgb(np.clip(P[..., :3] * .4, 0, 1)), P[..., 3]])); n = P[..., 4:7] / np.maximum(np.linalg.norm(P[..., 4:7], axis=-1, keepdims=True), 1e-4); nr = u8(np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, P[..., 7], P[..., 8]]))
    os.makedirs(OUT, exist_ok=True); np.savez_compressed(os.path.join(OUT, "twigs.npz"), base=base, nrm=nr)
    for a, k in ((base, "twig_base"), (nr, "twig_nrm")): Image.fromarray(a).save(os.path.join(OUT, k + ".avif"), quality=82, subsampling="4:4:4", speed=6); print(k, os.path.getsize(os.path.join(OUT, k + ".avif")))
