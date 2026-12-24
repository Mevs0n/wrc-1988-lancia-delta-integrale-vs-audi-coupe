"""Crushed grey stone for the gravel roads: the seventh layer "stones" of stage/tex/tile_c.avif and the layer 6 of tile_n.avif, 1.5 x 1.5 m, from the scan "rock_ground" of Poly Haven (Rob Tuytel, CC0).
Its colour is brought to grey with the mean MEAN: road.wgsl gives it the colour of the country. Large spots are taken out, else the tile would repeat visibly.

    python pipeline/photo/gravel.py [folder with c.jpg, n.png (OpenGL), h.png of the scan, 2k]"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N

HERE = os.path.dirname(os.path.abspath(__file__)); STAGE = os.path.join(HERE, "../../public/assets/stage"); SRC = sys.argv[1]; LAYER, SIZE, MEAN = 6, 1024, .10
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); half = lambda a: a.reshape(SIZE, 2, SIZE, 2, -1).mean((1, 3))
c = half(lin(np.asarray(Image.open(f"{SRC}/c.jpg").convert("RGB")) / 255.0)); n = np.asarray(Image.open(f"{SRC}/n.png")).astype(float); n = half(n[..., :3] / (65535 if n.max() > 255 else 255) * 2 - 1); h = np.asarray(Image.open(f"{SRC}/h.png")).astype(float); h = half((h if h.ndim == 2 else h[..., 0])[..., None])[..., 0]
l = c @ (.2126, .7152, .0722); wide = N.gaussian_filter(l, 90, mode="wrap"); k = (l / wide) ** 1.35; own = c / l[..., None]; own = own / own.mean((0, 1)); c = (k / k.mean() * MEAN)[..., None] * (1 + (own - 1) * .8)                          # every stone keeps its own hue; the dust of the scan is taken off, so that pale chips lie on darker fines
gx, gy = -n[..., 0] / n[..., 2].clip(.2), n[..., 1] / n[..., 2].clip(.2); z = h - N.gaussian_filter(h, 90, mode="wrap"); z = (z - np.percentile(z, 1)) / np.ptp(np.percentile(z, (1, 99)))
C, Q = (np.asarray(Image.open(f"{STAGE}/tex/{f}.avif")) for f in ("tile_c", "tile_n")); r = np.s_[3 * SIZE:4 * SIZE]; old = Q[r].astype(float)          # which way the slopes of the other layers point
sx, sy = (np.sign(np.corrcoef(np.gradient(old[..., 2], axis=1 - i).ravel(), old[..., i].ravel())[0, 1]) for i in (0, 1)); print("signs", sx, sy, "check", np.corrcoef(np.gradient(h, axis=1).ravel(), gx.ravel())[0, 1].round(2), np.corrcoef(np.gradient(h, axis=0).ravel(), gy.ravel())[0, 1].round(2), "slope", gx.std().round(3))
print("mud", lin(C[r][..., :3] / 255.0).mean((0, 1)).round(4)); C = np.concatenate([C[:LAYER * SIZE], u8(np.dstack([srgb(c), z]))]); Q = np.concatenate([Q[:LAYER * SIZE], u8(np.dstack([sx * gx / 3.2 + .5, sy * gy / 3.2 + .5, z]))])
for a, f in ((C, "tile_c"), (Q, "tile_n")): Image.fromarray(a).save(f"{STAGE}/tex/{f}.avif", quality=80, subsampling="4:4:4", speed=6); print(f, a.shape, os.path.getsize(f"{STAGE}/tex/{f}.avif"))
j = json.load(open(f"{STAGE}/tex.json"))
for f in ("tile_c", "tile_n"): j[f]["layers"] = 7; j[f]["tiles"] = j[f]["tiles"][:6] + [["stones", 1.5]]
json.dump(j, open(f"{STAGE}/tex.json", "w"))
