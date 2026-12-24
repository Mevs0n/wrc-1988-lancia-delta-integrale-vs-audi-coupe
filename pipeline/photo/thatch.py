"""The layer "turf" of stage/tex/tile_c.avif and tile_n.avif: old and new blades of grass lying on each other, 2 x 2 m, without a seam. It closes the ground between the tufts.

    python pipeline/photo/thatch.py [folder of the two pictures] [folder for the new ones]"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N

HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, "../../public/assets/stage/tex"); SRC = sys.argv[1] if len(sys.argv) > 1 else TEX; OUT = sys.argv[2] if len(sys.argv) > 2 else SRC
LAYER, SIZE, SS, METRES = 2, 1024, 3, 2.0; n = SIZE * SS; mm = n / METRES / 1000; rng = np.random.default_rng(11); lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
col = np.tile(np.array([.030, .024, .014], np.float32), (n, n, 1)); h = N.gaussian_filter(rng.standard_normal((n, n)).astype(np.float32), 40, mode="wrap"); h = h / h.std() * .15; swirl = [N.gaussian_filter(rng.standard_normal((n, n)).astype(np.float32), 260, mode="wrap") for _ in range(2)]; way = np.arctan2(swirl[1], swirl[0])
def lay(x, y, a, w, colour, high):                                          # one stroke of the pen: a stripe of every blade
    px = np.round(x - np.sin(a) * w).astype(int) % n; py = np.round(y + np.cos(a) * w).astype(int) % n; col[py, px] = colour; h[py, px] = high


def crumbs(part, k=1500):                                                    # broken stalks and brown leaves that lie between the blades
    for size, wide, many, tint in (((5, 38), (1.0, 3.2), k, (.120, .088, .050)), ((22, 42), (13, 24), 9, (.150, .085, .036))):
        x0, y0 = rng.uniform(0, n, (2, many)); L = rng.uniform(*size, many) * mm; W = rng.uniform(*wide, many) * mm; a = rng.uniform(0, 6.3, many)[:, None]; t = np.linspace(0, 1, 160)[None]; c = np.array(tint) * rng.uniform(.4, 1.5, (many, 1)) * rng.uniform(.9, 1.1, (many, 3)); x, y = x0[:, None] + np.cos(a) * L[:, None] * t, y0[:, None] + np.sin(a) * L[:, None] * t; shape = np.sin(np.pi * t) ** .6 if wide[0] > 9 else 1
        for v in np.linspace(-1, 1, 61 if wide[0] > 9 else 11): lay(x, y, a, W[:, None] * .5 * v * shape, (c * (1.25 if abs(v) < .05 else .85 + .2 * v))[:, None], part / 30 + .25 + .1 * abs(v))


for part in range(30):
    if part % 3 == 0: crumbs(part)
                                                         # thirty layers, the old ones below
    k = 620; at = rng.uniform(0, n, (k, 2)); L = rng.uniform(70, 330, k) * mm; W = rng.uniform(1.0, 3.4, k) * mm; i = at.astype(int); a0 = way[i[:, 1], i[:, 0]] + rng.normal(0, .55, k); bend = rng.normal(0, .9, k); new = rng.random(k) < .06 + .30 * part / 30; tone = rng.uniform(.35, 1.5, k) * (.45 + .55 * part / 29)
    c = np.where(new[:, None], np.array([.095, .112, .046]) * rng.uniform(.8, 1.2, (k, 3)), np.array([.215, .176, .108]) * rng.uniform(.75, 1.2, (k, 1)) * rng.uniform(.93, 1.07, (k, 3))) * tone[:, None]; t = np.linspace(0, 1, 760)[None]; a = a0[:, None] + bend[:, None] * t; step = L[:, None] / t.size; x = at[:, :1] + np.cumsum(np.cos(a) * step, 1); y = at[:, 1:] + np.cumsum(np.sin(a) * step, 1); x += at[:, :1] - x.mean(1, keepdims=True); y += at[:, 1:] - y.mean(1, keepdims=True); arch = np.sin(np.pi * t) * rng.uniform(.1, .5, (k, 1))
    for v in np.linspace(-1, 1, 13):
        lay(x, y, a, W[:, None] * .5 * np.minimum(1, 6 * (1 - t)) * v, (c * (1.14 if abs(v) < .2 else .86 + .14 * (v < 0)))[:, None], part / 30 + arch + .06 * (1 - v * v))
low = N.gaussian_filter(h, 9, mode="wrap"); col *= np.clip(1 - 2.6 * np.maximum(low - h, 0), .12, 1)[..., None]; down = lambda a: a.reshape(SIZE, SS, SIZE, SS, -1).mean((1, 3)); c, z = down(col), down(h[..., None])[..., 0]; s = N.gaussian_filter(z, .7, mode="wrap") * .007; d = METRES / SIZE; gx, gy = (np.roll(s, -1, 1) - np.roll(s, 1, 1)) / (2 * d), (np.roll(s, -1, 0) - np.roll(s, 1, 0)) / (2 * d); z = (z - z.min()) / np.ptp(z)
C, Q = (np.asarray(Image.open(os.path.join(SRC, f))).copy() for f in ("tile_c.avif", "tile_n.avif")); r = np.s_[LAYER * SIZE:(LAYER + 1) * SIZE]; old = lin(C[r][..., :3] / 255.0); print("mean before", old.mean((0, 1)).round(3), "after", c.mean((0, 1)).round(3), "slope", Q[r][..., :2].std((0, 1)), np.std(gx) / 3.2 * 255)
sign = np.sign(np.corrcoef(np.gradient(Q[r][..., 2].astype(float), axis=0).ravel(), Q[r][..., 1].astype(float).ravel())[0, 1]); signx = np.sign(np.corrcoef(np.gradient(Q[r][..., 2].astype(float), axis=1).ravel(), Q[r][..., 0].astype(float).ravel())[0, 1]); print("signs", signx, sign)
u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); C[r][..., :3] = u8(srgb(c))
if C.shape[-1] == 4: C[r][..., 3] = u8(z)
Q[r] = u8(np.dstack([signx * gx / 3.2 + .5, sign * gy / 3.2 + .5, z])); os.makedirs(OUT, exist_ok=True)
for a, f, q in ((C, "tile_c", 80), (Q, "tile_n", 80)): Image.fromarray(a).save(os.path.join(OUT, f + ".avif"), quality=q, subsampling="4:4:4", speed=6); print(f, os.path.getsize(os.path.join(OUT, f + ".avif")))
