"""Overalls and helmets of the teams: repaints the grey suit, its red bands and the stripes of the helmet in assets/car/period/driver_base.avif.
    python suits.py <folder with driver.raw.pack> [size=4096]   ->  assets/car/suits/<team>.avif, chosen in src/render/car.ts (suitOf)
The colours follow the paint of the cars; no photo of these crews could be had, so they are guesses, and there is no lettering on them."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../lib")]
import dash

# suit, bands, stripes of the helmet (sRGB)
TEAMS = dict(martini=((168, 165, 162), (176, 28, 30), (24, 42, 104)), audi=((161, 158, 156), (150, 22, 24), (38, 38, 40)), ford=((34, 58, 122), (208, 206, 198), (30, 56, 128)), mazda=((166, 163, 161), (28, 66, 142), (28, 66, 142)), toyota=((172, 32, 30), (210, 208, 200), (168, 26, 26)), bmw=((167, 164, 161), (26, 48, 112), (170, 28, 30)), plain=((92, 95, 100), (150, 30, 28), (58, 60, 52)))
CARS80 = os.path.join(HERE, "../../public/assets/car"); opt = dict(a.split("=") for a in sys.argv[2:]); size = int(opt.get("size", 4096))
a = np.array(Image.open(os.path.join(CARS80, "period/driver_base.avif")).convert("RGB")); f = a.astype(np.float32); lum = f.mean(2); r, g, b = f[..., 0], f[..., 1], f[..., 2]
meta, arr = dash.load(os.path.join(sys.argv[1], "driver.raw.pack"))
def texels(node, pick=None):
    """Texels of a part of the figure; pick(middle, size, colour) chooses among its loose pieces."""
    n, out = dash.NODE(meta, node), []
    for d in (d for d in n["draws"] if d["kind"] == "opaque"):
        _, p, uv = dash.corners(arr, n, d)
        if pick:
            c, mid, box = dash.parts(p); q = np.clip((uv.mean(1) * a.shape[0]).astype(int), 0, a.shape[0] - 1); col = f[q[:, 1], q[:, 0]]; o = np.argsort(c, kind="stable"); med = np.array([np.median(x, 0) for x in np.split(col[o], np.cumsum(np.bincount(c))[:-1])]); uv = uv[pick(mid, box, med)[c]]
        out.append(uv)
    return dash.fill(a.shape, np.concatenate(out), 2)
neutral = lambda c: (np.ptp(c, axis=1) < 12) & (c.mean(1) > 60) & (c.mean(1) < 100)
suit = texels("cloth", lambda m, s, c: neutral(c) & (s.max(1) > .02)) | texels("body", lambda m, s, c: neutral(c) & (c.mean(1) > 74) & (s.max(1) > .08) & (m[:, 1] > -.2) & (m[:, 0] < -.1))                 # jacket, and the legs, which belong to the body; the belts stay red
suit &= ~texels("hands") & ~texels("body", lambda m, s, c: (m[:, 0] > .05) | ((c.mean(1) < 58) & (s.max(1) > .3)))          # not the gloves, not the seats
red = (r > 1.6 * g) & (r > 60); band = nd.binary_opening(suit & red, iterations=1); pale = suit & (lum > 150); suit &= ~nd.binary_dilation(band) & ~pale; band = nd.binary_dilation(band) & ~pale
head = texels("head"); stripe = head & ~suit & ~texels("body") & (lum < 62) & (r - b > 3) & ~red & nd.binary_dilation(head & (lum > 165), iterations=60); stripe = nd.binary_closing(nd.binary_dilation(nd.binary_opening(stripe, iterations=2), iterations=2), iterations=14) & head & ~suit & (lum < 150)          # olive stripes on the white shell
print("suit %.1f %%, bands %.1f %%, stripes %.1f %% of the picture" % tuple(100 * m.mean() for m in (suit, band, stripe)))
w = suit.astype(np.float32); weave = lum / np.maximum(nd.uniform_filter(lum * w, 31) / np.maximum(nd.uniform_filter(w, 31), 1e-3), 8); os.makedirs(os.path.join(CARS80, "suits"), exist_ok=True)           # folds and weave without the dark patches
hand = texels("hands"); glove = hand & (g > r - 6) & (np.ptp(f, axis=2) < 48) & (lum > 78) & (lum < 215); glove = nd.binary_opening(glove, iterations=1); glove |= hand & nd.binary_dilation(hand & red, iterations=3) & (lum < 160);          # the red labels too, on gloves of every team
yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]          # light parts of the gloves: greenish leather becomes unbleached cloth
knit = 1 + .10 * np.sin(xx * 2 * np.pi / 7) * np.sin(yy * 2 * np.pi / 7) + .05 * nd.gaussian_filter(np.random.default_rng(3).standard_normal(a.shape[:2]).astype(np.float32), 1.2) * 4; gl = np.clip(lum / np.median(lum[glove]), .76, 1.10) ** .7 * knit; f[glove] = (np.array((131, 124, 110), np.float32) * gl[..., None])[glove]; print("gloves %.1f %%" % (100 * glove.mean()))
def worn(shape, seed=8):
    """A season on the shell: hair-thin scratches, most of them in bundles where it knocks against the cage, dull patches and a little road dust. Factor on the colour."""
    rng = np.random.default_rng(seed); n = shape[0]; im = Image.new("L", (n, n), 128); pen = ImageDraw.Draw(im)
    for _ in range(n * n // 22000):
        x, y, turn = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, np.pi)
        for _ in range(rng.integers(1, 7)):
            u, v, w, long = x + rng.normal(0, 16), y + rng.normal(0, 16), turn + rng.normal(0, .22), rng.gamma(2, 13); pen.line([(u, v), (u + long * np.cos(w) * .5, v + long * np.sin(w) * .5 + rng.normal(0, 1.5)), (u + long * np.cos(w), v + long * np.sin(w))], fill=int(128 + rng.choice([-1, -1, 1]) * rng.uniform(18, 58)), width=int(rng.choice([1, 1, 1, 2])))
    lines = nd.gaussian_filter(np.asarray(im, np.float32) - 128, .6) / 255; cloud = sum(nd.zoom(nd.gaussian_filter(rng.standard_normal((n // q,) * 2), 1.5), q, order=1) * k for q, k in ((64, .11), (16, .06))); return (1 + lines + np.clip(cloud, -.09, .04)).astype(np.float32)
# edges: drawn softly along a smoothed outline, since the masks follow single texels and make stairs on the sleeves; loose spots beside the vents of the helmet go
def big(m, least): c, n = nd.label(m, np.ones((3, 3))); return (np.bincount(c.ravel()) >= least)[c] & m
def soft(m, where, wide):
    """1 inside the mask, 0 outside, across about two texels, along an outline smoothed over so many; only what lies in `where` counts."""
    k = where.astype(np.float32); q = nd.gaussian_filter(m * k, wide) / np.maximum(nd.gaussian_filter(k, wide), 1e-3); return np.clip((q - .5) * wide * 1.6 + .5, 0, 1) * k
cloth = suit | band; stripe = big(stripe, 500); pale = lum > 150; ring = head & ~suit & ~pale & nd.binary_dilation(stripe, iterations=3); stripe |= ring & ~nd.binary_dilation(head & pale & ~stripe, iterations=3)          # the blurred rim of a stripe: white where the shell begins, else stripe
shell = head & ~suit & (pale | ring | stripe); trim, line_ = soft(band, cloth, 3.), soft(stripe, shell, 3.); shell |= nd.binary_dilation(shell, iterations=14) & ~head & ~suit & pale & (r - b > 10)                    # and the margin round each piece, which shows at its seams in small pictures
white = np.clip(lum / np.median(lum[head & (lum > 150)]), .8, 1.1) * ~nd.binary_dilation(stripe, iterations=5) + nd.binary_dilation(stripe, iterations=5); use = worn(a.shape[:2]); SHELL = np.array((172, 169, 167), np.float32)                                    # the shell of the old picture is cream, which looks green in the blue light of a cabin
for team, (main, second, line) in TEAMS.items():
    o = f.copy(); k = np.clip(weave, .7, 1.25) ** (.5 if np.mean(main) > 140 else .9); k = np.where(band, np.clip(lum / np.median(lum[band]), .7, 1.2) ** .6, k)[..., None]                    # a light cloth shows less of its weave
    mix = lambda a, b, t: np.array(a, np.float32) * (1 - t[..., None]) + np.array(b, np.float32) * t[..., None]
    o[cloth] = (mix(main, second, trim) * k)[cloth]; o[shell] = (mix(SHELL, line, line_) * (white * use)[..., None])[shell]
    im = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)); im = im if size == 4096 else im.resize((size, size), Image.LANCZOS); p = os.path.join(CARS80, "suits", team + ".avif"); im.save(p, quality=80, subsampling="4:4:4", speed=8); print(team, os.path.getsize(p) // 1024, "KB")
