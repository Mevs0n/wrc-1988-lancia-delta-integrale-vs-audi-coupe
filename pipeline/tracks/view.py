"""The mountains around a stage, seen from one place of its road and painted into the sky: the land of the game ends 140 m beside the road. Heights to the horizon from fetch.py view."""
import math
import numpy as np
from core import Terrain, fbm, sst
MIST = (.5 * np.eye(3) + .5 * np.array([.2126, .7152, .0722])[:, None]).round(4)                # haze over land is greyer than the sky above it
EARTH = 2 * 7.4e6                                                                             # a ray bends down with the air, so the earth looks larger


def mountains(R, sky, d, sun, power, s=1470.0, near=600.0, far=60000.0, skin=None):
    """sky (h, w, 3) with rows of directions d (h, w, 3); sun = direction, power = its light on a plate. Puts the mountains into it. skin = colours them once more with photographs (far.py)."""
    c = R.c; s, near = getattr(c, "EYE", (s, near)); wide = Terrain(c.VIEW, *c.ORIGIN); h, w = sky.shape[:2]; rows = np.flatnonzero((d[:, 0, 2] < (.60 if hasattr(c, "EYE") else .36)) & (d[:, 0, 2] > -.75)); az = np.arctan2(d[h // 2, :, 1], d[h // 2, :, 0]); eye = R.centre(np.array([s]))[0]; r = near * (far / near) ** np.linspace(0, 1, 900)
    def height(x, y, l): u, v = (q.reshape(x.shape) for q in R.to_map(np.stack([x.ravel(), y.ravel()], -1)).T); a = wide(u, v); inside = l < 2600; b = R.map(u, v) if inside.any() else a; k = sst(2600, 1500, l); return (a * (1 - k) + b * k) - R.base - l * l / EARTH + (bumps(x, y, l) if skin else 0)
    L = np.broadcast_to(r, (w, len(r))); X = eye[0] + np.cos(az)[:, None] * L; Y = eye[1] + np.sin(az)[:, None] * L; Z = height(X, Y, L); tan = (Z - eye[2] - 3.0) / L; top = np.maximum.accumulate(tan, 1); want = d[rows][:, 0, 2] / np.sqrt(1 - d[rows][:, 0, 2] ** 2)
    A = np.zeros((3, h, w))
    # first place on the ray that is as high as the row looks
    for j in range(w):
        i = np.searchsorted(top[j], want); hit = i < len(r); i = np.minimum(i, len(r) - 1); k = np.maximum(i - 1, 0); a, b = tan[j, k], tan[j, i]; f = np.where(i > 0, np.clip((want - a) / np.maximum(b - a, 1e-9), 0, 1), 0); l = r[k] * (1 - f) + r[i] * f; x, y = eye[0] + math.cos(az[j]) * l, eye[1] + math.sin(az[j]) * l; A[:, rows[hit], j] = l[hit], x[hit], y[hit]
    m = A[0] > 0; l, x, y = A[:, m]; e = np.clip(l * .004, 12, 120); z0 = height(x, y, l); gx = (height(x + e, y, l) - height(x - e, y, l)) / (2 * e); gy = (height(x, y + e, l) - height(x, y - e, l)) / (2 * e); N = np.stack([-gx, -gy, 0 * gx + 1], -1); steep = np.hypot(gx, gy); N /= np.linalg.norm(N, axis=-1, keepdims=True); up = z0 + R.base + l * l / EARTH
    # forest in its October colours, pastures on the ridges and the gentle places, rock where it is steep, the sea
    if hasattr(c, "EYE"): q = l <= near * 1.001; e = d[m][q]; x[q], y[q] = np.arctan2(e[:, 1], e[:, 0]) * near, e[:, 2] / np.sqrt(1 - e[:, 2] ** 2) * near * 2.2          # nearer than that the slope is painted on a wall around the eye
    n = lambda k, seed, o=3: fbm(x / k, y / k, seed, o); q = n(420, 131); fine = n(38, 132, 3); wood = sst(.40, .52, q + .10 * (fine - .5)) * sst(2150, 1750, up); tree = np.array([.046, .056, .030]) * (1 - sst(.45, .60, n(260, 133)))[:, None] + np.array([.092, .070, .036]) * sst(.45, .60, n(260, 133))[:, None]; grass = np.array([.120, .114, .066]); rock = np.array(getattr(c, "ROCK", (.24, .23, .21))); col = grass * (1 - wood[:, None]) + tree * wood[:, None]; low, high = getattr(c, "HILLS", ((.066, .066, .042), (.042, .047, .031))); col = np.array(low) * (1 - wood[:, None]) + np.array(high) * wood[:, None] if hasattr(c, "ROCK") else col; k = sst(*((.72, 1.15) if hasattr(c, "ROCK") else (.75, 1.15)), steep + .5 * (fine - .5))[:, None]; col = col * (1 - k * .8) + rock * k * .8; col *= (.55 + .9 * fine)[:, None]
    dots = 1.0
    if hasattr(c, "EYE"): crown = sst(.36, .64, .6 * n(6, 134, 3) + .4 * n(17, 135, 3)); near_ = np.exp(-l / 2600); near_ = near_ * (.45 if hasattr(c, "HILLS") else 1); dots = (1 + near_ * (1.3 * crown - .72) * (1 - .55 * k[:, 0]))[:, None]; col *= dots          # single trees and bushes on the slopes close by
    if hasattr(c, "SNOW"): tree = tree.mean(1, keepdims=True) * np.array([1.12, 1.0, .82]); col = np.where((wood > .5)[:, None] & (k < .4), tree * (.55 + .9 * fine)[:, None] * dots, col); north = -(N @ np.array([math.sin(-R.turn), math.cos(-R.turn), 0])); w = sst(c.SNOW, c.SNOW + 420, up - 330 * north + 420 * (fine - .5)) * (1 - .8 * sst(.95, 1.5, steep)) * (1 - .55 * wood); col = col * (1 - w[:, None]) + np.array([.80, .82, .85]) * w[:, None]          # deeper down on the slopes that look north
    if skin: col = skin(col / (dots * (.55 + .9 * fine)[:, None]), np.array(getattr(c, "ROCK", (.24, .23, .21))), k, x, y, z0, l, N, fine)
    lit = np.clip(N @ sun, 0, 1)[:, None]; shade = np.array([.62, .65, .69]) if hasattr(c, "GREY") else np.array([.20, .27, .38]); v = col * (power / np.pi * lit + shade * (.55 + .45 * N[:, 2:3]) * 1.3); sea = (up < 1.0)[:, None]; close = (l <= near * 1.001)[:, None]; v = v if hasattr(c, "EYE") else np.where(close, np.array([.075, .080, .058]), v); v = np.where(sea, np.array([.10, .15, .20]) + .5 * np.clip(d[m] @ (sun * (1, 1, -1)), 0, 1)[:, None] ** 40, v)
    air = 1 - np.exp(-l / (np.array([[1300.], [1200.], [1100.]]) * getattr(c, "AIR", 1.0) if hasattr(c, "GREY") else getattr(c, "AIR", .75 if skin else 1.0) * np.array([[21000.], [17000.], [12500.]]))).T; low = getattr(c, "MISTY", .25); air = low + (1 - low) * air if hasattr(c, "GREY") else air; glow = np.clip(d[m] @ sun, 0, 1)[:, None] ** 4; haze = (np.array(c.GREY[0]) * np.array(c.SEEN) * .92 if hasattr(c, "GREY") else (np.array(getattr(c, "HORIZON", (.47, .54, .60))) * np.array(getattr(c, "SEEN", (.34, .50, .82))) * (.86, .84, .80) @ MIST if skin else np.array([.17, .235, .33])) + np.array([.16, .13, .09]) * glow) * air; v = v * (1 - air) + haze; mountains.seen = m, np.maximum(l, near), x, y, steep, air, haze          # for the trees of wooded.py
    out = sky.copy(); out[m] = v
    if hasattr(c, "HILLS"): z = d[:, 0, 2]; low = np.where(np.abs(z) < .2, z, 9.0); edge = int(np.argmin(np.where(low > .02, low, 9.0))); gap = (d[..., 2] < d[edge, 0, 2]) & ~m; out[gap] = np.broadcast_to(out[edge][None], out.shape)[gap]          # from a high plateau the plain ends below the level of the eye: haze, not the dark lower half of the sky
    if hasattr(c, "SNOW") and not hasattr(c, "EYE"): flat = np.zeros((h, w), bool); flat[m] = close[:, 0]; flat[d[..., 2] < -.38] = True; out = near_wood(out, flat, math.atan2(sun[1], sun[0]), az)
    out[m] = out[m] / np.array(getattr(c, "SEEN", (.34, .50, .82))); print("mountains", round(float(m[rows].mean()), 2), "of the rows near the horizon, highest", round(float(np.degrees(np.arcsin(d[..., 2][m].max()))), 1), "degrees"); return out.astype(np.float32)          # the camera sees the sky through this filter (sky_seen in ambient.wgsl)


def bumps(x, y, l):
    """Outcrops and trees that heights every 30 m do not know: without them every ridge is a smooth curve."""
    return sst(500, 1500, l) * ((fbm(x / 140, y / 140, 171, 3) - .5) * 26 + (fbm(x / 26, y / 26, 172, 2) - .5) * 9)\
        + sst(110, 330, l) * sst(1500, 500, l) * ((fbm(x / 48, y / 48, 177, 3) - .5) * 9 + (fbm(x / 11, y / 11, 178, 2) - .5) * 3.4)          # the ridge close by: ribs and outcrops as high as a house, single rocks


def near_wood(v, flat, sun_az, az, seed=5, ground=(.150, .172, .205), tree=(.040, .044, .040), snow=1.0, bare=.12):
    """The nearest hillsides are no mountains any more: where they would be one flat colour (`flat`, h x w), a winter wood stands on snow, tree by tree, the far ones first."""
    from PIL import Image, ImageDraw
    h, w = flat.shape; u = h / 1024; K = max(1, round(4 / u)); T = 1000.0; r = np.random.default_rng(seed); rows = np.flatnonzero(flat.any(1)); a, b = rows[0], min(rows[-1] + 1, h * 5 // 8); n = b - a
    ground = np.array(ground) * (.45 + .75 * sst(.35, .65, fbm(np.arange(w)[None] / (34 * u) + 0 * np.arange(n)[:, None], np.arange(n)[:, None] / (7 * u) + 0 * np.arange(w)[None], seed, 3)))[..., None]; im = Image.fromarray(np.clip(ground * T, 0, 255).astype(np.uint8)).resize((w * K, n * K)); draw = ImageDraw.Draw(im)
    y, x = np.nonzero(flat[a:b]); k = r.choice(len(y), min(int(len(y) / (26 * u * u)), 14000), replace=False); k = k[np.argsort(y[k])]; first = np.argmax(flat[a:b], 0)
    for x0, y0 in zip(x[k], y[k]):
        near = min((y0 - first[x0]) / (90 * u), 1); tall = u * (9 + 26 * near) * r.uniform(.6, 1.25); wide = tall * r.uniform(.13, .20); lit = .5 + .5 * np.cos(az[x0] - sun_az); c = np.array(tree) * r.uniform(.6, 1.5) * (1.25 - .5 * lit) + np.array([.020, .026, .036]) * (1 - near) * snow; foot = y0 + tall * .5; leafless = r.random() < bare
        if leafless: c = np.array([.085, .078, .072]) * (tree[1] / .044) * r.uniform(.7, 1.2); wide *= .8
        for part in range(5):                                                                 # five tiers of branches, a little snow on each
            t = foot - tall * (part * .19 + .06); q = wide * (1 - part * .185) * r.uniform(.8, 1.15); g = r.uniform(.8, 1.25); draw.polygon([(K * (x0 - q), K * t), (K * (x0 + q), K * t), (K * (x0 + r.uniform(-.2, .2) * q), K * (t - tall * .30))], fill=tuple(int(e) for e in np.clip(c * g * T, 1, 255))); s = r.uniform(-.7, .3) * q; draw.line([(K * (x0 + s), K * (t - tall * .10)), (K * (x0 + s + .45 * q), K * (t - tall * .04))], fill=tuple(int(e) for e in np.clip((c * (.5 + .7 * (1 - snow)) + np.array([.075, .085, .10]) * snow) * T, 1, 255)), width=max(1, int(K * tall * .02)))
    new = np.asarray(im.resize((w, n), Image.BOX), float) / T; out = v.copy(); m = flat[a:b]; out[a:b][m] = new[m]; low = flat.copy(); low[a:b] = False; out[low] = new[-6:].mean((0, 1)); return out


def far_wood(v, d, sun, top, haze=.42, light=1.0):
    """A wooded hillside behind the plantation: without it the white sky shines between the trunks down to the ground and the wood stands at the end of the world. top = its mean height in degrees; the sky comes in as the camera sees it (times SEEN)."""
    h, w = v.shape[:2]; az = np.arctan2(d[h // 2, :, 1], d[h // 2, :, 0]); u = w / 2048; q = np.stack([np.cos(az), np.sin(az)], -1); line = top * (.45 + 1.1 * fbm(q[:, 0] * 2.1 + 7, q[:, 1] * 2.1 + 3, 151, 3)); el = np.degrees(np.arcsin(d[..., 2])); r = np.random.default_rng(17); x = np.arange(w)[:, None]; at = r.uniform(0, w, int(w / 3.2 / u)); tall = r.uniform(.25, 1.0, len(at)); line = line + np.max(tall * np.clip(1 - np.abs(x - at) / (3.4 * u * (.6 + .7 * tall)), 0, 1), 1) - .5; cover = np.clip((line[None] - el) / (180 / h) + .5, 0, 1)[..., None]          # the tops of its trees stand out against the sky
    flat = (cover[..., 0] > 0) & (el > -40); edge = v[np.argmin(np.abs(el[:, 0] - top - 3))].mean(0)
    out = near_wood(v, flat, math.atan2(sun[1], sun[0]), az, 11, tuple(np.array([.030, .036, .020]) * light), tuple(np.array([.030, .038, .022]) * light), 0.0, .05); k = haze * np.clip(1 - (line[None] - el) / 14, .25, 1)[..., None] * flat[..., None]; out = out * (1 - k) + edge * .55 * k; return (v * (1 - cover * flat[..., None]) + out * cover * flat[..., None]).astype(np.float32)
