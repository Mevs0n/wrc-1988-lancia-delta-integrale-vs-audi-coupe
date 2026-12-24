"""A stage that follows a real road: centre line, profile, cross-section and the ground around it as functions, without any file of the film. Everything else in this folder asks this module.

Coordinates as in the game: s = metres along the road, d = metres to the right of it; world X, Y, Z with the start at the origin and the road leaving it along +Y (north of the map is turned by `turn`).
Behind both ends the world is its own mirror image (src/world/ends.ts): ground() folds places that lie there back onto the stage."""
import math
import numpy as np
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

LENGTH, DS = 1604.0, .25                                                                    # the game knows only this length (ends.ts, stage.ts)


# ---------------------------------------------------------------- noise
def _hash(i, j, seed):
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(x, y, seed=0):
    """Smooth value noise, 0 .. 1, one bump per unit."""
    x, y = np.asarray(x, float), np.asarray(y, float); x, y = np.broadcast_arrays(x, y); i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_hash(i, j, seed) * (1 - u) + _hash(i + 1, j, seed) * u) * (1 - v) + (_hash(i, j + 1, seed) * (1 - u) + _hash(i + 1, j + 1, seed) * u) * v


def fbm(x, y, seed=0, octaves=4): return sum(noise(x * 2 ** k, y * 2 ** k, seed + k) * .5 ** k for k in range(octaves)) / sum(.5 ** k for k in range(octaves))
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)


# ---------------------------------------------------------------- map
class Terrain:
    """Height of the real ground from a square of elevation tiles (fetch.py), local metres east and north of `origin`."""
    def __init__(t, npz, lat, lon, even=0): z = np.load(npz); t.D = gaussian_filter(z["D"].astype(float), even) if even else z["D"]; t.x0, t.y0, t.n = int(z["X0"]) * 256, int(z["Y0"]) * 256, 2 ** int(z["Z"]); t.lat, t.lon = lat, lon; t.kx = math.radians(1) * 6378137 * math.cos(math.radians(lat)); t.ky = math.radians(1) * 6371000
    def __call__(t, x, y):
        lon = t.lon + np.asarray(x, float) / t.kx; lat = np.radians(t.lat + np.asarray(y, float) / t.ky); u = (lon + 180) / 360 * t.n * 256 - t.x0 - .5; v = (1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * t.n * 256 - t.y0 - .5
        return map_coordinates(t.D, [np.ravel(v), np.ravel(u)], order=1, mode="nearest").reshape(np.shape(x))


def fillet(P, i, radius):
    """Replace the corner P[i] by an arc; points of the polyline that the arc cuts off go."""
    P = np.asarray(P, float); a, c, b = P[i - 1], P[i], P[i + 1]; u, w = (a - c) / np.hypot(*(a - c)), (b - c) / np.hypot(*(b - c)); half = np.arccos(np.clip(u @ w, -1, 1)) / 2; t = radius / np.tan(half); m = (u + w) / np.hypot(*(u + w)); o = c + m * radius / np.sin(half)
    p, q = c + u * t - o, c + w * t - o; a0 = math.atan2(p[1], p[0]); da = (math.atan2(q[1], q[0]) - a0 + np.pi) % (2 * np.pi) - np.pi; g = a0 + da * np.linspace(0, 1, 40); arc = o + radius * np.stack([np.cos(g), np.sin(g)], 1); return np.concatenate([P[:i], arc, P[i + 1:]])


class Stage:
    """c = module with the settings of the stage (cropton.py)."""
    def __init__(R, c):
        R.c, R.L, R.DS = c, LENGTH, DS; R.map = Terrain(c.DEM, *c.ORIGIN, getattr(c, "EVEN", 0)); R.fit = getattr(c, "FIT", 0); R.paved = getattr(c, "PAVED", False); Q = R._dense(np.asarray(c.line(), float))
        for sig in c.SMOOTH: Q = R._dense(np.stack([gaussian_filter1d(Q[:, k], sig / .5, mode="nearest") for k in (0, 1)], 1))
        tck, _ = splprep(Q[::4].T, s=0, k=5); u = np.linspace(0, 1, 60001); X = np.stack(splev(u, tck), 1); l = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]; at = c.FROM + np.arange(0, LENGTH + DS / 2, DS); assert at[-1] < l[-1], f"the line is {at[-1] - l[-1]:.1f} m too short"
        t = np.interp(at, l, u); P = np.stack(splev(t, tck), 1); D = np.stack(splev(t, tck, der=1), 1); h = np.unwrap(np.arctan2(D[:, 0], D[:, 1])); R.turn = float(h[0]); R.p0 = P[0]; R.S = np.arange(len(P)) * DS; R.HEAD = h - h[0]
        R.X, R.Y = R.to_world(P).T; R.K = gaussian_filter1d(np.gradient(R.HEAD, DS), 3 / DS, mode="nearest"); R.HALF_W = c.HALF; R.tree = cKDTree(np.stack([R.X, R.Y], 1))
        z = gaussian_filter1d(R.map(*P.T), c.PROFILE / DS, mode="nearest"); z = R._climb(z) if getattr(c, "TIERS", False) else z; g = np.gradient(z, DS) * sst(2, 40, R.S) * sst(2, 40, R.L - R.S); z = np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * DS)]; R.base = float(np.mean(R.map(*P.T) - z)) ; R.Z = z + c.START_Z; R.base -= c.START_Z; R.OFF = gaussian_filter1d(R.Z + R.base - R.map(*P.T), 6 / DS, mode="nearest")          # map height = world height + base; OFF = how much higher the road is than the map
        R.BANK = np.clip(gaussian_filter1d(R.K, 6 / DS) * 2.2, -.055, .055) * R.ends(); R.end = [(np.zeros(2), np.array([0., -1.])), (np.array([R.X[-1], R.Y[-1]]), np.array([np.sin(R.HEAD[-1]), np.cos(R.HEAD[-1])]))]
        R.LINE = np.clip(gaussian_filter1d(R.K, 14 / DS) * 22, -.55, .55) * R.ends(); R.legs = R._tiers() if getattr(c, "TIERS", False) else None

    @staticmethod
    def _dense(P, ds=.5): l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, l[-1], int(l[-1] / ds)); return np.stack([np.interp(s, l, P[:, k]) for k in (0, 1)], 1)
    def ends(R, s=None): s = R.S if s is None else s; return sst(0, 40, s) * sst(0, 40, R.L - s)

    def _climb(R, z):
        """Profile of a road that lies above itself: near the coarse heights of the map, never steeper than CLIMB, and so that the slope between two legs can still stand."""
        n = int(8 / DS); q = z[::n]; X = np.stack([R.X, R.Y], 1)[::n]; D = np.hypot(*(X[:, None] - X[None]).transpose(2, 0, 1)); i, j = np.nonzero(np.triu((D < 75) & (np.abs(np.subtract.outer(R.S[::n], R.S[::n])) > 30), 1)); most = .80 * (D[i, j] - 8.5).clip(0) + 1.0; lo, hi = R.c.CLIMB; stiff, round_ = getattr(R.c, "CRESTS", (30, 8))          # smaller numbers = sharper crests
        def f(v): g = np.diff(v) / 8; b = v[j] - v[i]; return np.concatenate([(v - q) * .10, np.diff(g) * stiff, (g - hi).clip(0) * 200, (lo - g).clip(0) * 200, (np.abs(b) - most).clip(0) * .5])
        def jac(v):
            m = len(v); g = np.diff(v) / 8; b = v[j] - v[i]; E = np.eye(m); G = np.diff(E, axis=0) / 8; k = np.abs(b) > most; B = np.zeros((len(i), m)); r = np.flatnonzero(k); B[r, j[r]] = .5 * np.sign(b[r]); B[r, i[r]] = -.5 * np.sign(b[r]); return np.concatenate([E * .10, np.diff(G, axis=0) * stiff, G * (200 * (g > hi))[:, None], -G * (200 * (g < lo))[:, None], B])
        v = least_squares(f, np.maximum.accumulate(q), jac, max_nfev=60).x; print("climb", round(v[-1] - v[0]), "m, against the map", (v - q).min().round(1), (v - q).max().round(1)); return gaussian_filter1d(np.interp(R.S, R.S[::n], v), round_ / DS, mode="nearest")

    def _tiers(R):
        """A road with hairpins lies above itself on the same slope. -> its legs from hairpin to hairpin, each with a tree of its points; R.lift = OFF as a smooth map between all of them."""
        n = int(25 / DS); turn = np.abs(R.HEAD[2 * n:] - R.HEAD[:-2 * n]); at = [i + n for i in range(len(turn)) if turn[i] > 2.1 and turn[i] == turn[max(0, i - 2 * n):i + 2 * n].max()]; at = [i for k, i in enumerate(at) if k == 0 or i - at[k - 1] > 2 * n]; cuts = [0, *at, len(R.S) - 1]
        q = slice(None, None, int(4 / DS)); R.lo = np.array([R.X.min(), R.Y.min()]) - 330; w, h = (np.ptp(R.X) + 660) // 3 + 2, (np.ptp(R.Y) + 660) // 3 + 2; G = np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1) * 3.0 + R.lo; W = 1 / (((G[..., 0, None] - R.X[q]) ** 2 + (G[..., 1, None] - R.Y[q]) ** 2) + 4) ** 1.75; R.lift = (W @ R.OFF[q]) / W.sum(-1)
        print("hairpins at", [round(R.S[i]) for i in at]); return [(a, cKDTree(np.stack([R.X[a:b + 1], R.Y[a:b + 1]], 1))) for a, b in zip(cuts, cuts[1:])]

    # ---- between the map and the world
    def to_world(R, P): c, q = math.cos(R.turn), math.sin(R.turn); x, y = (np.asarray(P, float) - R.p0).T; return np.stack([x * c - y * q, x * q + y * c], -1)
    def to_map(R, P): c, q = math.cos(R.turn), math.sin(R.turn); x, y = np.asarray(P, float).T; return np.stack([x * c + y * q, -x * q + y * c], -1) + R.p0

    # ---- centre line
    def _i(R, s, a): return np.interp(s, R.S, a)
    def centre(R, s): return np.stack([R._i(s, R.X), R._i(s, R.Y), R._i(s, R.Z)], -1)
    def ahead(R, s): h = R._i(s, R.HEAD); return np.stack([np.sin(h), np.cos(h)], -1)
    def right(R, s): h = R._i(s, R.HEAD); return np.stack([np.cos(h), -np.sin(h)], -1)
    def xy(R, s, d): return R.centre(s)[..., :2] + R.right(s) * np.asarray(d, float)[..., None]
    def edge(R, s, side):
        """Half width of the gravel, a little uneven, wider on the inside of tight bends."""
        s = np.asarray(s, float); k = R._i(s, R.K) * side; return R.HALF_W + .30 * (fbm(s / 7, s * 0 + side * 9, 11, 3) - .5) * R.ends(s) + np.clip(k - .012, 0, getattr(R.c, "WIDE", .03)) * 22
    def sd(R, P):
        """Nearest place of the road, exact; for points beside the stage."""
        P = np.asarray(P, float); i = R.tree.query(P, workers=-1)[1]; s = R.S[i].copy()
        for _ in range(4): h = R._i(s, R.HEAD); e = P - R.centre(s)[:, :2]; along = e[:, 0] * np.sin(h) + e[:, 1] * np.cos(h); d = e[:, 0] * np.cos(h) - e[:, 1] * np.sin(h); s = np.clip(s + np.clip(along / np.maximum(1 - d * R._i(s, R.K), .3), -.5, .5), 0, R.L)
        e = P - R.centre(s)[:, :2]; h = R._i(s, R.HEAD); return s, e[:, 0] * np.cos(h) - e[:, 1] * np.sin(h)

    # ---- mirror
    def over(R, P, end): c, a = R.end[end - 1]; return (np.asarray(P)[..., :2] - c) @ a
    def image(R, P, end): P = np.array(P, float); P[..., :2] -= 2 * R.over(P, end)[..., None] * R.end[end - 1][1]; return P
    def fold(R, P):
        P = np.array(P, float); a, b = R.over(P, 1), R.over(P, 2); e = np.where(np.maximum(a, b) <= 1e-3, 0, np.where(a >= b, 1, 2))          # the planes may cross beside the stage: the one that lies further back counts
        for end in (1, 2): k = e == end; P[k] = R.image(P[k], end)
        return P, e

    # ---- ground
    def natural(R, P, s=None, d=None):
        """The real hillside, and the plough ridges of the plantation."""
        x, y = R.to_map(P).T; u, v = P[..., 0], P[..., 1]; fit = (R._i(s, R.OFF) if R.legs is None else map_coordinates(R.lift, ((P - R.lo) / 3.0).reshape(-1, 2).T[::-1], order=1, mode="nearest").reshape(P.shape[:-1])) * (1 - sst(6, R.fit, np.abs(d))) if R.fit else 0; return R.map(x, y) + fit - R.base + (fbm(u / 3.1, v / 3.1, 21) - .5) * .55 + (fbm(u / .7, v / .7, 25, 3) - .5) * .16

    def shape(R, s, d, P=None):
        """Height above the profile z(s). Where the road lies above itself the ground between two legs goes over from one to the other, and a place counted from one leg but lying at the other gets the height that is there."""
        s, d = np.asarray(s, float), np.asarray(d, float); P = R.xy(s, d) if P is None else P
        if R.legs is None: return R._shape(s, d, P)
        sh = np.broadcast(s, d).shape; s, d = (np.broadcast_to(a, sh).ravel() for a in (s, d)); Q = np.asarray(P, float).reshape(-1, 2); D = np.stack([t.query(Q, workers=-1)[0] for _, t in R.legs], 1); low = D.min(1); one = (D < low[:, None] + 1e-9).argmax(1); own = np.abs(d) <= low + .3; out = np.empty(len(s))
        band = np.clip((low - 4.6) * 1.3, 0, 9); near = D < (low + band)[:, None]; near[np.arange(len(s)), one] = True; alone = own & (near.sum(1) == 1); out[alone] = R._shape(s[alone], d[alone], Q[alone]); i = np.flatnonzero(~alone)
        if len(i):
            num, den = np.zeros(len(i)), np.zeros(len(i))
            for k, (a, t) in enumerate(R.legs):
                m = near[i, k]; j = i[m]
                if not len(j): continue
                e = Q[j] - np.stack([R.X, R.Y], 1)[a + (g := t.query(Q[j], workers=-1)[1])]; g = a + g; h = R.HEAD[g]; along = e[:, 0] * np.sin(h) + e[:, 1] * np.cos(h); s1 = np.clip(R.S[g] + np.clip(along, -DS, DS), 0, R.L); side = np.where(e[:, 0] * np.cos(h) - e[:, 1] * np.sin(h) < 0, -1, 1); d1 = side * D[j, k]; w = np.where(band[j] > 0, 1 - (D[j, k] - low[j]) / np.maximum(band[j], 1e-9), 1.0).clip(1e-6) ** 2; num[m] += w * (R._i(s1, R.Z) + R._shape(s1, d1, Q[j])); den[m] += w
            out[i] = num / den - R._i(s[i], R.Z)
        return out.reshape(sh)

    def _shape(R, s, d, P):
        """The same beside one leg alone: crown and ruts, ditch, cutting or bank, then the hillside."""
        s, d = np.asarray(s, float), np.asarray(d, float); a = np.abs(d); side = np.where(d < 0, -1, 1); e = R.edge(s, side); c = R.c; q = R._i(s, R.LINE); lat = np.abs(np.abs(d - q) - .74)
        rut = c.RUT * (.7 + .6 * noise(s / 9, d * 0 + 3, 31)) * np.exp(-(lat / .21) ** 2); ridge = c.RUT * .45 * np.exp(-((lat - .36) / .16) ** 2); wash = ((noise(s / .62, d / 1.7, 32) - .5) * .012 + (fbm(s / 2.4, d / .9, 33, 3) - .5) * .032) * (.35 if R.paved else getattr(c, "WASH", 1))
        road = -c.CROWN * a - R._i(s, R.BANK) * np.clip(d, -e, e) - rut + ridge + wash; o = a - e
        n = R.natural(P, s, d) - R._i(s, R.Z); deep = c.DITCH * (.75 + .5 * noise(s / 23, side * 5.0, 34)); foot = e + 1.15 + .3 * noise(s / 11, side * 3.0, 35); rim = -c.CROWN * e - R._i(s, R.BANK) * e * side
        cut = np.where(a < foot + .5, rim + (-deep - rim) * sst(e + .3, foot + .5, a), -deep + smax(a - foot - .8, 0 * a, .3) * (.62 + .25 * noise(s / 15, side * 7.0, 36))); fill = rim - .10 - np.maximum(o - .5, 0) * .55
        far = sst(20, 45, a) if R.legs is not None else 0; rough = (fbm(P[..., 0] / 1.3, P[..., 1] / 1.3, 37, 3) - .5) * .20 * sst(.3, 1.6, o); land = smin(cut, smax(n, fill, .5), .35); land = land + (n - land) * far + rough; k = sst(-.12, .30, o); return road * (1 - k) + land * k

    def ground(R, P):
        """World height of the ground at any place."""
        F, _ = R.fold(np.asarray(P, float)[:, :2]); s, d = R.sd(F); return R._i(s, R.Z) + R.shape(s, d, F)
