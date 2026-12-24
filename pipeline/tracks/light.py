"""All light of a generated stage, traced on the processor through the wood as a density (bake.cpp): sky, soft light beside the road, light on the ground, sun and shadows.
   STAGE=cropton BUILD_DIR=… OUT=… python light.py [fast]      after plants.py; about two minutes on four cores. Then ground.py track once more: it takes the openness along the road from here.
-> OUT/sky/sky.pack, sky/evening.pack (empty: this stage has one sun only), stage light.pack, ground_light.avif, sun/{sun.pack, volume.avif, ground.avif}. Formats: docs/ASSETS.md, docs/light.md, docs/sun.md."""
import ctypes, math, os, subprocess, sys, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "film"), os.path.join(HERE, "../light")]
from film import R, STAGE as OUT
from core import sst
from pack import write_pack
from grid import Grid
from view import mountains, far_wood
from hdr import rgb9e5, directions
from birch import raw
from plants import LEAFY, TRUNK
c, BUILD, FAST = R.c, os.environ["BUILD_DIR"], "fast" in sys.argv; T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.1f}s]", *a, flush=True); Image.MAX_IMAGE_PIXELS = None
AZ, EL = math.radians(c.SUN["azimuth"]) - R.turn, math.radians(c.SUN["elevation"]); DIR = np.array([math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), math.sin(EL)]); SUN = np.array(c.SUN["color"]) * c.SUN["power"]
assert DIR[0] > -.8, "the shaders take a sun from there for the second sun of the film"
P32, U8 = np.ctypeslib.ndpointer(np.float32, flags="C"), np.ctypeslib.ndpointer(np.uint8, flags="C")


def squeeze(name, meta, arrays, hints=None): os.makedirs(os.path.dirname(os.path.join(OUT, name)), exist_ok=True); t = f"{BUILD}/{name.replace('/', '_')}.raw"; write_pack(t, meta, arrays, hints); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, os.path.join(OUT, name)], check=True, stdout=subprocess.DEVNULL); print(name, round(os.path.getsize(os.path.join(OUT, name)) / 1e6, 2), "MB")
def avif(name, a, q): p = os.path.join(OUT, name); os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(a).save(p, "AVIF", quality=q, subsampling="4:4:4", speed=6); print(name, a.shape, round(os.path.getsize(p) / 1e6, 2), "MB")


def sky():
    """Clear winter morning after a night of frost: deep blue above, pale near the horizon, bright around the sun; the disc itself is drawn by baked_sun() in ambient.wgsl."""
    h, w = 1024, 2048; d, om = directions(h, w); z = np.clip(d[..., 2], 0, 1)[..., None]; k = z ** .42; grey = lambda x: .55 * x + .45 * (x @ (.3, .6, .1))[..., None]; s = np.clip(d @ DIR, -1, 1)[..., None]; a = np.degrees(np.arccos(s)); warm = np.array([1, .80, .56])
    v = np.array(getattr(c, "HORIZON", (.47, .54, .60))) * (1 - k) + np.array(getattr(c, "ZENITH", (.125, .235, .45))) * k + .34 * np.clip(s, 0, 1) ** 5 * (1 - .7 * k) * np.array([1, .86, .66]) + warm * 2.2 * np.exp(-a / 4.5); low = np.clip(-d[..., 2:3] / .02, 0, 1); v = grey(v) * (1 - low) + np.array([.40, .43, .46]) * low; v = v if not hasattr(c, "GREY") else overcast(d); v = v.astype(np.float32); v = ridges(v) if hasattr(c, "VIEW") else v; v = wooded(v, d) if hasattr(c, "FAR_WOOD") else v; up = (v * np.clip(d[..., 2:3], 0, 1) * om[..., None]).sum((0, 1)) / np.pi; return v, up


def wooded(v, d):
    seen = np.array(getattr(c, "SEEN", (.34, .50, .82))); return (far_wood(v * seen, d, DIR, *c.FAR_WOOD) / seen).astype(np.float32)


def overcast(d):
    """A closed layer of dark clouds, long and flat towards the horizon (GREY = its colour near the horizon and overhead). The sun behind it is as good as gone: its `power` in the settings is small."""
    from core import fbm
    z = d[..., 2]; t = 1 / np.maximum(z + .10, .04); x, y = (d[..., 0] * t).ravel(), (d[..., 1] * t).ravel(); n = lambda k, seed, o: fbm(x / k, y / k, seed, o).reshape(z.shape); e = .65 * n(2.6, 311, 4) + .35 * n(.8, 312, 4); fade = np.clip(z / .22, .25, 1); lo, hi = map(np.array, c.GREY); k = np.clip(z, 0, 1)[..., None] ** .5
    return (lo * (1 - k) + hi * k) * (1 + 1.5 * (e - .5) * fade)[..., None]


def ridges(v):
    """The mountains, painted twice as fine and brought together, so that their outline has no steps."""
    h, w = v.shape[:2]; d = directions(2 * h, 2 * w)[0]; big = np.repeat(np.repeat(v, 2, 0), 2, 1); return mountains(R, big, d, DIR, SUN).reshape(h, 2, w, 2, 3).mean((1, 3)).astype(np.float32)


def boughs():
    """A thousand points for every shape: where its leaves are, and how much of them."""
    out = {}
    for f in ("veg/veg.pack", *(("veg/trees.pack",) if getattr(c, "WOOD", "") not in ("", "winter") else ()), None):
        if f: m, a = raw(f); vb, ib = a["vb"].reshape(-1, 20), a["ib"]
        else:
            t = f"{BUILD}/litter_new"; subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), os.path.join(OUT, "litter.pack"), t], check=True); from pack import read_pack; m, a = read_pack(t); vb, ib = a["vb"].reshape(-1, 20), a["ib"]
        for n, v in m["variants"].items():
            if "of" in v: out[n] = out.get(v["of"]); continue
            if v["height"] < .25: continue
            r = np.random.default_rng(len(n)); q = v["lods"][min(1, len(v["lods"]) - 1)]["parts"]; F = np.concatenate([ib[p["first"]:p["first"] + p["count"]] for p in q if p["mat"] != "bark"] or [ib[:0]]).reshape(-1, 3)
            if not len(F): continue
            V = vb[:, :6].copy().view("<u2").reshape(-1, 3)[F].astype(float) / 65535 * v["size"] + v["lo"]; A = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1) / 2; k = 2400 if v["height"] > 5 else 240; i = r.choice(len(A), k, p=A / A.sum()); w = r.dirichlet((1, 1, 1), k); out[n] = ((V[i] * w[..., None]).sum(1), A.sum() / k)
    return out


def world():
    z = np.load(f"{BUILD}/things.npz"); B = boughs(); dx, dz, nz, unit = .5, .5, 48, .05; lo = np.floor([R.X.min() - 215, R.Y.min() - 215]); hi = np.array([R.X.max() + 215, R.Y.max() + 215]); nx, ny = (np.ceil((hi - lo) / dx)).astype(int); g = np.stack(np.meshgrid(lo[0] + (np.arange(nx // 2 + 1)) * 2 * dx, lo[1] + (np.arange(ny // 2 + 1)) * 2 * dx), -1); G = R.ground(g.reshape(-1, 2)).reshape(g.shape[:2]); u, v = np.meshgrid((np.arange(nx) + .5) / 2, (np.arange(ny) + .5) / 2); G = map_coordinates(G, [v, u], order=1, mode="nearest").astype(np.float32); log("ground", G.shape)
    area = np.zeros(nx * ny * nz, np.float32); trunks = []; small = {}
    for n in LEAFY:
        if f"{n}|p" not in z: continue
        p, rot, sc, var = (z[f"{n}|{k}"] for k in ("p", "rot", "scale", "variant"))
        for q in np.unique(var):
            if B.get(str(q)) is None: continue
            i = np.nonzero(var == q)[0]; Q, a = B[str(q)]; a *= .4 if n in ("brake", "gorse", "bramble") else 1          # in cells of half a metre a thicket is denser than it is: its leaves hang in clumps
            for j in range(0, len(i), 2000):
                e = i[j:j + 2000]; cs, sn, k = np.cos(rot[e, 2])[:, None], np.sin(rot[e, 2])[:, None], sc[e][:, None]; x = p[e, 0:1] + (Q[:, 0] * cs - Q[:, 1] * sn) * k; y = p[e, 1:2] + (Q[:, 0] * sn + Q[:, 1] * cs) * k; h = p[e, 2:3] + Q[:, 2] * k; a_, b_ = ((x - lo[0]) / dx).astype(int).ravel(), ((y - lo[1]) / dx).astype(int).ravel(); ok = (a_ >= 0) & (b_ >= 0) & (a_ < nx) & (b_ < ny); a_, b_ = a_[ok], b_[ok]; m = np.clip((h.ravel()[ok] - G[b_, a_]) / dz, 0, nz - 1).astype(int); area += np.bincount((b_.astype(np.int64) * nx + a_) * nz + m, np.broadcast_to(a * k * k, x.shape).ravel()[ok], area.size).astype(np.float32) if len(e) > 1500 else 0
                if len(e) <= 1500: np.add.at(area, (b_.astype(np.int64) * nx + a_) * nz + m, np.broadcast_to(a * k * k, x.shape).ravel()[ok].astype(np.float32))
            if n in TRUNK: from_ = p[i, 2]; H = Q[:, 2].max() * sc[i]; trunks.append(np.c_[p[i, :2], TRUNK[n] * H, from_ - .3, from_ + H * .95])
    for t in c.STACKS: P = R.xy(np.array([t[0]]), np.array([t[1]]))
    leaf = .5 * area / (dx * dx * dz); vox = np.clip(np.round(leaf / unit), 0, 255).astype(np.uint8); log("wood", vox.size // 1000000, "M cells, filled", round(float((vox > 0).mean()), 3), "trunks", sum(map(len, trunks))); return dict(vox=vox, G=G, nx=nx, ny=ny, nz=nz, lo=lo, dx=dx, dz=dz, unit=unit, trunks=np.concatenate(trunks).astype(np.float32))


subprocess.run(["g++", "-O3", "-march=x86-64-v3", "-ffast-math", "-fopenmp", "-shared", "-fPIC", os.path.join(HERE, "bake.cpp"), "-o", f"{BUILD}/bake.so"], check=True); lib = ctypes.CDLL(f"{BUILD}/bake.so"); f, i_ = ctypes.c_float, ctypes.c_int
lib.setup.argtypes = [U8, P32, i_, i_, i_, f, f, f, f, f, P32, i_, i_, P32, P32, P32, i_]; lib.shade.argtypes = [i_, P32, i_, f, P32]; lib.gather.argtypes = [i_, P32, i_, i_, P32, P32]
f32 = lambda a: np.ascontiguousarray(a, np.float32); SKY, UP = sky(); W = world(); keep = [W["vox"], W["G"], f32(SKY.reshape(256, 4, 512, 4, 3).mean((1, 3))), f32(DIR), f32(SUN / np.pi), W["trunks"]]
lib.setup(keep[0], keep[1], int(W["nx"]), int(W["ny"]), W["nz"], *map(float, W["lo"]), W["dx"], W["dz"], W["unit"], keep[2], 512, 256, keep[3], keep[4], keep[5], len(keep[5]))
def gather(P, rays, up): P = f32(P); out = np.empty((len(P), 3 if up else 18), np.float32); o = np.empty(len(P), np.float32); lib.gather(len(P), P, max(16, rays // 4) if FAST else rays, int(up), out, o); return out, o
def shade(P, rays): P = f32(P); out = np.empty(len(P), np.float32); lib.shade(len(P), P, 1 if FAST else rays, math.radians(.42), out); return out
def on_road(s, d, h=0.0): P = R.xy(s, d); return np.c_[P, R._i(s, R.Z) + R.shape(s, d, P) + h]


def soft():
    g = Grid(); s, d, h = np.meshgrid(g.s, g.d, g.h, indexing="ij"); s, d, h = s.ravel(), d.ravel(), h.ravel(); P = R.xy(s, d); s1, d1 = R.sd(P); F, e = R.fold(P); P = np.c_[P, R.ground(P) + h]; V, _ = gather(P, 128, False); V = V.reshape(g.S, g.D, g.H, 6, 3); V = gaussian_filter(V, (.7, .5, 0, 0, 0)); log("soft light", V.shape, "mean", V.mean((0, 1, 2)).round(3).tolist())
    q = np.linspace(0, R.L, 3209); dd = np.linspace(-15, 15, 61); S_, D_ = np.meshgrid(q, dd, indexing="ij"); A, _ = gather(on_road(S_.ravel(), D_.ravel(), .06), 144, True); A = gaussian_filter(A.reshape(3209, 61, 3), (.8, .6, 0)); log("light on the ground", (A[:, 25:36].mean((0, 1)) / UP).round(3), "of the open sky on the road")
    s, d = np.meshgrid(g.s, g.d, indexing="ij"); P = R.xy(s.ravel(), d.ravel()); fl, _ = gather(np.c_[P, R.ground(P) + .06], 96, True); fl = fl.reshape(g.S, g.D, 3); T = np.zeros((6, g.H + 1, g.D, g.S, 3), np.float32); T[:, :g.H] = V.transpose(3, 2, 1, 0, 4); T[5, g.H] = fl.transpose(1, 0, 2); u = rgb9e5(T.reshape(-1, g.D, g.S, 3)); u = (u & 0xFFFFFFFC)
    step = 3.0; x0, y0 = R.X.min() - 155, R.Y.min() - 155; w, h_ = (int(np.ceil((v.max() + 155 - o) / step)) for v, o in ((R.X, x0), (R.Y, y0))); P = np.stack(np.meshgrid(x0 + (np.arange(w) + .5) * step, y0 + (np.arange(h_) + .5) * step), -1).reshape(-1, 2); _, o = gather(np.c_[P, R.ground(P) + 1.6], 64, True); near = cKDTree(np.c_[R.X, R.Y]).query(P)[0]; o = np.where(near > 140, .25, o); op = np.clip(gaussian_filter(o.reshape(h_, w), .8), 0, 1); line = map_coordinates(op, [(R.Y - y0) / step - .5, (R.X - x0) / step - .5], order=1); np.savez(f"{BUILD}/open.npz", line=line); log("openness", op.shape, "road", line.mean().round(2))
    params = [0.0] * 32; params[:16] = g.params(); params[14] = .42; params[16:20] = [float(x0), float(y0), 1 / (step * w), 1 / (step * h_)]; L, tex, pad, rows, half = 508, .125, 16, 240, 15; params[20:32] = [L, 1 / 4, 1 / tex, 13, 1 / (tex * 4096), pad / 4096, 1 / (tex * rows), half / (tex * rows), *map(float, UP), c.HAZE]
    squeeze("light.pack", dict(open=dict(x0=float(x0), y0=float(y0), step=step, scale=1 / 255, w=w, h=h_), amb=g.meta(), ground=dict(length=L, texel=tex, pad=pad, rows=rows, strips=4, half=half, use=13, up=UP.tolist()), params=params), dict(open=np.round(op * 255).astype(np.uint8), amb=u.astype(np.uint32)))
    # contact shadows: what stands on the ground darkens it a little
    zt = np.load(f"{BUILD}/things.npz"); NS, ND = int(R.L / tex) + 1, rows; dark = np.zeros((NS, ND), np.float32)
    for n, k, r in (("grass_tall", .30, .30), ("bracken", .55, .45), ("heather", .55, .35), ("sedge", .35, .35), ("boulder", 1.6, .35), ("stump", 1.5, .4), ("young_spruce", 1.6, .8), ("spruce_edge", 2.0, .7), ("spruce_deep", 1.6, .35), ("pine", 1.6, .35), ("birch", 1.4, .25), ("beech", 1.6, .40), ("bush", 1.5, .7), ("brake", .80, .60), ("gorse", 1.0, .60), ("bramble", .70, .45), ("hay", .30, .30), ("fern", .45, .40), ("wall", 1.3, .55)):
        if f"{n}|s" not in zt: continue
        s, d, t, sc = (zt[f"{n}|{a}"] for a in ("s", "d", "there", "scale")); m = (np.abs(d) < 14.5) & (t >= 0) & (t <= R.L); a = np.zeros_like(dark); np.add.at(a, ((s[m] / tex).round().astype(int).clip(0, NS - 1), ((d[m] + half) / tex).astype(int).clip(0, ND - 1)), sc[m]); sig = r / tex / 1.5; dark += gaussian_filter(a, sig) * (2 * np.pi * sig * sig) * k * .5
    dark = .6 * (1 - np.exp(-dark / .6))                                                     # under a closed thicket it is dim, never black: people stand in it
    base = np.clip(np.stack([zoom(A[..., k], (NS / 3209, ND / 61), order=1, grid_mode=False)[:NS, :ND] for k in range(3)], -1) / UP, 0, 1.6); base += .16 * np.exp(-base / .16); q = np.sqrt(np.clip(base * np.exp(-dark)[..., None], 0, 1)); pic = np.zeros((4 * rows, 4096, 3), np.float32)
    for k in range(4): i = np.clip(((np.arange(4096) - pad + .5) * tex + k * L) / tex, 0, NS - 1).astype(int); pic[k * rows:(k + 1) * rows] = q[i].transpose(1, 0, 2)
    avif("ground_light.avif", np.round(pic * 255).astype(np.uint8), 80)
    squeeze("sky/evening.pack", dict(up=[.05, .06, .08], clouds=dict(reach=14.9), sun=dict(azimuth=-76.5, elevation=6.9), amb=dict(s0=1040, ds=2, S=2), ground=dict(s0=1096, strips=4, top=[.05, .06, .08])), dict(clouds=np.zeros((1024, 2048), np.uint8), banks=np.zeros((h_, w), np.uint8), amb=np.zeros((6 * (g.H + 1), g.D, 2), np.uint32)))
    squeeze("sky/sky.pack", dict(width=2048, height=1024, scale=1, openUp=UP.tolist(), note=("closed clouds" if hasattr(c, "GREY") else "clear winter sky") + ", a formula in pipeline/tracks/light.py"), dict(rgb9e5=rgb9e5(SKY), sh=np.zeros((9, 3), np.float32), sh_up=np.zeros((9, 3), np.float32)))


def sun():
    ahead, right = np.array([math.sin(AZ), math.cos(AZ)]), np.array([math.cos(AZ), -math.sin(AZ)]); line = np.c_[R.X, R.Y]; q = np.stack([line @ right, line @ ahead], 1); tree = cKDTree(line[::4]); xy = lambda u, a: u[..., None] * right + a[..., None] * ahead; H = np.exp(.12 * np.arange(28)) - 1
    def box(margin, tu, ta): lo, hi = q.min(0) - margin, q.max(0) + margin; n = [int(math.ceil((hi[k] - lo[k]) / t / 8) * 8) for k, t in enumerate((tu, ta))]; m = np.round((lo + hi) / 2); return m[0] - n[0] * tu / 2, m[1] - n[1] * ta / 2, n[0], n[1]
    def smooth(u0, a0, nu, na, tu, ta, t): n, m = int(nu * tu / t), int(na * ta / t); U, A = np.meshgrid(u0 + (np.arange(n) + .5) * t, a0 + (np.arange(m) + .5) * t); z = R.ground(xy(U.ravel(), A.ravel())).reshape(m, n); return gaussian_filter(z, 1.6 / t if t < 3 else .3)
    def read(z, t, u0, a0, U, A): return map_coordinates(z, [(A - a0) / t - .5, (U - u0) / t - .5], order=1, mode="nearest")
    TW, TF, TG = (2.0, 4.0), c.FINE, c.GROUND; wu, wa, wn, wm = box(170, *TW); zw = smooth(wu, wa, wn, wm, *TW, 4.0); U, A = np.meshgrid(wu + (np.arange(wn) + .5) * 2, wa + (np.arange(wm) + .5) * 4); P = xy(U.ravel(), A.ravel()); g = read(zw, 4.0, wu, wa, U.ravel(), A.ravel()); wide = np.stack([shade(np.c_[P, g + max(h, .1)], 4) for h in H]).reshape(28, wm, wn); wide = gaussian_filter(wide, (0, .5, .7)); log("wide", wide.shape, round(float(wide.mean()), 3))
    fu, fa, fn, fm = box(22, *TF); zf = smooth(fu, fa, fn, fm, *TF, 2.0); U, A = np.meshgrid(fu + (np.arange(fn) + .5) * TF[0], fa + (np.arange(fm) + .5) * TF[1]); P = xy(U.ravel(), A.ravel()); near = tree.query(P)[0]; m = near < 20; g = read(zf, 2.0, fu, fa, U.ravel(), A.ravel()); fine = np.empty((28, fm, fn), np.float32); true = R.ground(P[m])
    for k in range(28): b = zoom(wide[k], 1, order=1); v = map_coordinates(b, [(A - wa) / 4 - .5, (U - wu) / 2 - .5], order=1, mode="nearest").ravel(); e = shade(np.c_[P[m], np.maximum(g[m] + H[k], true + .05)], 5); w = sst(20, 16, near[m]); v[m] = v[m] * (1 - w) + e * w; fine[k] = v.reshape(fm, fn)
    log("fine", fine.shape, round(float(fine.mean()), 3)); gu, ga = fn * TF[0] / TG[0], fm * TF[1] / TG[1]; GN, GM = int(round(gu)), int(round(ga)); U, A = np.meshgrid(fu + (np.arange(GN) + .5) * TG[0], fa + (np.arange(GM) + .5) * TG[1]); P = xy(U.ravel(), A.ravel()); near = tree.query(P, distance_upper_bound=26, workers=-1)[0]; m = near < 25; v = map_coordinates(wide[0], [(A - wa) / 4 - .5, (U - wu) / 2 - .5], order=1, mode="nearest").ravel(); z = np.empty(m.sum()); Pm = P[m]; z = R.ground(Pm); e = shade(np.c_[Pm, z + .04], 8); w = sst(25, 20, near[m]); v[m] = v[m] * (1 - w) + e * w; pic = v.reshape(GM, GN); log("ground", pic.shape, "lit on the road", round(float(e[near[m] < 1.5].mean()), 3))
    mean = gaussian_filter(wide, (0, 2, 4)).reshape(28, wm // 2, 2, wn // 4, 4).mean((2, 4)) if wn % 4 == 0 and wm % 2 == 0 else None
    sizes = dict(fine=fine, wide=wide, mean=mean); width = max(fn, wn + mean.shape[2] + 2) + 2; at = dict(fine=[1, 1, fn, fm], wide=[1, fm + 3, wn, wm], mean=[wn + 3, fm + 3, mean.shape[2], mean.shape[1]]); width, height = (int(math.ceil(n / 4) * 4) for n in (width, fm + wm + 4)); assert max(width, height) <= 2048, f"the shade needs {width} x {height}, a graphics card gives 2048: move the hour, so that the sun stands more along the road"; V = np.zeros((28, height, width), np.float32)
    for n, a in sizes.items(): x, y, w, h = at[n]; V[:, y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(a, ((0, 0), (1, 1), (1, 1)), mode="edge")
    cols, rows = 4, 3; cols = 3 if width * 4 > 8000 else 4; rows = -(-10 // cols); pic8 = np.zeros((rows * height, cols * width, 3), np.uint8)
    for k in range(30): t = k // 3; pic8[t // cols * height:(t // cols + 1) * height, t % cols * width:(t % cols + 1) * width, k % 3] = np.round(np.sqrt(np.clip(V[min(k, 27)], 0, 1)) * 255)
    G4 = [int(math.ceil((n + 32) / 4) * 4) for n in (GN, GM)]; gp = np.zeros((G4[1], G4[0]), np.uint8); gp[:] = 40; q8 = np.round(np.sqrt(np.clip(pic, 0, 1)) * 255).astype(np.uint8); full = np.pad(q8, ((16, G4[1] - GM - 16), (16, G4[0] - GN - 16)), mode="edge")
    zs = {"fine": zf, "wide": zw}; HW = max(zf.shape[1], zw.shape[1]) + 2; hh = np.zeros((zf.shape[0] + zw.shape[0] + 4, HW), np.float32); ah = dict(fine=[1, 1, zf.shape[1], zf.shape[0]], wide=[1, zf.shape[0] + 3, zw.shape[1], zw.shape[0]])
    for n, a in zs.items(): x, y, w, h = ah[n]; hh[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(a, 1, mode="edge")
    fb, wb = [fu, fa, fu + fn * TF[0], fa + fm * TF[1]], [wu, wa, wu + wn * 2, wa + wm * 4]; entry = dict(name=c.__name__, azimuth=math.degrees(AZ), elevation=c.SUN["elevation"], dir=DIR.tolist(), right=right.tolist(), ahead=ahead.tolist(), fine=dict(box=fb, vol=at["fine"], height=ah["fine"], ground=[16, 16, GN, GM]), wide=dict(box=wb, vol=at["wide"], height=ah["wide"]), mean=dict(box=wb, vol=at["mean"], height=ah["wide"]))
    avif("sun/volume.avif", pic8, 62); avif("sun/ground.avif", full, 62); squeeze("sun/sun.pack", dict(layers=28, step=.12, look=1.2, volume=dict(size=[width, height, 28], file="volume.avif", columns=cols, tiles=10), ground=dict(size=G4, file="ground.avif"), height=[hh.shape[1], hh.shape[0]], suns=[entry]), dict(height=hh.astype(np.float16))); log("sun", (width, height), round(width * height * 28 / 1e6), "MB of video memory for the volume")


soft(); sun()
