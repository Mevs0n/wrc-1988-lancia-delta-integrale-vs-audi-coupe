"""The mountains of view.py once more, as sharp as the screen can show them: a band around the horizon, 8192 pixels wide, in place of the 2048 of the sky. Heights are real; the skin of the slopes, scrub, stones and cliffs, comes from two photographs taken from the air.

    curl -o PHOTOS/NAME.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/NAME/NAME_diff_2k.jpg"        aerial_rocks_04, aerial_rocks_02 (CC0)
    STAGE=evisa DEM=dem.npz VIEW=view.npz BUILD_DIR=... OUT=public/assets/corse python far.py PHOTOS      -> OUT/sky/horizon.avif
rgb = light / LIGHT, gamma 2.2, as the sky stores it (divided by SEEN); alpha = land or sky. The band reaches from LOW to HIGH degrees (FAR_TOP of the stage, where a mountain stands higher than 29; nothing above 37 is painted): Road.light.far says so to the game."""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "film"), os.path.join(HERE, "../light")]
from film import R, STAGE as OUT
from core import fbm, sst
from view import mountains
from wooded import WOODS, plant
c = R.c; vars(c).update(getattr(c, "FAR_LAND", {})); c.EYE = getattr(c, "EYE", (800.0, 230.0)); W, LOW, HIGH, LIGHT, SS, PARTS = 8192, -7.0, getattr(c, "FAR_TOP", 29.0), 2.0, 2, 32; H = round((HIGH - LOW) / 360 * W / 4) * 4
AZ, EL = math.radians(c.SUN["azimuth"]) - R.turn, math.radians(c.SUN["elevation"]); DIR = np.array([math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), math.sin(EL)]); SUN = np.array(c.SUN["color"]) * c.SUN["power"]
GREEN = np.array(dict(maquis=(.84, 1.10, .70), firs=(.90, 1.06, .82), mato=(.94, 1.05, .78), sintra=(.90, 1.06, .80), douglas=(.80, 1.04, .84), bush=(.84, 1.08, .74), selva=(.88, 1.10, .70), taiga=(.84, 1.06, .78), moors=(.90, 1.0, .92)).get(c.WOOD, (1, 1, 1)))                  # the hills of view.py are the colour of October
WOODED = dict(winter=(.22, .42), south=(.25, .45), firs=(.36, .54), sintra=(.25, .45), mato=(.28, .48), douglas=(.10, .28), bush=(.12, .30), selva=(.05, .20), taiga=(.08, .26), moors=(.08, .26)).get(c.WOOD, (.42, .60))                      # how much of the slopes carries trees, 0 … 1 of a slow noise
STONY = dict(south=.30, mato=.42, maquis=.55, firs=.75, sintra=.45, crete=.50, savanna=.70, douglas=.12, bush=.12, selva=.10, taiga=.08, moors=.08, vinter=.10, pampa=.40).get(c.WOOD, 1.0)                # hills wooded up to the ridges: little bare stone, softer light and dark
LUM = np.array([.2126, .7152, .0722])


class Photo:
    """A tile seen from the air: how bright against its mean, and how much of it is stone (the stones are grey, what grows is not). metres = how much land it covers here; more than in reality, so that its tufts are bushes."""
    def __init__(self, path, metres):
        a = (np.asarray(Image.open(path).convert("RGB")) / 255.0) ** 2.2; l = a @ LUM; grey = 1 - np.ptp(a, 2) / np.maximum(a.max(2), 1e-4); m = np.dstack([l / l.mean(), sst(.28, .50, grey)]).astype(np.float32); self.levels, self.metres = [m], metres
        while len(m) > 4: m = m.reshape(len(m) // 2, 2, len(m) // 2, 2, 2).mean((1, 3)); self.levels.append(m)

    def __call__(self, u, v, pixel):
        """pixel = metres that one pixel of the picture covers."""
        out = np.empty((len(u), 2), np.float32); lod = np.clip(np.log2(np.maximum(pixel * len(self.levels[0]) / self.metres, 1)), 0, len(self.levels) - 1.001); k = np.round(lod).astype(int)
        for i in np.unique(k):
            q = k == i; m = self.levels[i]; n = len(m); x, y = u[q] / self.metres * n - .5, v[q] / self.metres * n - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; g = lambda a, b: m[(y0 + b) % n, (x0 + a) % n]
            out[q] = (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
        return out


def skin(col, rock, steep, x, y, z, l, N, fine):
    pixel = l * 2 * math.pi / (W * SS); side = np.abs(N[:, :2]); side = side[:, 0] / np.maximum(side.sum(1), 1e-6); side = sst(.35, .65, side)[:, None]; a, b = np.cos(.7), np.sin(.7)
    # slopes from above, turned and at two sizes, so that the tile does not show; cliffs from the side
    top = SLOPE(x * a - y * b, x * b + y * a, pixel); big = WIDE(x * b + y * a, y * b - x * a, pixel); wall = CLIFF(y, -z, pixel) * side + CLIFF(x, -z, pixel) * (1 - side); k = np.exp(-(l / 900) ** 2)[:, None]; top = top * (1 - k) + SLOPE(3.4 * (x * a - y * b), 3.4 * (x * b + y * a), 3.4 * pixel) * k; wall = wall * (1 - k) + (CLIFF(3 * y, -3 * z, 3 * pixel) * side + CLIFF(3 * x, -3 * z, 3 * pixel) * (1 - side)) * k; up = sst(.55, .80, N[:, 2:3]); near = top * up + wall * (1 - up)
    light = near[:, :1] ** .9 * (.45 + .55 * big[:, :1]); bare = np.clip(near[:, 1:] * (.30 + .45 * big[:, 1:]) + steep * .9 * (.35 + .65 * near[:, 1:]), 0, 1); plants = col * GREEN * (1 + .3 * (fine - .5)[:, None])
    crowns = (sst(.50, .62, fbm(x / 13, y / 13, 173, 2)) * sst(*WOODED, fbm(x / 330, y / 330, 174, 3)) * np.exp(-pixel / 3))[:, None] * (1 - steep); bare = bare * (1 - .8 * crowns); light = light * (1 - .55 * crowns); bare = bare * STONY; light = 1 + (light - 1) * (.45 + .55 * STONY); snow = sst(.22, .50, col.mean(1, keepdims=True)); bare = bare * (1 - .65 * snow); light = 1 + (light - 1) * (1 - .6 * snow)
    return (plants * (1 - bare) + rock * bare) * light


def part(i):
    n = W * SS // PARTS; h = H * SS; el = np.radians(HIGH - (np.arange(h) + .5) / h * (HIGH - LOW)); az = math.pi - (np.arange(i * n, (i + 1) * n) + .5) / (W * SS) * 2 * math.pi; e, a = np.meshgrid(el, az, indexing="ij"); d = np.stack([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)], -1)
    v = mountains(R, np.full((h, n, 3), np.nan, np.float32), d, DIR, SUN, skin=skin); land = np.isfinite(v[..., 0]); v = np.where(land[..., None], v, 0); extra = np.zeros((h, n, 10), np.float32)
    if c.WOOD in WOODS: m, l, x, y, steep, air, haze = mountains.seen; extra[m] = np.concatenate([np.stack([l, x, y, steep], -1), np.broadcast_to(air, haze.shape), haze / np.array(c.SEEN)], -1)
    f = lambda q: q.reshape(H, SS, n // SS, SS, -1).mean((1, 3)); al = f(land.astype(np.float32)[..., None]); return np.concatenate([f(v) / np.maximum(al, 1e-3), al, extra[SS // 2::SS, SS // 2::SS]], -1).astype(np.float32)


if __name__ == "__main__":
    P = sys.argv[1]; SLOPE, WIDE, CLIFF = Photo(os.path.join(P, "aerial_rocks_04.jpg"), 260), Photo(os.path.join(P, "aerial_rocks_04.jpg"), 1500), Photo(os.path.join(P, "aerial_rocks_02.jpg"), 300)
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex: a = np.concatenate(list(ex.map(part, range(PARTS))), 1)
    if c.WOOD in WOODS:          # every tree on the slopes by itself
        e = a[..., 4:]; shade = np.array([.62, .65, .69]) if hasattr(c, "GREY") else np.array([.20, .27, .38]); s = np.array(c.SEEN); a[..., :3], a[..., 3] = plant(a[..., :3], a[..., 3], e[..., 0], e[..., 4:7], e[..., 7:10], e[..., 1], e[..., 2], e[..., 3], c.WOOD, W / (2 * math.pi), (DIR, SUN / s), shade * 1.3 / s, math.pi - (np.arange(W) + .5) / W * 2 * math.pi)
    from scipy.ndimage import distance_transform_edt as edt
    e = edt(a[..., 3] < .5, return_distances=False, return_indices=True); rgb = a[e[0], e[1], :3]; top = np.maximum(rgb.max(2, keepdims=True), 1e-3); most = .95 * LIGHT; rgb = rgb * (most * (1 - np.exp(-top / most)) / top);          # too bright for the picture: darker as a whole, or red is cut off first and pale rock turns turquoise
    print("brightest", rgb.max((0, 1)).round(2)); f = os.path.join(OUT, "sky/horizon.avif"); os.makedirs(os.path.dirname(f), exist_ok=True)
    Image.fromarray(np.round(np.dstack([np.clip(rgb / LIGHT, 0, 1) ** (1 / 2.2), a[..., 3]]) * 255).astype(np.uint8), "RGBA").save(f, quality=60, speed=6); print(f, a.shape, os.path.getsize(f), "bytes")
