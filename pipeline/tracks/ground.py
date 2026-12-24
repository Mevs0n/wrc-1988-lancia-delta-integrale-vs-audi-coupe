"""Track, road and land of a generated stage -> OUT/track.pack, road.pack, land.pack.   STAGE=cropton BUILD_DIR=… OUT=… python ground.py track | road | land | slim
The formats are those of docs/ASSETS.md; road mesh and land use the scripts of pipeline/road for levels of detail and packing."""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "film")]
import film
from film import R, BUILD, STAGE as OUT
from core import fbm, noise, sst
from pack import write_pack, read_pack, oct_encode, snorm, unorm, interleave
import mesh, land as LD
c = R.c


def squeeze(name, meta, arrays, hints=None): t = f"{BUILD}/{name}.raw"; write_pack(t, meta, arrays, hints); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, os.path.join(OUT, name)], check=True)
def smooth(k, n): return sst(k[0], k[1], n)


def ruts(s, d): return np.abs(np.abs(d - R._i(s, R.LINE)) - .74)
def loose(s, d):
    """Loose gravel 0..1: swept away in the ruts, heaped in the middle and towards the edges."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float))
    if R.paved: o = np.abs(d) - R.edge(s, np.where(d < 0, -1, 1)); return np.clip(.03 + sst(-.55, .10, o + .5 * (fbm(s / 5, np.sign(d) * 3.0, 51, 3) - .5)) * (.25 + 1.0 * fbm(s / 2.1, d / .7, 57, 3)), 0, 1)          # tarmac: earth and grit only along its edges
    lat = ruts(s, d); a = np.abs(d) / R.edge(s, np.where(d < 0, -1, 1)); n = fbm(s / 3.3, d / 1.1, 51, 3); return np.clip(.18 + .55 * sst(.12, .34, lat) + .30 * sst(.62, .95, a) + .5 * (n - .5), .04, 1)
def ice(s, d):
    """Frozen water in the ruts, metres above (+) or below (-) the ground."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float))
    if R.paved: o = np.abs(d) - R.edge(s, np.where(d < 0, -1, 1)); low = np.where(R._i(s, R.BANK) * d >= 0, 1.0, .45); w = noise(s / 17, np.sign(d) * 4.0, 52); rim = .0065 * low * sst(.40, .72, w) - (np.maximum(np.abs(o + .28) - .22, 0) * .035); track = .0030 * sst(.60, .85, noise(s / 9, np.sign(d) * 7.0, 58)) - np.maximum(ruts(s, d) - .16, 0) * .022; return np.clip(np.maximum(rim, track) + (fbm(s / 1.7, d / .5, 56, 3) - .55) * .008, -.08, .02)          # after the rain: puddles in the worn tracks and along the lower edge
    w = noise(s / 13, np.sign(d) * 4.0, 52) - .70; return np.clip(np.minimum(w * .10, .010) + (fbm(s / 1.7, d / .5, 56, 3) - .55) * .034 - np.maximum(ruts(s, d) - .07, 0) * .10, -.08, .02)


def track():
    ROAD = dict(ds=1 / 8, d0=-4.0, dd=1 / 16, unit=5e-5); LAND = dict(ds=.5, d0=-24.0, dd=.25, unit=5e-4); SURF = dict(ds=.25, d0=-8.0, dd=.125, waterUnit=.00025)
    def axes(g): n = int(round(R.L / g["ds"])) + 1; k = int(round(-2 * g["d0"] / g["dd"])) + 1; g["ns"], g["nd"] = n, k; return np.arange(n) * g["ds"], g["d0"] + np.arange(k) * g["dd"]
    def rows(s, d, fn): return np.concatenate([fn(*(a.ravel() for a in np.meshgrid(s[i:i + 1500], d, indexing="ij"))).reshape(-1, len(d)) for i in range(0, len(s), 1500)])
    def top(S, D): o = np.abs(D) - R.edge(S, np.where(D < 0, -1, 1)); return R.shape(S, D) + .004 * sst(0, .3, o)
    def put(h, unit): h = np.round(h / unit); print("clipped", int((np.abs(h) > 32767).sum())); return np.clip(h, -32767, 32767).astype(np.int16)                             # deep beside the road the number ends at 16 m
    s, d = axes(ROAD); road = put(rows(s, d, top), ROAD["unit"]); s, d = axes(LAND); land = put(rows(s, d, top), LAND["unit"]); s, d = axes(SURF)
    S, D = np.meshgrid(s, d, indexing="ij"); o = np.abs(D) - np.stack([R.edge(s, 1 if x > 0 else -1) for x in d], 1); surf = np.stack([np.clip(ice(S, D) / SURF["waterUnit"], 0, 40), loose(S, D) * 255, sst(-.1, .5, o) * 225, 0 * S], -1).round().astype(np.uint8)
    step, reach = 2.0, 140.0; x0, y0 = (np.floor((v.min() - reach) / step) * step for v in (R.X, R.Y)); w, h = (int(np.ceil((v.max() + reach - o_) / step)) + 1 for v, o_ in ((R.X, x0), (R.Y, y0))); P = np.stack(np.meshgrid(x0 + step * np.arange(w), y0 + step * np.arange(h)), -1).reshape(-1, 2); a, b = R.sd(P); sdmap = np.stack([np.round(a * 20), np.clip(np.round(b * 200), -32767, 32767)], 1).astype(np.int16).reshape(h, w, 2)
    so = np.load(f"{BUILD}/../solids.npz"); z = np.load(f"{BUILD}/../open.npz") if os.path.exists(f"{BUILD}/../open.npz") else None; op = np.full(len(R.S), .5) if z is None else z["line"]
    line = {k: np.asarray(v, np.float32) for k, v in dict(x=R.X, y=R.Y, z=R.Z, head=R.HEAD, k=R.K, bank=R.BANK, edgeL=R.edge(R.S, -1), edgeR=R.edge(R.S, 1), open=op, line_d=R.LINE, line_v=0 * R.S + 22).items()}; none = lambda *q: dict(columns=list(q), rows=[])
    e = R.end[1]; meta = dict(length=R.L, ds=R.DS, n=len(R.S), halfWidth=R.HALF_W, road=ROAD, land=LAND, surf=SURF, sdmap=dict(x0=float(x0), y0=float(y0), step=step, w=w, h=h, sUnit=1 / 20, dUnit=1 / 200), jump=0, solidTypes=[str(x) for x in so["types"]], solidInfo=[dict(name=str(n), kind=str(k), mass=float(m)) for n, k, m in zip(so["types"], so["kinds"], so["mass"])],
        finish=dict(x=float(e[0][0]), y=float(e[0][1]), tx=float(e[1][0]), ty=float(e[1][1])), pools=none("s", "d", "halfLength", "halfWidth", "depth"), wash=none("s", "halfLength", "side", "strength"), patches=none("s0", "s1", "d0", "d1", "skew"), segments=none("s", "length", "radius"), zones=none("s"), arrows=[list(q) for q in getattr(c, "ARROWS", ())], note="made by pipeline/tracks, see docs/tracks.md; layout as in stage/track.pack of the film")
    squeeze("track.pack", meta, {**line, "h_road": road, "h_land": land, "surf": surf, "solids": so["a"].astype(np.float32), "sdmap": sdmap})


def grid(s):
    lane, eo = mesh.columns(); D = []
    for sd in (-1, 1): we = R.edge(s, sd)[:, None]; u = np.linspace(0, 1, 7)[1:-1]; x = np.concatenate([np.repeat(lane[None], len(s), 0), 1.76 + (we + eo[0] - 1.76) * u, we + eo], 1); D.append(sd * (x[:, ::-1] if sd < 0 else x[:, 1:]))
    d = np.concatenate(D, 1); return np.repeat(s[:, None], d.shape[1], 1), d


def slim(vb, ch):
    """The road mesh without the last bits that nobody sees, which hardly compress: positions to 1 mm, normals to a quarter of a degree, masks to 1/32. A third less to download."""
    vb = vb.copy(); n = len(vb) // len(ch); i2 = lambda a, b, t="<i2": vb[:, a:b].copy().view(t); put = lambda a, b, v, t="<i2": vb.__setitem__((slice(None), slice(a, b)), np.ascontiguousarray(v).astype(t).view(np.uint8).reshape(len(vb), b - a)); near = lambda v, q: np.clip(np.round(v / q) * q, -32767, 32767)
    o = np.repeat(ch[:, :3].astype(float), n, 0); put(0, 6, np.round((np.round((i2(0, 6) / mesh.Q + o) * 1024) / 1024 - o) * mesh.Q)); put(8, 12, near(i2(8, 12).astype(float), 128)); put(12, 16, np.round(i2(12, 16, "<f4") * 512) / 512, "<f4")          # counted from the world, so that neighbouring chunks still share their points
    put(20, 22, near(i2(20, 22).astype(float), 32)); put(22, 24, near(i2(22, 24).astype(float), 64)); put(26, 28, near(i2(26, 28).astype(float), 64)); vb[:, 28:32] = np.minimum(np.round(vb[:, 28:32] / 8.0) * 8, 255); return vb


def reslim():
    """The same for a road.pack that is already there."""
    t = f"{BUILD}/road_old"; subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), os.path.join(OUT, "road.pack"), t], check=True); m, a = read_pack(t); squeeze("road.pack", m, dict(vb=slim(a["vb"], a["chunks"]), ib=a["ib"], chunks=a["chunks"]), dict(vb="vertex", ib="index"))


def road():
    Q, STEPS, DS_ = mesh.Q, mesh.STEPS, mesh.DS; n = int(R.L // (DS_ * STEPS)); s = np.arange(n * STEPS + 1) * DS_; s[-STEPS - 1:] = np.linspace(s[-STEPS - 1], R.L, STEPS + 1); S, D = grid(s); rows, cols = S.shape; sh = S.shape
    P = R.xy(S.ravel(), D.ravel()); V = np.concatenate([P, (R._i(S.ravel(), R.Z) + R.shape(S.ravel(), D.ravel(), P))[:, None]], 1).reshape(*sh, 3); N = mesh.vertex_normals(V); e = np.where(D < 0, R.edge(s, -1)[:, None], R.edge(s, 1)[:, None]); over = np.abs(D) - e + (fbm(S / .9, D / .9, 53, 3) - .5) * .35 * sst(-.5, -.1, np.abs(D) - e)
    m = dict(dirt=loose(S, D), sev=.35 * sst(.45, .8, fbm(S / 14, D / 2.5, 59, 3)) + .3 * sst(-.7, .1, over) if R.paved else 0 * S, ndl=(.55 if R.paved else .35) * sst(-.6, .6, over) * fbm(S / 4, D / 2, 54, 2) + .04, moss=.55 * sst(.1, 1.0, over) * fbm(S / 2.3, D / 1.3, 55, 3), fat=0 * S, z=0 * S); water = ice(S, D); line = np.repeat(R._i(s, R.LINE)[:, None], cols, 1); hd = np.mod(np.repeat(R._i(s, R.HEAD)[:, None], cols, 1) + np.pi, 2 * np.pi) - np.pi; T = mesh.round_to; vb, ch = [], []
    for i in range(n):
        k = slice(i * STEPS, (i + 1) * STEPS + 1); v = V[k].reshape(-1, 3); lo, hi = v.min(0), v.max(0); o = np.round((lo + hi) / 2 * Q) / Q; p = np.round((v - o) * Q); assert np.abs(p).max() < 32767; g = lambda a: a[k].reshape(-1)
        vb.append(interleave(np.concatenate([p, 0 * p[:, :1]], 1).astype(np.int16), T(snorm(oct_encode(N[k].reshape(-1, 3)), 16), 32), np.stack([np.round(g(D) * Q) / Q, g(S)], 1).astype(np.float32), np.stack([T(snorm(g(water) / mesh.WATER, 16), 16), T(snorm(g(over) / mesh.DIST, 16), 8), np.full(len(v), 32767, np.int16), snorm(g(line) / mesh.DIST, 16)], 1), np.stack([unorm(g(a), 8) for a in m.values()], 1), snorm(g(hd) / np.pi, 16)))
        ch.append([*o, s[i * STEPS], s[(i + 1) * STEPS], np.linalg.norm(v - o, axis=1).max(), 0, 0])
    lods, ib, at = [], [], 0
    for k, until in enumerate((55, 110, 220, 1e4)): t = mesh.lod_indices(STEPS + 1, cols, k); ib.append(t.ravel()); lods.append(dict(first=at, count=int(t.size), tris=len(t), until=until)); at += t.size
    squeeze("road.pack", dict(rows=STEPS + 1, cols=cols, chunk=DS_ * STEPS, scale=32767 / Q, waterMax=mesh.WATER, distMax=mesh.DIST, lods=lods, length=R.L, note="water: level of the ice in the ruts minus height of the ground"), dict(vb=slim(np.concatenate(vb), np.array(ch, np.float32)), ib=np.concatenate(ib).astype(np.uint16), chunks=np.array(ch, np.float32)), dict(vb="vertex", ib="index"))


def cover(s, d, P):
    """Masks of the ground: turf, moss, bare, mud, wet, shoulder. Forest floor under the spruces, grass and heath in the light beside the road and on the clearings."""
    from plants import light_at
    a = np.abs(d); o = a - R.edge(s, np.where(d < 0, -1, 1)); x, y = P.T; n, m = fbm(x / 9, y / 9, 61), fbm(x / 2.6, y / 2.6, 62); lit = light_at(P, s, d) * (.6 if getattr(c, "WOOD", "") == "maquis" else 1); verge = 1 - sst(5.0, 8.5, a); damp = 1 - .9 * getattr(c, "DRY", 0); turf = np.clip(.95 * np.maximum(verge, lit) + .7 * (m - .5), 0, 1); moss = np.clip(.20 + 1.3 * (n - .5) + .7 * (m - .5) - .3 * lit, 0, 1); ditch = np.exp(-((o - 1.75) / .35) ** 2)
    if getattr(c, "WOOD", "") in ("pampa", "mato", "crete", "savanna"): turf, moss = np.clip(.95 + .5 * (m - .6), 0, 1), moss * .12
    if getattr(c, "WOOD", "") in ("taiga", "vinter", "douglas", "bush", "selva"): turf, moss = np.clip(turf + .35 * sst(1.0, 3.0, o), 0, 1), np.clip(moss + .45, 0, 1)
    return np.stack([turf * sst(.35, 1.1, o), moss, np.clip((.95 - o) * 1.2, 0, 1) * .6 + .35 * sst(.6, .8, m) * ditch, ditch * .45 * sst(.4, .7, n) * damp, ditch * .55 * damp, np.clip(1 - (o - LD.SHOULDER) / .8, 0, 1)], 1)


def bands():
    out = {}
    s = np.linspace(0, R.L, int(R.L / .4) + 1); u = np.r_[1.42, 1.56, LD.SHOULDER, np.linspace(1.85, 4.5, 16), np.linspace(4.75, 10.75, 21)]; V, F, SD = [], [], []; base = 0                              # both sides from under the rim of the road mesh to 13 m
    for side in (-1, 1): S = np.repeat(s[:, None], len(u), 1); D = side * (R.edge(s, side)[:, None] + u[None]); V.append((S.ravel(), D.ravel())); i, j = np.meshgrid(np.arange(len(s) - 1), np.arange(len(u) - 1), indexing="ij"); a = (i * len(u) + j).ravel() + base; F.append(np.stack([a, a + 1, a + 1 + len(u), a + len(u)], 1)); base += S.size
    s, d = (np.concatenate(q) for q in zip(*V)); P = R.xy(s, d); z = R._i(s, R.Z) + R.shape(s, d, P); o = np.abs(d) - R.edge(s, np.where(d < 0, -1, 1)); s1, d1 = R.sd(P); far = np.abs(d1) < np.abs(d) - .05; z = np.where(far, R._i(s1, R.Z) + R.shape(s1, d1, P), z) - .03 * np.clip((LD.SHOULDER - o) / .15, 0, 2); F = np.concatenate(F); F = F if R.legs is None else F[~far[F].all(1)]; out["verge"] = (np.c_[P, z], F, s, d)          # beyond the middle between two legs of the road lies the land of the other one
    for name, step, a, b, low in (("mid", .6, 12.0, 42.0, .05), ("far", 2.6, 40.0, 138.0, .35)):
        gx, gy = np.arange(R.X.min() - b, R.X.max() + b, step), np.arange(R.Y.min() - b, R.Y.max() + b, step); P = np.stack(np.meshgrid(gx, gy), -1).reshape(-1, 2); s, d = R.sd(P); keep = (np.abs(d) < b) & (np.abs(d) > a - 1.5 * step) & (np.maximum(R.over(P, 1), R.over(P, 2)) < 2 * step); t = np.arange(len(P)).reshape(len(gy), len(gx)); q = np.stack([t[:-1, :-1], t[:-1, 1:], t[1:, 1:], t[1:, :-1]], -1).reshape(-1, 4); q = q[keep[q].all(1)]
        ids, inv = np.unique(q, return_inverse=True); q = inv.reshape(-1, 4); P, s, d = P[ids], s[ids], d[ids]; F_, e = R.fold(P); z = R._i(s, R.Z) + R.shape(s, d, F_); z -= low * (1 - sst(a + .5 * step, a + 3 * step, np.abs(d))); out[name] = (np.c_[P, z], q, s, d)
    return out


def land():
    B = bands(); z = {}; LD.BANDS["verge"]["q"] = getattr(c, "GRID", LD.BANDS["verge"]["q"])
    for name, (v, f, s, d) in B.items():
        F_, _ = R.fold(v[:, :2]); m = cover(s, d, F_); np.savez(f"{BUILD}/env_{name}.npz", v=v, f=f, s=s, d=d, open=0 * s, **{k: np.round(np.clip(m[:, i], 0, 1) * 255).astype(np.uint8) for i, k in enumerate(LD.MASKS)}); print(name, len(v), len(f))
    # frozen water in the ditch, where it is deep and level
    s = np.arange(0, R.L, .5); V, F, DEP, SS, n = [], [], [], [], 0
    for side in (-1, 1):
        u = np.linspace(.9, 2.7, 10); S = np.repeat(s[:, None], 10, 1); D = side * (R.edge(s, side)[:, None] + u); P = R.xy(S.ravel(), D.ravel()); z = (R._i(S.ravel(), R.Z) + R.shape(S.ravel(), D.ravel(), P)).reshape(S.shape); low = z.min(1); level = low + (.05 if R.paved else .10) * sst(.55, .75, noise(s / 19, s * 0 + side, 71)) - .002; dep = level[:, None] - z; i, j = np.meshgrid(np.arange(len(s) - 1), np.arange(9), indexing="ij"); a = (i * 10 + j).ravel() + n; q = np.stack([a, a + 1, a + 11, a + 10], 1); dp = dep.ravel(); q = q[(dp[q - n] > 0).any(1) & (np.ptp(level[i.ravel()][:, None] + 0, axis=1) < 1)]
        V.append(np.c_[P, np.repeat(level, 10) - getattr(c, "DRY", 0) * .6]); DEP.append(dp); SS.append(S.ravel()); F.append(q); n += S.size
    np.savez(f"{BUILD}/env_ditch.npz", v=np.concatenate(V), s=np.concatenate(SS), depth=np.concatenate(DEP), f=np.concatenate(F))
    LD.prep(); subprocess.run(["node", "--max-old-space-size=6000", os.path.join(HERE, "../road/land.mjs")], check=True, env={**os.environ}); LD.finish(); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), f"{BUILD}/land_raw.pack", os.path.join(OUT, "land.pack")], check=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for a in sys.argv[1:]: dict(track=track, road=road, land=land, slim=reslim)[a]()
