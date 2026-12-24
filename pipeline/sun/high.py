"""Two higher suns for the stages of the championship, without Blender: how much of the sun comes through the wood, for the wide volume over the whole stage. Adds them to the files that atlas.py made.
   python3 pipeline/sun/high.py          needs numpy, Pillow with AVIF, node and g++; about two minutes on four cores

high.mjs unpacks the plants of the game, high.cpp lays the area of their leaves into a grid and sends rays through it. Checked with the film's first sun (9 degrees), which Cycles has baked: `check` prints the comparison.
`open` is the light of open country, where `hide` of all trees are missing and the others are low and broad (LANDS in src/world/lands.ts, the same numbers). There is no fine box: the shadows on the road have cells of a metre and a half, softer than in the film."""
import json, math, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]; sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from atlas import LOOK, avif, coarse, quiet, shelves
from frame import LAYERS, REACH, STEP, Frame
from pack import read_pack, write_pack
Image.MAX_IMAGE_PIXELS = None
HIGH = [dict(name="high", azimuth=100.0, elevation=38.0, hide=0.0, squat=0.0), dict(name="open", azimuth=140.0, elevation=55.0, hide=.75, squat=1.0)]
TEXEL, RAYS, OUT = (1.5, 2.0), 12, os.path.join(HERE, "..", "..", "public", "assets", "sun")
words = lambda *a: " ".join(str(x) for q in a for x in (q if hasattr(q, "__len__") and not isinstance(q, str) else [q]))


def tiles(path, m):
    """volume.avif back to layers."""
    p = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255; (w, h, L), c = m["size"], m["columns"]; return np.stack([p[k // 3 // c * h:(k // 3 // c + 1) * h, k // 3 % c * w:(k // 3 % c + 1) * w, k % 3] ** 2 for k in range(L)])


if __name__ == "__main__":
    T = tempfile.mkdtemp(); subprocess.run(["node", os.path.join(HERE, "high.mjs"), T], check=True); subprocess.run(["g++", "-O3", "-march=native", "-std=c++17", "-pthread", os.path.join(HERE, "high.cpp"), "-o", T + "/rays"], check=True)
    m, a = read_pack(OUT + "/sun.pack"); m["suns"] = [s for s in m["suns"] if s["name"] in ("hero", "final")]; V, H = tiles(OUT + "/volume.avif", m["volume"]), a["height"].astype(np.float32); cut = lambda A, r: A[..., r[1]:r[1] + r[3], r[0]:r[0] + r[2]]
    hero = m["suns"][0]; land = hero["wide"]; z = cut(H, land["height"]); z.tofile(T + "/land"); base = [*land["box"], z.shape[1], z.shape[0], T + "/land", *hero["right"], *hero["ahead"]]
    def bake(name, f, hide, squat, box, nu, na): return f"{T}/{name} {hide} {squat} {words(f.dir, f.right, f.ahead, box, nu, na, base, RAYS)}\n"
    line = np.stack([np.fromfile(T + "/road_" + k, np.float32) for k in "xy"], 1); jobs, new = "", []
    if "check" in sys.argv: f = Frame(dict(azimuth=hero["azimuth"], elevation=hero["elevation"])); jobs += bake("check", f, 0, 0, land["box"], *land["vol"][2:])
    for s in [] if "check" in sys.argv else HIGH:
        f = Frame(s); q = f.ua(line); lo, hi = q.min(0) - REACH, q.max(0) + REACH; n = [int(math.ceil((hi[k] - lo[k]) / TEXEL[k] / 16) * 16) for k in (0, 1)]; box = [float(lo[0]), float(lo[1]), float(lo[0] + n[0] * TEXEL[0]), float(lo[1] + n[1] * TEXEL[1])]; jobs += bake(s["name"], f, s["hide"], s["squat"], box, *n); new.append((s, f, box, n))
    subprocess.run([T + "/rays", T, str(LAYERS), str(STEP)], input=jobs, text=True, check=True); read = lambda name, n: np.fromfile(f"{T}/{name}", np.uint8).reshape(LAYERS, n[1], n[0]).astype(np.float32) / 255
    if "check" in sys.argv: c, r = read("check", land["vol"][2:]), cut(V, land["vol"]); [print("layer", k, "mean", c[k].mean().round(3), "Cycles", r[k].mean().round(3), "correlation", np.corrcoef(c[k].ravel(), r[k].ravel())[0, 1].round(3)) for k in (0, 10, 18, 24)]; sys.exit()
    vol = [(s["name"] + p, cut(V, s[p]["vol"])) for p in ("fine", "wide", "mean") for s in m["suns"]]; hgt = [(s["name"] + p, cut(H, s[p]["height"])[None]) for p in ("fine", "wide") for s in m["suns"]]
    for s, f, box, n in new:
        v = quiet(read(s["name"], n), RAYS, (0, 1, 1)); r = 4                                              # coarse() counts in the texels of WIDE
        mean = v[:, :n[1] // 8 * 8, :n[0] // 8 * 8].reshape(LAYERS, n[1] // 8, 8, n[0] // 8, 8).mean((2, 4)); vol += [(s["name"] + "wide", v), (s["name"] + "mean", mean)]
        u, w = np.meshgrid(box[0] + (np.arange(n[0] // r) + .5) * r * TEXEL[0], box[1] + (np.arange(n[1] // r) + .5) * r * TEXEL[1]); p = f.xy(u, w); q = [p @ np.array(hero[k]) for k in ("right", "ahead")]; b = land["box"]
        x, y = [np.clip((q[k] - b[k]) / (b[k + 2] - b[k]) * z.shape[1 - k] - .5, 0, z.shape[1 - k] - 1.001) for k in (0, 1)]; i, j = x.astype(int), y.astype(int); g, h = x - i, y - j; hgt.append((s["name"] + "wide", ((z[j, i] * (1 - g) + z[j, i + 1] * g) * (1 - h) + (z[j + 1, i] * (1 - g) + z[j + 1, i + 1] * g) * h)[None].astype(np.float32)))
    order = ["herofine", "herowide", "finalfine", "finalwide", *(s["name"] + "wide" for s in HIGH)]; vol.sort(key=lambda t: order.index(t[0]) if t[0] in order else 9)      # 3D textures end at 2048
    G, at = shelves(vol, max(1576, sum(n[0] + 2 for *_, n in new)), 1); assert max(G.shape) <= 2048; Z, ah = shelves(hgt, 402, 1); suns = m["suns"]
    for s in suns:
        for p in ("fine", "wide", "mean"): s[p]["vol"] = at[s["name"] + p]; s[p]["height"] = ah[s["name"] + ("fine" if p == "fine" else "wide")]
    for s, f, box, n in new:                                                                              # the fine box lies nowhere
        w, k = s["name"] + "wide", s["name"] + "mean"; suns.append(dict(name=s["name"], azimuth=s["azimuth"], elevation=s["elevation"], dir=f.dir.tolist(), right=f.right.tolist(), ahead=f.ahead.tolist(), fine=dict(box=[1e6, 1e6, 1e6 + 200, 1e6 + 200], vol=at[w], height=ah[w], ground=suns[0]["fine"]["ground"]), wide=dict(box=box, vol=at[w], height=ah[w]), mean=dict(box=box, vol=at[k], height=ah[w])))
    L, h, w = G.shape; t = m["volume"]["tiles"]; cols = max(1, round((t * h / w) ** .5)); P = np.zeros((-(-t // cols) * h, cols * w, 3), np.float32)
    for k in range(t * 3): i = k // 3; P[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w, k % 3] = G[min(k, L - 1)]
    size = avif(OUT + "/volume.avif", P, 72); m["volume"].update(size=[w, h, L], columns=cols); m["height"] = [Z.shape[2], Z.shape[1]]; m["suns"] = suns; c = write_pack(OUT + "/sun.pack", m, dict(height=Z[0].astype(np.float16)), gz=True)
    print("volume", (w, h, L), f"{w * h * L / 1e6:.1f} MB, file {size / 1e6:.2f} MB, picture {P.shape[1]} x {P.shape[0]}; heights {c / 1e6:.2f} MB")
