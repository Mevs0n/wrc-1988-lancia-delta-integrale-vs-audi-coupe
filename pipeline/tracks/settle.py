"""Seats the low plants of a finished road on the ground that is really there, without throwing the dice again: height, tilt and size in scatter.pack change, nothing else.
A tuft is a cross of flat cards up to a metre wide. Where the ground under it bends (ditch, edge of the road), the ground cuts the cards off on the slant and leaves wedges and strips with a sharp lower edge. So every tuft is laid on the plane that fits the ground under it best, made smaller until that plane fits, and taken away when nothing but a scrap would be left. At the edge of the road grass begins short and thin.

    STAGE=… DEM=… BUILD_DIR=… OUT=public/assets/… python3 pipeline/tracks/settle.py [check]        check = only counts the scraps, exit 1 when there are too many
Has to follow plants.py; test/seated.test.ts runs over all roads."""
import json, os, struct, subprocess, sys
import numpy as np
from core import fbm, sst
from plants import BUILD, HERE, OUT, R, TAU
from pack import read_pack, write_pack

LOW = ("meadow", "hay", "moss", "heather", "torga", "cushion", "berry", "fern", "bracken", "brake", "grass_short", "grass_tall", "sedge")          # classes that are tufts on the ground
SOFT = ("meadow", "hay", "moss", "heather", "fern", "grass_short", "grass_tall", "sedge", "torga", "cushion")                                             # those that begin small beside the road
LONG = ("log", "stick")                                                                                                                                  # these lie along their x axis
RIM = .22; HIDDEN = .30          # share of its height that the ground may hide of a tuft
ROOTED = getattr(R.c, "ROOTED", 0)                                                                                                                       # settings of the road: share of their height by which shrubs stand in the ground
UNEVEN = getattr(R.c, "UNEVEN", 0)                                                                                                                       # how far the sizes of single pines lie apart
VEG = os.path.join(HERE, "../../public/assets/veg/veg.pack")


def header(f):
    d = open(f, "rb").read(); n = struct.unpack("<I", d[4:8])[0]; return json.loads(d[8:8 + n])["meta"]["variants"]


def frame(p, reach):
    """Plane that fits the ground under a tuft: height at its foot, slopes along x and y, and how far the ground rises above it (metres)."""
    a = np.arange(8) * np.pi / 4; o = np.r_[[[0, 0]], np.c_[np.cos(a), np.sin(a)], .5 * np.c_[np.cos(a), np.sin(a)][::2]]; n = len(p); Q = p[:, None, :2] + o[None] * reach[:, None, None]; z = R.ground(Q.reshape(-1, 2)).reshape(n, -1)
    x, y = o[:, 0], o[:, 1]; gx, gy = z @ x / (x @ x), z @ y / (y @ y); z0 = z.mean(1); rest = z - z0[:, None] - gx[:, None] * x - gy[:, None] * y; return z0, gx / reach, gy / reach, rest.max(1)


def lay(q, W, V, m, tilt):
    """A log rests along its whole length: it follows the slope of the ground between its ends and sinks until no end hangs in the air."""
    k = slice(q["first"], q["first"] + q["count"]); w = W[k]; p = w[:, :3].copy().view(np.float32).astype(float); size = (w[:, 3] >> 8 & 255) / 100; yaw = (w[:, 3] & 255) / 256 * TAU; v = w[:, 3] >> 24
    H = np.array([V[n]["height"] if n in V else .2 for n in m["variants"]])[v] * size; B = np.array([V[n]["radius"] if n in V else .5 for n in m["variants"]])[v] * size; t = np.linspace(-.92, .92, 9); Q = p[:, None, :2] + (t[None] * B[:, None])[..., None] * np.stack([np.cos(yaw), np.sin(yaw)], 1)[:, None]
    z = R.ground(Q.reshape(-1, 2)).reshape(len(p), -1); g = z @ t / (t @ t); line = z.mean(1); rest = z - line[:, None] - g[:, None] * t; low = np.clip(-rest.min(1), 0, None); was = p[:, 2].copy(); p[:, 2] = line - .22 * H - np.minimum(low, .75 * H); ry = -np.arctan(np.clip(g / np.maximum(B, .05), -1.4, 1.4)); u = round(float(max(np.percentile(np.abs(ry), 99.5) / 7.4, .008)), 4)
    w[:, 2] = (np.round(p[:, 2] * 1024) / 1024).astype(np.float32).view(np.uint32); w[:, 3] = w[:, 3] & 0xff00ffff | np.uint32(8 << 16) | np.clip(np.round(ry / u) + 8, 0, 15).astype(np.uint32) << 20; q["tilt"] = u; q["lies"] = q["seated"] = True
    for i in q["variants"]: tilt[i] = u
    print(f"{q['name']:12s}{q['count']:8d}  laid down, {100 * (low > .75 * H).mean():.1f} % across a hollow, moved {np.percentile(p[:, 2] - was, [2, 50, 98]).round(2)} m, tilt step {u}")


def main(check):
    f, t = os.path.join(OUT, "scatter.pack"), os.path.join(BUILD, "settle.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f, t], check=True); m, a = read_pack(t); W = np.array(a["inst"]).reshape(-1, 16).copy().view(np.uint32); SD = np.array(a["sd"]).reshape(-1, 2); tilt = m["tilt"]; V = header(VEG); g = os.path.join(OUT, "litter.pack"); V = {**V, **(header(g) if os.path.exists(g) else {})}; bad = all_ = 0
    for q in m["classes"]:
        if q["name"] in LONG and q["count"] and not q.get("seated") and not check: lay(q, W, V, m, tilt)
        if q["name"] == "bush" and ROOTED and q["count"] and not q.get("seated") and not check:          # these shrubs are small trees: on open ground their stems go into the earth, so that the crown begins there and nobody sees a ball on a stick
            w = W[q["first"]:q["first"] + q["count"]]; H = np.array([V[n]["height"] if n in V else 0 for n in m["variants"]])[w[:, 3] >> 24]; z = w[:, 2].copy().view(np.float32) - ROOTED * H * (w[:, 3] >> 8 & 255) / 100; w[:, 2] = (np.round(z * 1024) / 1024).astype(np.float32).view(np.uint32); q["seated"] = True; print(f"bush        {q['count']:8d}  sunk by {(ROOTED * H).mean():.2f} m")
        if q["name"] == "pine" and UNEVEN and q["count"] and not q.get("seated") and not check:          # two shapes of nearly one height, one by one against the sky, look like a stamp: young and old ones side by side
            w = W[q["first"]:q["first"] + q["count"]]; k = (w[:, 3] >> 8 & 255) * np.exp(np.random.default_rng(23).normal(0, UNEVEN, len(w))); w[:, 3] = w[:, 3] & 0xffff00ff | np.clip(np.round(k), 26, 118).astype(np.uint32) << 8; q["seated"] = True; print(f"pine        {q['count']:8d}  sizes {np.percentile(np.clip(k, 26, 118) / 100, [5, 50, 95]).round(2)}")
        if q["name"] not in LOW or not q["count"] or q.get("seated") and not check: continue
        k = slice(q["first"], q["first"] + q["count"]); w = W[k]; p = w[:, :3].copy().view(np.float32).astype(float); size = (w[:, 3] >> 8 & 255) / 100; yaw = (w[:, 3] & 255) / 256 * TAU; v = w[:, 3] >> 24; old = np.array(tilt)[v]; H = np.array([V[n]["height"] if n in V else .3 for n in m["variants"]])[v]; B = np.array([V[n]["radius"] if n in V else .5 for n in m["variants"]])[v]
        s, d = SD[k, 0] / 20, SD[k, 1] / 200; o = np.abs(d) - R.edge(s, np.where(d < 0, -1, 1)); alive = size > .02
        def scraps(z, scale, ax, ay):
            """Share of its height that is hidden, for a tuft with foot z and slopes ax, ay."""
            r = np.maximum(B * scale * .6, .05); z0, gx, gy, up = frame(p, r); return (np.maximum(z0 - z, 0) + up + r * np.hypot(gx - ax, gy - ay) * .7) / (H * scale), z0, gx, gy
        tx, ty = ((w[:, 3] >> 16 & 15).astype(float) - 8) * old, ((w[:, 3] >> 20 & 15).astype(float) - 8) * old; c, n = np.cos(yaw), np.sin(yaw); a_, b_ = -np.tan(ty), np.tan(tx); near = alive & (np.abs(d) < 14)
        if check: was = scraps(p[:, 2], np.maximum(size, .05), c * a_ - n * b_, n * a_ + c * b_)[0]; w0 = float((was[near] > 2 * HIDDEN).mean()) if near.any() else 0; bad += int((was[near] > 2 * HIDDEN).sum()); all_ += int(near.sum()); print(f"{q['name']:12s}{q['count']:8d}  scraps {100 * w0:5.1f} %"); continue
        scale = size * (np.where(o < 1.3, .42 + .58 * sst(.05, 1.1, o + .5 * (fbm(p[:, 0] / 1.7, p[:, 1] / 1.7, 231, 2) - .5)), 1) if q["name"] in SOFT else 1)
        r = np.maximum(B * scale * .6, .05); fit = [np.array(x) for x in frame(p, r)]
        for _ in range(5):          # only those that do not fit yet
            i = np.flatnonzero(fit[3] > HIDDEN * H * np.maximum(scale, .05))
            if not len(i): break
            scale[i] *= .78
            for x, y in zip(fit, frame(p[i], np.maximum(B[i] * scale[i] * .6, .05))): x[i] = y
        few = ((np.random.default_rng(11).random(len(o)) > .30) | (o < 1.0)) if q["name"] == "meadow" else np.zeros(len(o), bool)          # low broad herbs in a row along the gravel look like scraps of felt: most of them give way to the blades of the hay
        z0, gx, gy, up = fit; share = up / (H * np.maximum(scale, .05)); gone = ~alive | (share > 1.3 * HIDDEN) | (H * scale < .055) | (H * scale < .13) & (o < 1.2) & (o > -9) & (q["name"] in SOFT) | few & (o < 1.25) & (o > -9) | (o < RIM * (2 if H.mean() > .5 else 1)) & (o > -9) & (q["name"] in SOFT)
        p[:, 2] = z0 - .10 * H * scale; ax, ay = c * gx + n * gy, -n * gx + c * gy; rx, ry = np.arctan(np.clip(ay, -1.4, 1.4)), -np.arctan(np.clip(ax, -1.4, 1.4)); own = np.random.default_rng(7).normal(0, .05, (len(p), 2)); rx, ry = rx + own[:, 0], ry + own[:, 1]
        u = round(float(max(np.percentile(np.abs(np.r_[rx, ry]), 99.5) / 7.4, .008)), 4); hx, hy = (np.clip(np.round(q_ / u) + 8, 0, 15).astype(np.uint32) for q_ in (rx, ry)); w[:, 2] = (np.round(p[:, 2] * 1024) / 1024).astype(np.float32).view(np.uint32); w[:, 3] = w[:, 3] & 0xff0000ff | np.where(gone, 1, np.clip(np.round(scale * 100), 2, 255)).astype(np.uint32) << 8 | hx << 16 | hy << 20; q["tilt"] = u; q["lies"] = q["seated"] = True
        for i in q["variants"]: tilt[i] = u
        print(f"{q['name']:12s}{q['count']:8d}  taken away {100 * (gone & alive).mean():5.1f} %, size {scale[~gone].mean() / size[alive].mean():.2f}, tilt step {u}")
    if check: print(f"{bad} of {all_} tufts beside the road are scraps"); sys.exit(1 if bad > .02 * max(all_, 1) else 0)
    write_pack(t, m, dict(inst=W.view(np.uint8).reshape(-1, 16), sd=np.array(a["sd"])), dict(inst="vertex", sd="vertex")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, f], check=True)


if __name__ == "__main__": main("check" in sys.argv[1:])
