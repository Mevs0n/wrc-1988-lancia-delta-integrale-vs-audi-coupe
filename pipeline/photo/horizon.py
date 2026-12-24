"""The far mountains of open country, from photographs: two panoramas of Poly Haven (CC0), all around, from 1.25 degrees below the horizon to 10 above it -> public/assets/sky/horizon.avif, 8192 x 512.

    curl -o PHOTOS/NAME.jpg "https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/NAME.jpg"        for both names below
    python -I pipeline/photo/horizon.py PHOTOS public/assets/sky/horizon.avif
Upper half: kiara_5_noon (bare mountains: Greece, Argentina), lower half: drakensberg_solitary_mountain (a long blue escarpment: Kenya). rgb = the land, brought to one mean brightness, alpha = land or sky.
What stands close to the camera of the photographer would seem to travel along with the car. Those directions are covered with the mirrored other half, joined where the ridge dips. The sun of the photograph lies at the column SUN of each half: src/render/wgsl/passes.wgsl turns it to the sun of the stage, so that the slopes are lit from the right side."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None; LO, HI, W, H = -1.25, 10.0, 8192, 256; MEAN = .17
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)


def strip(path):
    """The band around the horizon, and the row where the land begins in every column: the sky is smooth, the first edge from above is the ridge."""
    m = Image.open(path).convert("RGB"); w, h = m.size; a = np.asarray(m.crop((0, int(h * (.5 - HI / 180)), w, int(h * (.5 - LO / 180)))).resize((W, H), Image.LANCZOS)).astype(np.float32); small = np.asarray(m.resize((1024, 512), Image.BOX)).astype(float).sum(2)
    g = nd.gaussian_filter(a, (1, 1, 0)); d = np.abs(g[4:] - g[:-4]).sum(2); t = np.array([np.argmax(np.r_[c, 999] > 15) for c in d.T]) + 4.0; b = nd.gaussian_filter(small, 2); sun = np.unravel_index(b.argmax(), b.shape)[1] / 1024; return lin(a / 255), nd.median_filter(t, 17, mode="wrap"), sun


def bent(col, top, new):
    """Columns pulled down or up so that the ridge comes to the row `new`; the foot stays."""
    y = np.arange(H)[:, None]; src = np.where(y < new, top - (new - y), top + (y - new) * (H - 1 - top) / np.maximum(H - 1 - new, 1)); x = np.broadcast_to(np.arange(col.shape[1]), src.shape); return np.stack([nd.map_coordinates(col[..., c], [np.clip(src, 0, H - 1), x], order=1) for c in range(3)], -1)


def ring(a, t, start, end, mirror, low, haze):
    """Columns start … end (over the edge of the picture) as they are, the rest = the columns `mirror` turned round, their ridges `low` times as high."""
    n = (end - start) % W; k = np.arange(start, start + n) % W; rest = W - n; u = np.linspace(mirror[1], mirror[0], rest); q = np.round(u).astype(int) % W; foot = H * (HI / (HI - LO)); x = np.arange(rest); near = np.minimum(1, np.minimum(x, rest - 1 - x) / 260); near = near * near * (3 - 2 * near)
    want = foot - (foot - t[q]) * (1 + (low - 1) * near); ends = np.array([t[k[-1]] - want[0], t[k[0]] - want[-1]]); fall = lambda x: np.clip(1 - x / 240, 0, 1) ** 2 * (1 + 2 * np.clip(x / 240, 0, 1)); want = want + ends[0] * fall(x) + ends[1] * fall(rest - 1 - x)
    b = bent(a[:, q], t[q], want); grey = np.array([.30, .37, .47]) * .5; b = b + (grey - b) * (haze * near)[None, :, None]; out, top = np.empty_like(a), np.empty(W); out[:, k], top[k] = a[:, k], t[k]; r = np.arange(end, end + rest) % W; out[:, r], top[r] = b, want
    for at in (end % W, start % W):                                                                       # a soft joint
        i = np.arange(at - 24, at + 24) % W; g = nd.gaussian_filter1d(out[:, i], 7, axis=1, mode="nearest"); w = (1 - np.abs(np.linspace(-1, 1, 48)))[None, :, None]; out[:, i] = out[:, i] * (1 - w) + g * w
    return out, top


def finish(a, top):
    y = np.arange(H)[:, None] + .5; alpha = np.clip(y - top + .3, 0, 1); i = np.clip(np.maximum(np.arange(H)[:, None], np.ceil(top + 2.5).astype(int)[None]), 0, H - 1); a = np.take_along_axis(a, i[..., None], 0); land = alpha > .99; l = (a @ (.2126, .7152, .0722)); a = a * (MEAN / l[land].mean()); return np.concatenate([srgb(np.clip(a, 0, 1)), alpha[..., None]], -1)


def main(photos, out):
    a, t, s0 = strip(os.path.join(photos, "kiara_5_noon.jpg")); one = finish(*ring(a, t, 3075, 6800, (3075, 6800), .84, .12))
    a, t, s1 = strip(os.path.join(photos, "drakensberg_solitary_mountain.jpg")); two = finish(*ring(a, t, 8165, 3080, (8165, W + 3080), .66, .25))
    p = np.concatenate([one, two]); Image.fromarray(np.round(p * 255).astype(np.uint8), "RGBA").save(out, quality=72, speed=6); print("SUN", round(s0, 4), round(s1, 4), os.path.getsize(out), "bytes"); return p


if __name__ == "__main__":
    p = main(*sys.argv[1:3])
    if len(sys.argv) > 3: sky = np.array([.55, .70, .88]); v = p[..., :3] * p[..., 3:] + sky * (1 - p[..., 3:]); v = np.concatenate([np.concatenate([v[k * H:(k + 1) * H, i * 2048:(i + 1) * 2048] for i in range(4)]) for k in (0, 1)]); Image.fromarray(np.round(v * 255).astype(np.uint8)).save(sys.argv[3])
