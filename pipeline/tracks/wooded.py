"""Wooded hills for the horizon of far.py: the far pictures of the game's own trees (imp_base.avif, south_base.avif), set one by one on every slope that carries wood, the farthest first. Without them a wooded hill is a smooth green heap; with them its ridge has the teeth of spruces."""
import json, math, os, struct
import numpy as np
from PIL import Image
from core import fbm, sst
VEG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/assets/veg")
# what stands there: (kind, share, its green, how much of that it takes); share of the land that is wood: limits on a slow noise 0 … 1; height against the grown tree; the ground between the trunks
SPRUCE, PINE, BIRCH, OAK, WET = ((.80, 1.08, .56), .5), ((.92, 1.05, .60), .62), ((.72, 1.12, .30), .9), ((.70, 1.10, .40), .9), ((.68, 1.12, .42), .6); HOAR = (.96, 1.02, .98), .85; EARTH, SNOWY = (.010, .013, .007), (.30, .32, .35)
WOODS = dict(
    taiga=([("spruce_edge", .30, *SPRUCE), ("spruce_deep", .24, *SPRUCE), ("pine", .36, *SPRUCE), ("birch", .10, *BIRCH)], (.30, .36), 1.0, EARTH),
    moors=([("spruce_edge", .52, *HOAR), ("spruce_deep", .40, *HOAR), ("pine", .08, *HOAR)], (.30, .36), 1.0, (.030, .031, .029)),          # plantations of the North York Moors on a morning with hoar frost
    vinter=([("spruce_edge", .40, *SPRUCE), ("spruce_deep", .30, *SPRUCE), ("pine", .30, *PINE)], (.34, .40), 1.0, SNOWY),
    douglas=([("spruce_edge", .55, *SPRUCE), ("spruce_deep", .41, *SPRUCE), ("birch", .04, *BIRCH)], (.20, .26), 1.5, EARTH),
    sintra=([("pine", .50, *PINE), ("birch", .50, *OAK)], (.34, .42), .85, EARTH),
    bush=([("jungle", 1.0, *WET)], (.26, .34), .85, EARTH),
    selva=([("jungle", 1.0, *WET)], (.12, .20), 1.0, EARTH),
    pampa=([("boulder", .30, (.94, .87, .75), 1.0), ("shrub", .70, (.98, 1.02, .62), .95)], (.30, .36), 1.0, None, .030),
    mato=([("shrub", .74, (.86, 1.03, .56), .9), ("boulder", .26, (1.06, 1.0, .90), 1.0)], (.28, .36), .9, None, .07),
    maquis=([("olive", .55, (.72, 1.04, .54), .9), ("shrub", .33, (.80, 1.05, .50), .95), ("boulder", .12, (1.12, 1.0, .82), 1.0)], (.26, .34), 1.0, None, .10))          # no wood: rocks and bushes, singly; the last number = how many
LIGHT = dict(pampa=1.15, taiga=.62, moors=.40, selva=.60, maquis=.74, mato=.72, bush=.46)          # against the light the ground of the road gets, by eye in the picture of the game
DIM = dict(olive=.62, birch=.42, shrub=.24, boulder=.95)                                                                          # the yellow of October is brighter than the green of summer


def trees(kind):
    """-> sprites [(rgba linear, premultiplied, height in metres)], probability."""
    names = {q[0] for q in WOODS[kind][0]}; out, p = [], []
    for pack, page in (("veg", "imp"), ("trees", "south")):
        d = open(f"{VEG}/{pack}.pack", "rb").read(); n = struct.unpack("<I", d[4:8])[0]; m = json.loads(d[8:8 + n])["meta"]; V = [(k, v) for k, v in m["variants"].items() if v["kind"] in names and v.get("impostor") is not None and v["height"] > (.6 if len(WOODS[kind]) > 4 else 8)]
        if not V: continue
        sheet = np.asarray(Image.open(f"{VEG}/{page}_base.avif").convert("RGBA"), np.float32) / 255
        for k, v in V:
            i = m["impostors"][v["impostor"]]; _, share, green, much = next(q for q in WOODS[kind][0] if q[0] == v["kind"]); of = sum(q["kind"] == v["kind"] for _, q in V); w, h = i["w"] // 4, i["h"] // 2; x0, y0 = i["x"], i["y"] + 2048 * i["page"]
            for j in range(0, 8, 2):
                a = sheet[y0 + (j // 4) * h:y0 + (j // 4 + 1) * h, x0 + (j % 4) * w:x0 + (j % 4 + 1) * w]; al = np.clip((a[..., 3:] - .25) / .5, 0, 1); c = a[..., :3] ** 2.2; c = c * (1 - much) + (c @ np.array([.2126, .7152, .0722], np.float32))[..., None] * np.array(green, np.float32) * much; c = c * DIM.get(v["kind"], 1.0) * LIGHT.get(kind, 1.0); out.append((np.dstack([c * al, al]), i["size"][2], v["kind"] == "boulder")); p.append(share / of / 4)
    return out, np.array(p) / sum(p)


def small(a, h):
    """The sprite h pixels high, by the mean of areas."""
    w = max(1, round(a.shape[1] * h / a.shape[0])); return np.dstack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.BOX)) for i in range(4)])


def plant(rgb, alpha, l, air, glow, x, y, steep, kind, scale, sun, sky, az, seed=9):
    """rgb (light, divided by SEEN), alpha: the band; l = metres, air, glow = haze between, x, y = place on the map, steep, all per pixel; scale = pixels per radian; sun = (direction, light), sky = light of the shade; az = direction of every column. Returns rgb, alpha with the wood in them."""
    rng = np.random.default_rng(seed); S, P = trees(kind); _, (lo, hi), grown, earth, *few = WOODS[kind]; H, W = l.shape; land = l > 0; d, light = sun; cache = {}
    wood = land & (fbm(x / 420, y / 420, 174, 3) + .10 * (fbm(x / 60, y / 60, 175, 2) - .5) > lo + (hi - lo) * .5) & (steep < 1.1); open_ = earth is None; tall = np.where(land, (2.0 if open_ else 15.0) * grown * scale / np.maximum(l, 1), 0); pts = []
    for a, b in ((60, 400), (30, 60), (16, 30), (8, 16), (4, 8), (2, 4)):
        t = math.sqrt(a * min(b, 120)); dx, dy = max(1.0, .20 * t), max(1.0, .085 * t); gy, gx = np.mgrid[0:H / dy, 0:W / dx]; py = ((gy + rng.random(gy.shape)) * dy).astype(int).clip(0, H - 1).ravel(); px = ((gx + rng.random(gx.shape)) * dx).astype(int).clip(0, W - 1).ravel(); nest = 2.6 * sst(.44, .66, fbm(x[py, px] / 38, y[py, px] / 38, 177, 3)) + .12 if open_ else 1; k = wood[py, px] & (rng.random(len(py)) < (few[0] * nest if open_ else 1)) & (tall[py, px] >= a) & (tall[py, px] < b); pts.append(np.c_[py[k], px[k]])
    q = np.concatenate(pts); q = q[np.argsort(-l[q[:, 0], q[:, 1]], kind="stable")]; print(len(q), "trees on the horizon")
    out, al = rgb.copy(), alpha.copy(); m = wood & (tall > 2)
    if not open_: out[m] = (np.array(earth) * (sky + light * .2) * (1 - air[m]) + glow[m]).astype(np.float32)
    which = rng.choice(len(S), len(q), p=P); size = rng.lognormal(-.45, .60, len(q)).clip(.25, 2.4) if open_ else rng.normal(1, .17, len(q)).clip(.55, 1.45); shade = rng.uniform(.50, 1.35, len(q)) if kind in ("bush", "selva") else rng.uniform(.72, 1.22, len(q)); flip = rng.random(len(q)) < .5; stand = .55 + .45 * sst(.35, .6, fbm(x[q[:, 0], q[:, 1]] / 90, y[q[:, 0], q[:, 1]] / 90, 176, 2))
    side = np.sin(az); fore = np.cos(az)
    for (r, c), s, z, g, f, st in zip(q, which, size, shade, flip, stand):
        a, metres, stone = S[s]; h = max(2, round(metres * grown * z * scale / l[r, c])); h = h if h < 24 else round(h / 4) * 4; key = (s, h, f)
        if key not in cache: b = small(a, h); cache[key] = b[:, ::-1] if f else b
        b = cache[key]; w = b.shape[1]; low = round(h * .38) if stone else max(1, h // 14); top = r - h + low; x0 = c - w // 2; u = max(-top, 0)
        if u >= h: continue
        b = b[u:]; e = min(H, r + 1 if stone else top + h); b = b[:e - top - u]; cols = np.arange(x0, x0 + w) % W; u_ = (np.arange(w) + .5 - w / 2) / (w / 2) * .85; f_ = np.sqrt(1 - u_ * u_); v = np.array([fore[c], side[c]]); right = np.array([v[1], -v[0]])          # a crown is lit like a round body; thin bushes on a bare hill let some of the sun through and are never black against it
        N = -v[None] * f_[:, None] + right[None] * u_[:, None]; lit = np.clip(N @ d[:2] + .55 * d[2], .60 if kind == "pampa" else 0, 1); down = np.linspace(1.25, .10 if kind in ("bush", "selva") else .38, h)[u:u + len(b)][:, None]; L = (light[None, None] / math.pi * 1.9 * (lit[None, :, None] * down[..., None]) + sky * .85 * down[..., None]) * g * st
        i = np.ix_(np.arange(top + u, e), cols); cover = b[..., 3:]
        if stone and h > 5: k = np.clip((r + 1 - np.arange(top + u, e))[:, None] / h * 5 - rng.random(w)[None] * .9, 0, 1)[..., None]; cover = cover * k; b = np.dstack([b[..., :3] * k, cover])          # grass hides the foot
        out[i] = out[i] * (1 - cover) + (b[..., :3] * L * (1 - air[r, c]) + glow[r, c] * cover); al[i] = np.maximum(al[i], cover[..., 0])
    if kind == "pampa": out = out * .70 + (out @ np.array([.2126, .7152, .0722], np.float32))[..., None] * np.array([.30, .30, .285], np.float32)          # dry grass is paler than sand
    return out, al
