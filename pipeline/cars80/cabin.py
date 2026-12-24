"""The seat of the eighties: what the cars of 1983 and 1988 have instead of the display, the paddles, the shift lights and the lettering of the VARG.
    node pipeline/cars80/unpack.ts public/assets/car/wheel.pack out/wheel.raw.pack        (the same for driver.pack and cabin.pack)
    python pipeline/cars80/cabin.py out                                                    writes out/period.raw.pack and the pictures wheel_base, driver_base, cabin_base
    node pipeline/lib/squeeze.mjs out/period.raw.pack public/assets/car/period/wheel.pack      (the same for cabin80.raw.pack, which becomes cabin.pack, and cut.raw.pack)
Everything else (normals, roughness, baked light) stays that of the VARG. The new instruments take their light from the texels of the housing whose place they have."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import pack as PK
import dash
from spokes import engraved

OUT = sys.argv[1]; SRC = os.path.join(ROOT, "public/assets/car"); DST = os.path.join(SRC, "period"); os.makedirs(DST, exist_ok=True)
def picture(n): return np.array(Image.open(os.path.join(SRC, n + ".avif")).convert("RGB"))
def save(n, a, q=88): p = os.path.join(DST, n + ".avif"); Image.fromarray(a).save(p, quality=q, subsampling="4:4:4", speed=7); print(n, os.path.getsize(p) // 1024, "KB")
def places(vb, i, n): return np.array(n["lo"]) + vb[i, :6].copy().view(np.uint16).reshape(-1, 3) / 65535 * np.array(n["size"])
def uvs(vb, i): return vb[i, 16:20].copy().view(np.uint16).reshape(-1, 2) / 65535

# ---------------------------------------------------------------- instruments: a big rev counter and two small gauges, in the place of the display
R_, U_ = np.array([1., 0, 0]), np.array([0, .45399, .891007]); F_ = np.cross(R_, U_); MID = np.array([-.365, .243, .915])   # right, up, towards the driver
CANVAS = np.array([1024., 518.]); DIALS = [((0, .004), .047, (259, 259), 250), ((-.083, -.012), .025, (645, 259), 120), ((.083, -.012), .025, (898, 259), 120)]    # centre, radius (m), centre and radius in the canvas of src/ui/dial.ts
tris = {"opaque": [], "screen": []}                                                                     # (places 3x3, normals 3x3, uv 3x2 or None)
def quad(kind, p, n):
    for k in ((0, 1, 2), (0, 2, 3)):
        a, m = np.array([p[i] for i in k]), np.array([n[i] for i in k])
        if np.cross(a[1] - a[0], a[2] - a[0]) @ m.sum(0) < 0: a, m = a[::-1], m[::-1]
        if np.linalg.norm(np.cross(a[1] - a[0], a[2] - a[0])) > 1e-12: tris[kind].append((a, m, None))
def box(c, x, y, z):
    ax = [np.asarray(v, float) for v in (x, y, z)]
    for k in range(3):
        a, b = ax[(k + 1) % 3], ax[(k + 2) % 3]
        for s in (1, -1): n = ax[k] / np.linalg.norm(ax[k]) * s; quad("opaque", [c + ax[k] * s + a * i + b * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [n] * 4)
def lathe(c, profile, seg):
    a = np.linspace(0, 2 * np.pi, seg + 1); d = np.outer(np.cos(a), R_) + np.outer(np.sin(a), U_)
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        t = np.array([r1 - r0, h1 - h0]); t /= np.linalg.norm(t); m = d * -t[1] + F_ * t[0]
        for i in range(seg): quad("opaque", [c + d[i] * r0 + F_ * h0, c + d[i + 1] * r0 + F_ * h0, c + d[i + 1] * r1 + F_ * h1, c + d[i] * r1 + F_ * h1], [m[i], m[i + 1], m[i + 1], m[i]])
for (x, y), r, (cx, cy), cr in DIALS:
    c, seg = MID + R_ * x + U_ * y, 64 if r > .03 else 40; a = np.linspace(0, 2 * np.pi, seg + 1); q = r + .001
    for i in range(seg): tris["screen"].append((np.array([c, *(c + R_ * np.cos(b) * q + U_ * np.sin(b) * q for b in a[i:i + 2])]), np.array([F_] * 3), np.array([(cx, cy), *((cx + np.cos(b) * cr * q / r, cy - np.sin(b) * cr * q / r) for b in a[i:i + 2])]) / CANVAS))
    k = r / .047; lathe(c, [(0, -.062 * k), (r * .72, -.062 * k), (r + .004, -.045 * k), (r + .004, .003), (r + .0025, .0065), (r + .0005, .0065), (r, .0045), (r, 0)][::-1], seg)
box(MID - F_ * .028 - U_ * .016, R_ * .086, U_ * .008, F_ * .003)                                       # the plate that carries the small ones, and the arm to the dashboard
A, B = MID - F_ * .03 - U_ * .02, np.array([-.365, .432, .80]); L = (B - A) / 2; Z = np.cross(R_, L); box((A + B) / 2, R_ * .016, L, Z / np.linalg.norm(Z) * .008)

# ---------------------------------------------------------------- the pack: rim and spokes of the VARG without the buttons, the new instruments
meta, arr = PK.read_pack(os.path.join(OUT, "wheel.raw.pack")); vb, ib = arr["vb"].reshape(-1, 20).view(np.uint8), arr["ib"].astype(np.uint32); node = {n["name"]: n for n in meta["nodes"]}; vbs, ibs, nv, ni = [], [], 0, 0
def add(v, i): global nv, ni; w, inv = np.unique(v, axis=0, return_inverse=True); vbs.append(w); ibs.append(inv.ravel()[i].astype(np.uint32) + nv); f = ni; nv += len(w); ni += len(i); return f, len(i)
hands = dict(node["hands"], draws=[])
for lod in (0, 1):
    ds = [d for d in node["hands"]["draws"] if d.get("lod", 0) == lod]; t = np.concatenate([ib[d["first"]:d["first"] + d["count"]] for d in ds]).reshape(-1, 3); own = np.concatenate([np.full(d["count"] // 3, k) for k, d in enumerate(ds)])
    i, inv = np.unique(t, return_inverse=True); inv = inv.reshape(-1, 3); p = places(vb, i, node["hands"]); w = np.unique(np.round(p * 2e4).astype(int), axis=0, return_inverse=True)[1].ravel()[inv]; N = w.max() + 1
    _, part = connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(N, N)), directed=False); part = part[w[:, 0]]; keep = np.ones(len(w), bool)
    for q in np.unique(part):
        s = part == q; P = p[inv[s]].reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; e = np.ptp(P, axis=0).max()
        if e < .025 and .06 < abs(c[0] + .365) < .1 and .14 < c[1] < .16 and .855 < c[2] < .89: keep[s] = False                   # two buttons with their rings and labels
        if e < .0075 and abs(c[0] + .365) < .016 and .113 < c[1] < .120 and .770 < c[2] < .782: keep[s] = False              # the name on the lower spoke, letter by letter
    for k, d in enumerate(ds):
        j = t[keep & (own == k)].ravel(); f, n = add(vb[j], np.arange(len(j)))
        if n: hands["draws"].append(dict(d, first=f, count=n))
    print("wheel, detail", lod, ":", int((~keep).sum()), "triangles of the buttons taken out")
# light of the old housing: for every new triangle the texel whose surface looked the same way
h = node["body"]; d = next(d for d in h["draws"] if d["name"] == "body_opaque"); t = ib[d["first"]:d["first"] + d["count"]].reshape(-1, 3); p = places(vb, t.ravel(), h).reshape(-1, 3, 3); u = uvs(vb, t.ravel()).reshape(-1, 3, 2); g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(g, axis=1); g /= a[:, None] + 1e-20
c = p.mean(1); ok = (a > 3e-7) & (c[:, 1] < .275) & (c[:, 2] > .884); OC, ON, OU = c[ok], g[ok], u[ok].mean(1)
lo = np.min([q[0].min(0) for k in tris.values() for q in k], 0); size = np.max([q[0].max(0) for k in tris.values() for q in k], 0) - lo; draws = []
for kind, T in tris.items():
    P, N = np.concatenate([q[0] for q in T]), np.concatenate([q[1] for q in T]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    if kind == "screen": UV = np.concatenate([q[2] for q in T])
    else: m, c = N.reshape(-1, 3, 3).mean(1), P.reshape(-1, 3, 3).mean(1); m /= np.linalg.norm(m, axis=1, keepdims=True); s = 1 - m @ ON.T + np.linalg.norm(c[:, None] - OC[None], axis=2) * 2; UV = np.repeat(OU[s.argmin(1)], 3, 0)
    X = np.cross(N, np.where(np.abs(N[:, :1]) < .9, (1., 0, 0), (0, 1., 0))); X /= np.linalg.norm(X, axis=1, keepdims=True); v = np.zeros((len(P), 20), np.uint8); v[:, :6] = np.round((P - lo) / size * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6); v[:, 8:12] = np.round(PK.oct_encode(N) * 32767).astype(np.int16).view(np.uint8).reshape(-1, 4)
    v[:, 12:14] = np.round(PK.oct_encode(X) * 127).astype(np.int8).view(np.uint8).reshape(-1, 2); v[:, 14] = 127; v[:, 16:] = np.round(np.clip(UV, 0, 1) * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 4); f, n = add(v, np.arange(len(v)))
    for lod in (0, 1): draws.append(dict(kind=kind, first=f, count=n, hero=1 - lod, lod=lod, name="dials_" + kind + ("_far" if lod else "")))
body = dict(h, name="dials", lo=[round(float(x), 6) for x in lo], size=[round(float(x), 6) for x in size], draws=draws)
for n in (body, hands): n.pop("verts", None)
meta = {k: v for k, v in meta.items() if k not in ("nodes", "screen", "leds", "triangles")}; meta.update(nodes=[body, hands], note="Made by pipeline/cars80/cabin.py from the wheel of the VARG."); PK.write_pack(os.path.join(OUT, "period.raw.pack"), meta, dict(vb=np.concatenate(vbs), ib=np.concatenate(ibs)), dict(vb="vertex", ib="index")); print("pack", nv, "vertices", ni // 3, "triangles")

# ---------------------------------------------------------------- pictures. The atlases are mirrored; boxes are given as one reads them: x0, y0, x1, y1
def boxes(a, rows, colour=None):
    S = a.shape[1]
    for x0, y0, x1, y1 in rows: s = a[y0:y1, S - x1:S - x0]; s[:] = np.median(s.reshape(-1, 3), 0) if colour is None else colour
w = picture("wheel_base"); f = w.astype(int); gold = (f[..., 0] - f[..., 2] > 45) & (f[..., 0] > 120) & (f[..., 1] > 90)
w[gold] = np.round(w[gold].mean(1, keepdims=True) * .22 + 4).astype(np.uint8); save("wheel_base", w)                                    # spokes and mark in plain black
engraved(picture, save)          # the name and the places of the buttons were engraved in the spokes

a = picture("driver_base"); meta, arr = PK.read_pack(os.path.join(OUT, "driver.raw.pack")); vb, ib = arr["vb"].reshape(-1, 20).view(np.uint8), arr["ib"].astype(np.uint32); S = a.shape[0]; head = next(n for n in meta["nodes"] if n["name"] == "head"); from PIL import ImageDraw
im = Image.new("L", (S, S)); dr = ImageDraw.Draw(im)
for d in head["draws"]:
    if d.get("lod", 0) == 0 and d["kind"] == "opaque":
        for q in np.round(uvs(vb, ib[d["first"]:d["first"] + d["count"]]).reshape(-1, 6) * S - .5).astype(int).tolist(): dr.polygon(q, 255, 255)
mask = nd.binary_dilation(np.array(im) > 0, iterations=4); f = a.astype(np.float32); lum = f.mean(2); red = (f[..., 0] > 1.7 * f[..., 1]) & (f[..., 0] > 70); cream = (lum > 165) & (f[..., 0] - f[..., 2] < 60) & (f[..., 0] >= f[..., 2]); shell = nd.binary_opening(mask & (red | cream), iterations=2)
lab, n = nd.label(nd.binary_dilation(shell, iterations=3)); big = np.isin(lab, 1 + np.nonzero(nd.sum(shell, lab, np.arange(1, n + 1)) > 2500)[0]); area = nd.binary_closing(np.pad(big, 40), iterations=30)[40:-40, 40:-40] & mask          # the painted shell with its stripes and letters
area |= nd.binary_dilation(area, iterations=14) & nd.binary_dilation(mask, iterations=6) & (red | cream); light = f[mask & cream]; WHITE = np.median(light, 0); dark = area & ~red & ~cream; lab, n = nd.label(nd.binary_opening(dark, iterations=9)); core = lab > 0; stripes = nd.binary_dilation(core, iterations=11) & dark       # broad stripes stay, letters and hairlines go
paint_ = area & ~stripes; shade = np.where(red, .94 + (lum - np.median(lum[area & red])) / 400, np.where(cream, lum / WHITE.mean(), .97)); shade = np.clip(shade, .98, 1); f[paint_] = WHITE * shade[paint_][:, None]; soft = nd.gaussian_filter(f, (1, 1, 0)); f[paint_] = soft[paint_]; a = np.clip(f, 0, 255).astype(np.uint8)
g = a.astype(int); odd = ((g[..., 1] > g[..., 0] + 25) | (g[..., 2] > g[..., 0] + 30)) & (g.max(2) - g.min(2) > 35); odd = nd.binary_dilation(odd, iterations=26) & ~mask; SUIT = (66, 71, 77); a[odd] = SUIT                                    # green and blue patches of the sponsors
boxes(a, [(2878, 3150, 3050, 3262), (205, 3205, 372, 3325), (3920, 3165, 4096, 3270), (3880, 3030, 3932, 3140)], SUIT); boxes(a, [(3825, 2585, 4096, 2650), (2515, 2836, 2772, 2882)], (22, 22, 23)); boxes(a, [(3410, 3715, 3492, 3755), (4030, 3758, 4096, 3798)]); dash.driver(OUT, a); dash.far_side(OUT, a); save("driver_base", a)

a = picture("cabin_base"); boxes(a, [(3098, 3662, 3204, 3710), (2594, 3668, 2688, 3710), (3590, 3496, 3680, 3520), (2832, 3548, 2952, 3572)]); dash.panel(OUT, a); save("cabin_base", a)       # the lit keys are switched off in src/render/car.ts
