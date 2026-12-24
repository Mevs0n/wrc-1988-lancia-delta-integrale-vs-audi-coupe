"""What else does not belong into 1988: the keys with little pictures on the switch panel become toggle switches with engraved plates, and the straps between helmet and neck brace go, with the brace.
Used by cabin.py. Writes out/cabin80.raw.pack (whole cabin) and out/cut.raw.pack (triangles of driver.pack that src/render/car.ts leaves out), and paints on the pictures it is given."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import pack as PK

NODE = lambda meta, k: next(n for n in meta["nodes"] if n["name"] == k)
def load(f): meta, arr = PK.read_pack(f); arr = dict(arr); arr["vb"] = arr["vb"].reshape(-1, 20).view(np.uint8).copy(); arr["ib"] = arr["ib"].astype(np.uint32); return meta, arr
def corners(arr, n, d): i = arr["ib"][d["first"]:d["first"] + d["count"]]; b = arr["vb"][i]; return i.reshape(-1, 3), (np.array(n["lo"]) + b[:, :6].copy().view(np.uint16).reshape(-1, 3) / 65535 * np.array(n["size"])).reshape(-1, 3, 3), (b[:, 16:20].copy().view(np.uint16).reshape(-1, 2) / 65535).reshape(-1, 3, 2)
def parts(p):
    """Number of the connected part of every triangle, and the box of every part: centre and size."""
    w = np.unique(np.round(p.reshape(-1, 3) * 2e4).astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3); N = w.max() + 1; _, c = connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(N, N)), directed=False); c = np.unique(c[w[:, 0]], return_inverse=True)[1]
    lo, hi = np.full((c.max() + 1, 3), 1e9), np.full((c.max() + 1, 3), -1e9); np.minimum.at(lo, c, p.min(1)); np.maximum.at(hi, c, p.max(1)); return c, (lo + hi) / 2, hi - lo
def inside(c, lo, hi): return np.all((c > lo) & (c < hi), axis=-1)
def fill(shape, uv, grow=2): im = Image.new("L", shape[1::-1]); dr = ImageDraw.Draw(im); [dr.polygon(q, 255, 255) for q in np.round(uv.reshape(-1, 6) * shape[0] - .5).astype(int).tolist()]; return nd.binary_dilation(np.array(im) > 0, iterations=grow)

def fingertips(meta, arr):
    """Ends of the fingers that curl round the rim below the spokes: seen from the seat they hang in the air behind the wheel."""
    hub, axis, out = np.array([-.365, .150, .868]), np.array([0, .891007, -.45399]), []; n = NODE(meta, "hands")
    for d in n["draws"]:
        _, p, _ = corners(arr, n, d); q = p.mean(1) - hub; a = q @ axis; r = np.linalg.norm(q - a[:, None] * axis, axis=1); out.append(d["first"] // 3 + np.nonzero((r < .158) & (q[:, 2] < -.010) & (a > -.035))[0])
    return out

# ---------------------------------------------------------------- helmet and neck
def driver(out, picture):
    meta, arr = load(os.path.join(out, "driver.raw.pack")); cut = []
    def brace(node, c, e):
        if node == "lead": return c[:, 1] < -.462
        if node == "head": return inside(c, (-1, -.53, 1.08), (0, -.47, 1.14)) & (e.max(1) < .06) & (np.abs(c[:, 1] + .494) > .0025)        # its press stud covers a hole in the shell
        if node == "body": return inside(c, (-.47, -.56, .955), (-.24, -.33, 1.125)) & (e[:, 2] < .13) & (e[:, 0] < .175) & ~((e[:, 0] > .10) & (e[:, 1] > .11) & (np.abs(c[:, 0] + .366) < .012) & (c[:, 2] > 1.03))      # not the neck
    pads = []
    for node in ("lead", "head", "body"):
        n = NODE(meta, node); near, far = [], []
        for d in (d for d in n["draws"] if d.get("lod", 0) == 0):
            i, p, uv = corners(arr, n, d); c, mid, size = parts(p); gone = brace(node, mid, size)[c] & (d["kind"] == "opaque"); near.append(p[gone].reshape(-1, 3)); far.append(p[~gone].reshape(-1, 3)); cut.append(d["first"] // 3 + np.nonzero(gone)[0]); print(node, d["name"], "taken out:", int(gone.sum()), "of", len(p))
            if node == "body": s = inside(mid, (-.52, -.48, .84), (-.2, -.24, 1.0)) & (size[:, 1] > .1) & (size[:, 0] < .1); pads.append(uv[s[c] & ~gone])                                            # what lies under the belts on the shoulders
        near, far = np.concatenate(near), np.concatenate(far)
        for d in (d for d in n["draws"] if d.get("lod", 0) == 1 and d["kind"] == "opaque"):
            i, p, uv = corners(arr, n, d); m = p.mean(1); c, mid, size = parts(p); gone = brace(node, mid, size)[c] | (cKDTree(near).query(m)[0] < cKDTree(far).query(m)[0] * 1.1); cut.append(d["first"] // 3 + np.nonzero(gone)[0]); print(node, d["name"], "taken out:", int(gone.sum()), "of", len(p))
    cut += fingertips(meta, arr); cut = np.unique(np.concatenate(cut)).astype(np.uint32); a = np.r_[True, np.diff(cut) != 1]; first = cut[a]; runs = np.stack([first, np.diff(np.r_[np.nonzero(a)[0], len(cut)])], 1).astype(np.uint32)
    PK.write_pack(os.path.join(out, "cut.raw.pack"), dict(note="Triangles of driver.pack that a car of the eighties leaves out: first, count. Made by pipeline/cars80/dash.py."), dict(driver=runs)); print("cut:", len(cut), "triangles in", len(runs), "runs")
    mask = fill(picture.shape, np.concatenate(pads)); f = picture.astype(np.float32).mean(2); picture[mask] = np.clip(np.array([[30., 33, 40]]) + (f[mask][:, None] - np.median(f[mask])) * .15, 0, 255).astype(np.uint8)   # pads of the belts: dark cloth, no carbon fibre
    return cut

def far_side(out, picture):
    """The left side of the helmet, which the film never saw: its small pictures still carried the red field with the invented name. The co-driver turns this side to the camera."""
    meta, arr = load(os.path.join(out, "driver.raw.pack")); n = NODE(meta, "head"); q = []
    for d in (d for d in n["draws"] if d["kind"] == "opaque"): i, p, uv = corners(arr, n, d); m = p.mean(1); q.append(uv[m[:, 0] < -.372])
    mask = fill(picture.shape, np.concatenate(q), 3); f = picture.astype(int); red = (f[..., 0] > 1.35 * f[..., 1]) & (f[..., 0] > 60); light = f.mean(2) > 120; paint = mask & nd.binary_dilation(red & mask, iterations=22) & (red | light | nd.binary_dilation(red & mask, iterations=5)); cream = np.median(picture[mask & light & ~red], 0); picture[paint] = cream; print("left side of the helmet:", int(paint.sum()), "texels")
    q = [uv[p.mean(1)[:, 0] < -.38] for i, p, uv in (corners(arr, NODE(meta, "cloth"), d) for d in NODE(meta, "cloth")["draws"])]; mask = fill(picture.shape, np.concatenate(q)); yellow = mask & (f[..., 0] > 130) & (f[..., 1] > 85) & (f[..., 2] < 75); spot = nd.binary_dilation(yellow, iterations=30) & mask; picture[spot] = (66, 71, 77); print("patch on the sleeve:", int(spot.sum()), "texels")

# ---------------------------------------------------------------- switch panel
N, U, R = np.array([0, -.889, .457]) / np.hypot(.889, .457), np.array([0, .457, .889]) / np.hypot(.889, .457), np.array([1., 0, 0])         # towards the driver, up, right
WORDS = {(0, 1): "LIGHTS", (1, 1): "SPOTS", (2, 1): "HAZARD", (3, 1): "WIPER", (0, 0): "FAN", (1, 0): "HORN", (2, 0): "FUEL", (3, 0): "HEATER"}; XS, US = np.array([-.059, -.020, .0195, .059]), np.array([.734, .775])
UP = {(0, 1), (0, 0), (2, 0), (1, 1)}                                                                   # these are switched on
def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)

def panel(out, picture):
    meta, arr = load(os.path.join(out, "cabin.raw.pack")); n = NODE(meta, "body"); lo, size = np.array(n["lo"]), np.array(n["size"]); vb, S = arr["vb"], picture.shape[0]; key = {}; metal = None
    for d in n["draws"]:
        if d["kind"] != "opaque": continue
        i, p, uv = corners(arr, n, d); m = p.mean(1); h, u = m @ N, m @ U; ix, iu = np.abs(m[:, :1] - XS).argmin(1), np.abs(u[:, None] - US).argmin(1); own = (np.abs(m[:, 0] - XS[ix]) < .0156) & (np.abs(u - US[iu]) < .0128) & (h > -.006) & (h < .0085)
        if d.get("lod", 0) == 0:
            c, mid, e = parts(p); own = (inside(e, (.026, .015, .02), (.033, .025, .03)) & (np.abs((mid @ N) - .0007) < .003))[c] & own
            if d["name"] == "body_opaque":
                g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(g, axis=1); g /= a[:, None] + 1e-20
                for k in range(4):
                    for j in range(2): s = own & (ix == k) & (iu == j) & (g @ N > .97) & (a > 1e-9); key[k, j] = (p[s], uv[s])
                q = inside(m, (-.076, .36, .73), (.012, .41, .775)) & (h > .0075) & (a > 2e-8); rgb = picture[np.clip((uv.mean(1)[:, 1] * S).astype(int), 0, S - 1), np.clip((uv.mean(1)[:, 0] * S).astype(int), 0, S - 1)].astype(int); q &= (rgb.min(1) > 120) & (np.ptp(rgb, axis=1) < 30); metal = (g[q], uv[q].mean(1)); print("bright metal:", int(q.sum()), "triangles")
        w = np.unique(i[own]); P = lo + vb[w, :6].copy().view(np.uint16).reshape(-1, 3) / 65535 * size; H = P @ N; P -= np.outer(np.maximum(H - .0058, 0) , N); vb[w, :6] = np.clip(np.round((P - lo) / size * 65535), 0, 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6); print(d["name"], "plates:", int(own.sum()), "triangles")
    # words on the plates
    for (k, j), (p, uv) in key.items():
        x, y, q = (p.reshape(-1, 3) @ R - XS[k]) * 1000, (p.reshape(-1, 3) @ U - US[j]) * 1000, uv.reshape(-1, 2) * S; A = np.linalg.lstsq(np.c_[q, np.ones(len(q))], np.c_[x, y], rcond=None); print("plate", k, j, len(p), "triangles, error mm", np.abs(np.c_[q, np.ones(len(q))] @ A[0] - np.c_[x, y]).max().round(3))
        W, HH, s = 32, 26, 40; im = Image.new("L", (W * s, HH * s)); dr = ImageDraw.Draw(im); dr.text((W * s / 2, (HH / 2 + 8.2) * s), WORDS[k, j], 255, font(int(4.6 * s)), anchor="mm"); dr.rounded_rectangle((3 * s, 2 * s, (W - 3) * s, (HH - 1.6) * s), 2 * s, outline=150, width=int(.35 * s)); ink = nd.gaussian_filter(np.array(im, np.float32) / 255, 4)
        x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 3, 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 4, S); gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); m = np.stack([gx, gy, np.ones_like(gx)], -1) @ A[0]; on = fill(picture.shape, uv)[y0:y1, x0:x1]
        t = nd.map_coordinates(ink, [(HH / 2 - m[..., 1]) * s, (W / 2 + m[..., 0]) * s], order=1); old = picture[y0:y1, x0:x1].astype(np.float32); base = np.array([24., 24, 25]) + (np.minimum(old.mean(2), 60) - 30)[..., None] * .12; new = base + (np.array([196., 194, 186]) - base) * t[..., None]; picture[y0:y1, x0:x1] = np.where(on[..., None], np.clip(new, 0, 255), old).astype(np.uint8)
    # other words of the film's car: a plate without them, and an ordinary word under the knob
    d = next(d for d in n["draws"] if d["name"] == "body_opaque"); i, p, uv = corners(arr, n, d); g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(g, axis=1); g /= a[:, None] + 1e-20; m = p.mean(1); board = (g @ N > .95) & (np.abs(m[:, 0]) < .095) & (np.abs(m @ N - .001 - .296 * (.680 - m @ U)) < .0015)            # the lower half of the panel leans the other way
    for (x0, x1, u0, u1), word in (((.004, .078, .667, .681), ""), ((-.075, -.037, .5955, .6125), "DASH")):
        face = board & (p[..., 0].min(1) < x1) & (p[..., 0].max(1) > x0) & ((p @ U).min(1) < u1) & ((p @ U).max(1) > u0) & (a > 1e-10)
        q = uv[face].reshape(-1, 2) * S; P = np.c_[p[face].reshape(-1, 3) @ R, p[face].reshape(-1, 3) @ U]; A = np.linalg.lstsq(np.c_[q, np.ones(len(q))], P, rcond=None)[0]; print("words", word or "-", int(face.sum()), "triangles, error mm", (np.abs(np.c_[q, np.ones(len(q))] @ A - P).max() * 1000).round(2))
        b = np.array([[x, y] for x in (x0, x1) for y in (u0, u1)]) - A[2]; q = b @ np.linalg.inv(A[:2]); X0, Y0 = np.maximum(np.floor(q.min(0)).astype(int), 0); X1, Y1 = np.minimum(np.ceil(q.max(0)).astype(int), S); gx, gy = np.meshgrid(np.arange(X0, X1) + .5, np.arange(Y0, Y1) + .5); t = np.stack([gx, gy, np.ones_like(gx)], -1) @ A; on = (t[..., 0] > x0) & (t[..., 0] < x1) & (t[..., 1] > u0) & (t[..., 1] < u1)
        old = picture[Y0:Y1, X0:X1].astype(np.float32); dark = np.median(old[on & (old.mean(2) < 70)], 0); s = 40; W, H = int((x1 - x0) * 1000 * s), int((u1 - u0) * 1000 * s); im = Image.new("L", (W, H)); ImageDraw.Draw(im).text((W / 2, H / 2), word, 255, font(int(5.6 * s)), anchor="mm"); ink = nd.map_coordinates(nd.gaussian_filter(np.array(im, np.float32) / 255, 4), [(u1 - t[..., 1]) * 1000 * s, (t[..., 0] - x0) * 1000 * s], order=1)
        old[on] = dark + (np.array([190., 188, 180]) - dark) * ink[on][:, None]; picture[Y0:Y1, X0:X1] = np.clip(old, 0, 255).astype(np.uint8)
    # the switches
    tri = []
    def lathe(c, axis, profile, seg):
        a = np.linspace(0, 2 * np.pi, seg + 1); x = np.cross(axis, R); x = R - axis * (R @ axis); x /= np.linalg.norm(x); y = np.cross(axis, x); d = np.outer(np.cos(a), x) + np.outer(np.sin(a), y)
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            t = np.array([r1 - r0, h1 - h0]); t /= np.linalg.norm(t); nn = d * t[1] - axis * t[0]
            for i in range(seg):
                p = [c + d[i] * r0 + axis * h0, c + d[i + 1] * r0 + axis * h0, c + d[i + 1] * r1 + axis * h1, c + d[i] * r1 + axis * h1]; m = [nn[i], nn[i + 1], nn[i + 1], nn[i]]
                for q in ((0, 1, 2), (0, 2, 3)):
                    b, v = np.array([p[k] for k in q]), np.array([m[k] for k in q])
                    if np.linalg.norm(np.cross(b[1] - b[0], b[2] - b[0])) > 1e-12: tri.append((b if np.cross(b[1] - b[0], b[2] - b[0]) @ v.sum(0) > 0 else b[::-1], v if np.cross(b[1] - b[0], b[2] - b[0]) @ v.sum(0) > 0 else v[::-1]))
    far = []
    for level in (0, 1):
        tri.clear()
        for (k, j) in WORDS:
            c = R * XS[k] + U * (US[j] + .0022) + N * .0056; up = 1 if (k, j) in UP else -1; tilt = N * np.cos(.42) + U * np.sin(.42) * up; seg = 14 if level == 0 else 6
            if level == 0: lathe(c, N, [(.0064, 0), (.0064, .0022), (.0058, .0028), (.0044, .0028), (.0044, .0062), (.0038, .0068), (.0016, .0068)], 18)
            lathe(c + N * .0055, tilt, [(.0019, 0), (.0024, .0100), (.0030, .0150), (.0030, .0165), (.0020, .0180), (0, .0184)] if level == 0 else [(.0022, 0), (.003, .0165), (0, .0184)], seg)
        P, V = np.concatenate([a for a, _ in tri]), np.concatenate([b for _, b in tri]); V /= np.linalg.norm(V, axis=1, keepdims=True); g = V.reshape(-1, 3, 3).mean(1); g /= np.linalg.norm(g, axis=1, keepdims=True); UV = np.repeat(metal[1][(g @ metal[0].T).argmax(1)], 3, 0)
        X = np.cross(V, np.where(np.abs(V[:, :1]) < .9, (1., 0, 0), (0, 1., 0))); X /= np.linalg.norm(X, axis=1, keepdims=True); v = np.zeros((len(P), 20), np.uint8); v[:, :6] = np.round((P - lo) / size * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6); v[:, 8:12] = np.round(PK.oct_encode(V) * 32767).astype(np.int16).view(np.uint8).reshape(-1, 4)
        v[:, 12:14] = np.round(PK.oct_encode(X) * 127).astype(np.int8).view(np.uint8).reshape(-1, 2); v[:, 14] = 127; v[:, 16:] = np.round(np.clip(UV, 0, 1) * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 4); w, inv = np.unique(v, axis=0, return_inverse=True); far.append((w, inv.ravel()))
    nv, ni = len(vb), len(arr["ib"])
    for level, (w, i) in enumerate(far): arr["vb"] = np.concatenate([arr["vb"], w]); arr["ib"] = np.concatenate([arr["ib"], (i + nv).astype(np.uint32)]); n["draws"].append(dict(kind="opaque", first=ni, count=len(i), hero=1 - level, lod=level, name="switches" + ("_far" if level else ""))); nv += len(w); ni += len(i); print("switches, detail", level, ":", len(i) // 3, "triangles")
    for q in meta["nodes"]: q.pop("verts", None)
    meta["note"] = "The cabin of the VARG with the switches of pipeline/cars80/dash.py."; PK.write_pack(os.path.join(out, "cabin80.raw.pack"), meta, arr, dict(vb="vertex", ib="index"))
