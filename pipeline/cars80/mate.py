"""The co-driver: the driver with fewer triangles once more on the right seat, seen in a mirror (so that the side turned to the middle of the car is again the one with the fine picture and the good light), both hands at the book of pace notes, head bent over it. Seen from outside and from both places in the cabin.
    node pipeline/cars80/unpack.ts public/assets/car/driver.pack out/driver.raw.pack
    python pipeline/cars80/cabin.py out                                                    writes out/cut.raw.pack, among others
    node pipeline/cars80/mate_lod.mjs out/driver.raw.pack out/cut.raw.pack out/mate_lod.json
    python pipeline/cars80/mate.py out                                                     writes out/mate.raw.pack
    node pipeline/lib/squeeze.mjs out/mate.raw.pack public/assets/car/period/mate.pack
Pictures and baked light are those of the driver. The two bones of an arm are those of src/render/reach.ts."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "lib")]
import numpy as np
import pack as PK

OUT = sys.argv[1]; meta, arr = PK.read_pack(os.path.join(OUT, "driver.raw.pack")); vb, ib = arr["vb"].reshape(-1, 20).view(np.uint8), arr["ib"].astype(np.int64); M = meta["morph"]; mid, BOOK = -.365, np.array([.065, .080, .045]); zero = len(M["angles"]) // 2
LOD = json.load(open(os.path.join(OUT, "mate_lod.json")))
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def decode(e): x, y = e[:, 0], e[:, 1]; z = 1 - abs(x) - abs(y); s = lambda v: np.where(v >= 0, 1., -1.); return unit(np.stack([np.where(z < 0, (1 - abs(y)) * s(x), x), np.where(z < 0, (1 - abs(x)) * s(y), y), z], 1))
def carry(a, b, v): c, k = a @ b, np.cross(a, b); return v * c + np.cross(k, v) + np.outer(v @ k, k) / max(1 + c, 1e-3)

def arm(p, vs, side):
    """side = 1: his right arm, -1: the left one, its mirror image. Returns the places and directions bent to the book."""
    f = np.array([side, 1, 1]); at = lambda x, y, z: np.array([mid + side * (x - mid), y, z]); S, E, F = at(-.185, -.425, .915), at(-.098, -.205, .782), at(-.202, .125, .862); to = at(-.265, -.045, .715) + BOOK
    a, b, d = np.linalg.norm(E - S), np.linalg.norm(F - E), to - S; l = np.linalg.norm(d); n = d / l; x = (a * a - b * b + l * l) / (2 * l); o = np.array([side * .8, -.35, -.5]); o = unit(o - n * (o @ n)); e = S + n * x + o * np.sqrt(max(0, a * a - x * x))
    u1, f1, u, g = unit(E - S), unit(F - E), unit(e - S), unit(to - e); s, fore = p - S, p - E; along = np.clip(s @ u1, 0, a); offU = np.linalg.norm(s - np.outer(along, u1), axis=1); aF = fore @ f1; offF = np.linalg.norm(fore - np.outer(np.maximum(0, aF), f1), axis=1)
    lower = step(-.045, .055, aF) * step(.17, .12, offF); w = np.maximum(step(.03, .16, along) * step(.125, .085, offU), lower) * ((p[:, 0] - mid) * side > .02); L, W = lower[:, None], w[:, None]
    A, C = S + carry(u1, u, s), e + carry(f1, g, fore); return p + (A + (C - A) * L - p) * W, [unit(v + (carry(u1, u, v) * (1 - L) + carry(f1, g, v) * L - v) * W) for v in vs]

place, normal, tangent, rest, index, draws, nv, ni = [], [], [], [], [], [], 0, 0; NOD, NECK = np.radians(17), np.array([mid, -.40, 1.05]); R = np.array([[1, 0, 0], [0, np.cos(NOD), np.sin(NOD)], [0, -np.sin(NOD), np.cos(NOD)]])
for n in meta["nodes"]:
    for d in (d for d in LOD if d["node"] == n["name"]):
        t = np.array(d["index"], np.int64).reshape(-1, 3); t = t[n["lo"][0] + vb[t[:, 0], :2].copy().view(np.uint16)[:, 0] / 65535 * n["size"][0] < .03]      # the empty seat stays where it is
        i, inv = np.unique(t, return_inverse=True); b = vb[i]; q = b[:, :8].copy().view(np.uint16).reshape(-1, 4) / 65535; p = np.array(n["lo"]) + q[:, :3] * np.array(n["size"]); N, T = decode(b[:, 8:12].copy().view(np.int16).reshape(-1, 2) / 32767), decode(b[:, 12:14].copy().view(np.int8).reshape(-1, 2) / 127)
        if n["name"] in M["nodes"]:
            k = zero * M["count"] + i - M["first"]; p = p + arr["morph_pos"].reshape(-1, 4)[k, :3] * M["scale"]; N = decode(arr["morph_nrm"].reshape(-1, 2)[k] / 127)
            for side in (1, -1): p, (N, T) = arm(p, (N, T), side)
        share = 1. if n["name"] == "head" else q[:, 3:] if n["name"] == "lead" else 0.
        if n["name"] in ("head", "lead"): p = p + ((p - NECK) @ R.T + NECK - p) * share; N, T = unit(N + (N @ R.T - N) * share), unit(T + (T @ R.T - T) * share)
        place.append(p); normal.append(N); tangent.append(np.c_[PK.snorm(PK.oct_encode(T), 8), b[:, 14:16].view(np.int8)]); rest.append(b[:, 16:20]); index.append(inv.ravel() + nv); draws.append(dict(kind=d["kind"], first=ni, count=len(inv.ravel()), lod=d["lod"], name="mate_" + d["name"])); nv += len(p); ni += len(inv.ravel())

# ---- the book: two leaves in white; its texel is the brightest, evenly lit one of the helmet
from PIL import Image
pic = np.array(Image.open(os.path.join(HERE, "../../public/assets/car/period/driver_base.avif")).convert("L").resize((512, 512), Image.BOX)).astype(int); head = next(n for n in meta["nodes"] if n["name"] == "head"); d = next(d for d in head["draws"] if d.get("lod", 0) == 1 and d["kind"] == "opaque"); uv = vb[np.unique(ib[d["first"]:d["first"] + d["count"]]), 16:20].copy().view(np.uint16).reshape(-1, 2) / 65535
texel = uv[np.argmax(pic[np.clip((uv[:, 1] * 512).astype(int), 0, 511), np.clip((uv[:, 0] * 512).astype(int), 0, 511)])]; print("texel", texel.round(3), "brightness", pic[int(texel[1] * 512), int(texel[0] * 512)])
C, back, P, I = np.array([mid, -.035, .742]) + BOOK, unit(np.array([0, .86, .5])), [], []
for s in (-1, 1):
    out = unit(np.array([s, 0, .16])); up = unit(np.cross(out, back) * s)
    for h, sign in ((.004, 1), (-.004, -1)):
        c = [C + out * x + back * y + up * h for x, y in ((0, -.10), (.145, -.10), (.145, .10), (0, .10))]; k = len(P); P += [(q, up * sign) for q in c]; t = [(0, 1, 2), (0, 2, 3)]
        for a, b, e in t: I += [k + a, k + b, k + e] if np.cross(c[b] - c[a], c[e] - c[a]) @ (up * sign) > 0 else [k + a, k + e, k + b]
place.append(np.array([p for p, _ in P])); normal.append(np.array([n for _, n in P])); tangent.append(np.c_[PK.snorm(PK.oct_encode(np.repeat([[1., 0, 0]], len(P), 0)), 8), np.full((len(P), 2), 127, np.int8)]); rest.append(np.repeat(PK.unorm(texel, 16)[None].view(np.uint8).reshape(1, 4), len(P), 0)); index.append(np.array(I) + nv); draws += [dict(kind="opaque", first=ni, count=len(I), lod=k, name="mate_notes") for k in (0, 1)]; nv += len(P); ni += len(I)

# ---- a dark ball inside the helmet: through the holes where the straps have been cut off one would look out of the window behind
m, k = 12, sum(len(p) for p in place); dark = uv[np.argmin(pic[np.clip((uv[:, 1] * 512).astype(int), 0, 511), np.clip((uv[:, 0] * 512).astype(int), 0, 511)])]; a, b = np.meshgrid(np.arange(m) * 2 * np.pi / m, np.linspace(-1.45, 1.45, 7)); ball = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3)
place.append((ball * [.100, .125, .105] + [mid, -.385, 1.175] - NECK) @ R.T + NECK); normal.append(ball @ R.T); tangent.append(np.c_[PK.snorm(PK.oct_encode(unit(np.c_[-ball[:, 1], ball[:, 0], ball[:, 0] * 0] + 1e-6)), 8), np.full((len(ball), 2), 127, np.int8)]); rest.append(np.repeat(PK.unorm(dark, 16)[None].view(np.uint8).reshape(1, 4), len(ball), 0))
I = np.array([t for j in range(6) for i in range(m) for q in [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + i, (j + 1) * m + (i + 1) % m)] for t in ((q[0], q[1], q[3]), (q[0], q[3], q[2]))]) + k; index.append(I.ravel()); draws += [dict(kind="opaque", first=ni, count=I.size, lod=q, name="mate_head_opaque_ball") for q in (0, 1)]; ni += I.size; nv += len(ball)

# ---- the slit between roof and windscreen, which only the camera on the back seat sees: a dark strip behind the sun visors
q = np.array([[-.66, .215, 1.413], [.66, .215, 1.413], [.66, .215, 1.53], [-.66, .215, 1.53]]); place.append(q); normal.append(np.repeat([[0., -1, 0]], 4, 0)); tangent.append(np.c_[PK.snorm(PK.oct_encode(np.repeat([[1., 0, 0]], 4, 0)), 8), np.full((4, 2), 127, np.int8)]); rest.append(np.repeat(PK.unorm(dark, 16)[None].view(np.uint8).reshape(1, 4), 4, 0))
index.append(np.array([0, 1, 2, 0, 2, 3]) + nv); draws += [dict(kind="opaque", first=ni, count=6, lod=q, name="mate_lintel") for q in (0,)]; ni += 6; nv += 4

# ---- patches: triangles that nobody could see on the driver, so that they are black or have no light, stand open here; in the middle of the pale overall they take one texel of a good neighbour with the usual light of that place
from scipy.spatial import cKDTree
CARS = os.path.join(HERE, "../../public/assets/car"); image = lambda f, mode, n: np.asarray(Image.open(os.path.join(CARS, f)).convert(mode).resize((n, n), Image.BOX), np.float32); light = sum((image(f"driver_prt{k}.avif", "RGB", 1024) / 255) ** 2 @ np.array(meta["prtScale"][k * 3:k * 3 + 3], np.float32) for k in range(8)); suit = image("suits/martini.avif", "RGB", 2048)
P_, U_ = np.concatenate(place), np.concatenate(rest).copy().view(np.uint16).reshape(-1, 2) / 65535
for d in draws:
    if not d["name"].startswith(("mate_cloth_opaque_far", "mate_body_opaque_far")): continue          # close by such a triangle would stand out like a shard; there car.wgsl gives a little light instead
    I_ = np.concatenate(index); t = I_[d["first"]:d["first"] + d["count"]].reshape(-1, 3); probe = [(U_[t] * np.array(w)[None, :, None]).sum(1) for w in ((1/3, 1/3, 1/3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7))]
    look = lambda im: np.stack([im[tuple(np.clip((q[:, ::-1] * im.shape[0]).astype(int), 0, im.shape[0] - 1).T)] for q in probe]); c = look(suit); l = look(light).mean(0); m = c.mean(0); pale = (c.min(0).min(1) > 125) & (l > .012); red = ((c[..., 0] > 1.35 * c[..., 1]) & (c[..., 0] > 70)).any(0); bad = ~red & ((m.mean(1) < 112) | (l < .003))
    mid3 = P_[t].mean(1); near = cKDTree(mid3).query(mid3, 25)[1]; white = (c.min(0).min(1) > 125); j = np.nonzero(bad & (white[near].mean(1) > .45))[0]
    if not len(j) or not pale.any(): continue
    g = np.nonzero(pale)[0]; q = g[cKDTree(mid3[g]).query(mid3[j], 40)[1]]; to = q[np.arange(len(j)), np.argsort(l[q], axis=1)[:, 20]]
    r = np.repeat(np.concatenate(rest)[t[to, 0]], 3, 0); [a.append(np.concatenate(a)[t[j].ravel()]) for a in (place, normal, tangent)]; rest.append(r); new = np.arange(len(j) * 3).reshape(-1, 3) + nv; nv += len(j) * 3; t = t.copy(); t[j] = new; I_[d["first"]:d["first"] + d["count"]] = t.ravel(); index = [I_]; P_, U_ = np.concatenate(place), np.concatenate(rest).copy().view(np.uint16).reshape(-1, 2) / 65535; print(d["name"], d["lod"], len(j), "patched of", len(t))

# ---- the mirror: x to the other side, for places and directions; the triangles turn round, and so does the hand of the relief
turned = lambda e, bits: PK.snorm(PK.oct_encode(e * np.array([-1., 1, 1])), bits)
tangent = np.concatenate(tangent); T = tangent[:, :2] / 127; tangent = np.c_[turned(decode(T), 8), tangent[:, 2:] * np.array([-1, 1], np.int8)]; ix = np.concatenate(index).reshape(-1, 3)[:, ::-1].ravel()
p = np.concatenate(place) * np.array([-1., 1, 1]); lo, size = p.min(0), np.ptp(p, axis=0); node = dict(name="mate", parent=None, lo=lo.tolist(), size=size.tolist(), verts=[0, nv], draws=draws)
rows = PK.interleave(np.c_[PK.unorm((p - lo) / size, 16), np.zeros(nv, np.uint16)], turned(np.concatenate(normal), 16), tangent, np.concatenate(rest))
keep = {k: v for k, v in meta.items() if k not in ("nodes", "morph", "follow", "triangles", "set")}
PK.write_pack(os.path.join(OUT, "mate.raw.pack"), dict(keep, set="mate", mirrored=True, book=dict(at=(C * np.array([-1, 1, 1])).tolist(), up=back.tolist(), leaf=[.145, .20]), nodes=[node]), dict(vb=rows, ib=ix.astype(np.uint32)), dict(vb="vertex", ib="index")); print(nv, "vertices", ni // 3, "triangles", lo.round(2), (lo + size).round(2))
