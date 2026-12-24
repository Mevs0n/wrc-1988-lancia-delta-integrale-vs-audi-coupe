"""Which faces of a body the driver may see over the dashboard: bonnet, wings, wipers. From the seat the game draws only the draws marked `hero`; a face of the bonnet that is missing there is a hole through which one sees the road.
    python pipeline/cars80/hero.py assets car/exterior.raw.pack ...      # the last step for every new body (build.py leaves it out), then squeeze.mjs. assets: folder with <inside>/cabin.raw.pack from unsqueeze.mjs
Checked by test/holes.test.ts."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import pack

SKY = [Vector(v).normalized() for v in ((0, .15, 1), (.7, .2, 1), (-.7, .2, 1), (0, 1, .35), (0, 1, 1.2), (1, .3, .3), (-1, .3, .3), (.5, 1, .15), (-.5, 1, .15), (0, -.35, 1), (1, 0, .05), (-1, 0, .05))]
EYES = [Vector(v) for v in ((-.365, -.285, 1.14), (0, -.55, 1.22), (-.365, -.20, 1.17), (-.30, -.285, 1.12), (-.43, -.285, 1.16), (0, -.45, 1.25))]      # src/game/cameras.ts, and a little around them for a head that moves
SPOTS = np.array([(1/3, 1/3, 1/3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9), (.48, .48, .04), (.48, .04, .48), (.04, .48, .48)])


def ahead(p):
    """in front of the windscreen pillars and below the glass, the same border as in the test, a little wider"""
    return (p[..., 2] < 1.08) & (p[..., 1] > np.where(np.abs(p[..., 0]) < .55, .42, .74))


def outer(T, solid, pane):
    """T: triangles (n, 3, 3), solid: parts that count, pane: glass. → those the driver can see through the windscreen, down to the shelf under it, and those that look into the open air ahead of it. What lies under the bonnet stays out."""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(n, axis=1); n /= np.maximum(l, 1e-12)[:, None]; P = np.einsum("sk,nkc->nsc", SPOTS, T); there = ahead(P); glass = tree(T[pane]); own = np.zeros(len(T), bool); own[[i for i in np.nonzero(solid & (P[:, 0, 1] > .25) & (P[:, 0, 2] > .60) & ((P[:, 0, 1] < .74) | (T[:, :, 2].max(1) > 1.06)))[0] if (glass.ray_cast(Vector(P[i, 0]), Vector((0, 0, 1)), .9)[3] or 0) > .03]] = True; out = np.zeros(len(T), bool); zone = solid & (l > 1e-12) & there.any(1) & ~own      # own: the dashboard of the model under its windscreen, ours stands in its place and shelf() closes the rest
    mid = P[:, 0]; pillar = ((mid[:, 2] > np.where(mid[:, 1] < .70, 1.02, 1.06)) | (T[:, :, 2].max(1) > 1.10)) & (np.abs(mid[:, 0]) > .48) & (np.abs(mid[:, 0]) < .70) & (mid[:, 1] < .85); foot = (np.abs(mid[:, 0]) > .615) & (np.abs(mid[:, 0]) < .76) & (mid[:, 1] < .80) & (mid[:, 2] > .87); side = np.abs(mid[:, 0]); foot |= (n[:, 0] * mid[:, 0] < 0) & (np.abs(n[:, 0]) > .70) & (side > .66) & (side < .80) & (mid[:, 1] > .4) & (mid[:, 1] < .95) & (mid[:, 2] > .87) & (mid[:, 2] < 1.2); own |= solid & (pillar | foot); zone &= ~own; every = tree(T)      # the cabin has pillars too; the foot of one, its seal and the corner of the door would hang in the air as torn black scraps
    for i in np.nonzero(zone & (T[:, :, 2].max(1) > .70))[0]: v = Vector(n[i]); out[i] = any(d.dot(v) > .02 and every.ray_cast(Vector(p) + v * 4e-4, d, 4)[0] is None for p in P[i, :4] for d in SKY)
    for eye in EYES:
        turned = solid & ~own & (((np.array(eye) - T[:, 0]) * n).sum(1) > 0); see = tree(T[turned])      # only faces turned to the eye are drawn, so only those can hide one
        for i in np.nonzero(solid & (l > 1e-12) & (P[:, :, 1].max(1) > .42) & turned & ~out & ~own)[0]:
            for p, near in zip(P[i], there[i]):
                d = Vector(p) - eye; far = d.length
                if not near:      # a high bonnet: whatever stands outside, behind the pane of the windscreen
                    if p[1] < .42: continue
                    h = glass.ray_cast(eye, d, far)
                    if h[0] is None or h[0].y < .15 or abs(h[1].y) < .3: continue
                if see.ray_cast(eye, d, far - .003)[0] is None: out[i] = True; break
    return out, own


def tree(S): return BVHTree.FromPolygons([tuple(p) for p in S.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(S))])


def shelf(body, dash):
    """The scuttle: a dark sheet from under the rear edge of the bonnet down behind the dashboard, for bodies that have nothing there. body, dash: triangles in car space → triangles, or None where the dashboard already meets the bonnet."""
    B, D, down = tree(body), tree(dash), Vector((0, 0, -1)); X = np.linspace(-.80, .80, 33); rows = []
    for x in X:
        y = 1.10; edge = None; miss = 0
        while y > .40 and miss < 3:      # back along the bonnet until it ends; a slot of the grille is no end
            h = B.ray_cast(Vector((x, y, 1.16)), down, .36)[0]
            if h is None: miss += 1
            else: edge = (y, h.z); miss = 0
            y -= .01
        top = [(y, h.z) for y in np.arange(.90, .10, -.01) for h in [D.ray_cast(Vector((x, y, 1.02)), down, .32)[0]] if h]; rows.append((edge, (top[0][0], min(z for _, z in top)) if top else None))
    good = [i for i, (e, t) in enumerate(rows) if e and t]
    if not good: return None
    keep = [i for i in range(len(X)) if abs(X[i]) < .71 or rows[i][0]]; X = X[keep]; rows = [rows[i] for i in keep]; good = [i for i, (e, t) in enumerate(rows) if e and t]
    rows = [rows[min(good, key=lambda j: abs(j - i))] for i in range(len(X))]; P = []; near = lambda i: rows[max(0, i - 4):i + 5]
    for i, x in enumerate(X):      # the lowest edge near by: the arm of a wiper lies higher than the bonnet
        y, z = np.median([e[0] for e, _ in near(i)]), min(e[1] for e, _ in near(i)); t = min(min(w[1] for _, w in near(i)), z); up = []
        for far in (.01, .10, .20, .30, .40, .50, .60):      # and on under the bonnet, close to its skin; the median leaves out the pivots of the wipers and scoops
            skin = lambda u: min([q.z for a in (-.05, 0, .05) for q in [B.ray_cast(Vector((u + a, y + far, 1.16)), down, .36)[0]] if q], default=None); h = skin(x); side = [q for a in (-.20, -.15, -.10, -.05, 0, .05, .10, .15, .20) for q in [skin(x + a)] if q]
            up.append((x, y + far, min(h, np.median(side)) - (.006 if far < .05 else .022) if h else (up[-1][2] if up else z - .022)))
        q = B.ray_cast(Vector((x, y + .60, 1.16)), down, .36)[0]; wall = (x, y + .601, max(up[-1][2], q.z - .002) if q else up[-1][2])      # its end turns up to the skin, so that nobody looks in between
        P.append([wall, *up[::-1], (x, y - .06, min(up[0][2], z) - .012), (x, y - .36, min(t, z - .09)), (x, min(.15, y - .45), t - .04)])      # a gentle slope, lit from above like the dashboard before it
    P = np.array(P); T = []
    for i in range(len(X) - 1):
        for j in range(P.shape[1] - 1): a, b, c, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]; T += [(a, d, c), (a, c, b)]
    top = []      # and a wall from the sheet up to the skin above its front edge: from the side one looks in there
    for i, x in enumerate(X):
        y = P[i, 7, 1] + .025; h = [q.z for u in (0, .012, -.012) for q in [B.ray_cast(Vector((float(x) + u, float(y), 1.16)), down, .36)[0]] if q]; low = min(P[i, 7, 2], P[i, 6, 2]); top.append((x, y, max(low, min(h) - .003)) if h else (x, y, low))
    for i in range(len(X) - 1):
        a, b = np.array(top[i]), np.array(top[i + 1])
        if max(a[2] - P[i, 7, 2], b[2] - P[i + 1, 7, 2]) > .002: c, d = np.array((b[0], b[1], P[i + 1, 7, 2] - .03)), np.array((a[0], a[1], P[i, 7, 2] - .03)); T += [(a, c, b), (a, d, c)]
    return np.array(T)


def tuck(S, body):
    """The ends of the scuttle stay under the wings. At the foot of the pillar the sheet falls away to the side, and a corner that came through stood there as a dark triangle. 28 mm down: the floor of a joint lies 11 mm deep, and the net of the scuttle is coarse."""
    B = tree(body); S = S.copy()
    for t in S:
        for p in t:
            if abs(p[0]) < .55: continue
            h = B.ray_cast(Vector((p[0], p[1], 1.6)), Vector((0, 0, -1)), 1.2)[0]
            if h: p[2] = min(p[2], h.z - .028)
            w = np.sign(p[0]); h = B.ray_cast(Vector((w * 1.3, p[1], p[2])), Vector((-w, 0, 0)), 1)[0]
            if h and abs(h.x) > .5: p[0] = w * min(abs(p[0]), abs(h.x) - .030)
    return S


def sill(G, body):
    """The rubber under the windscreen as the driver sees it: a dark strip hanging from the lower edge of the pane. It closes the corners, where bonnet and scuttle end in steps, with one clean line. Never so high that it takes the bonnet away. G: triangles of the glass, body: of the skin → triangles"""
    n = np.cross(G[:, 1] - G[:, 0], G[:, 2] - G[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; G = G[(G[:, :, 1].min(1) > .05) & (G[:, :, 1].max(1) < 1.25) & (np.abs(n[:, 0]) < .6) & (np.abs(n[:, 1]) > .3)]; X = np.linspace(-.74, .74, 75); line = []
    for x in X:
        a, b = G, G[:, (1, 2, 0)]; k = (a[..., 0] - x) * (b[..., 0] - x) < 0; a, b = a[k], b[k]
        if not len(a): line.append(None); continue
        q = a + (b - a) * ((x - a[:, 0]) / (b[:, 0] - a[:, 0]))[:, None]; line.append(q[q[:, 2].argmin()])
    ok = [i for i, q in enumerate(line) if q is not None and q[2] < min(p[2] for p in line if p is not None) + .035]      # past the rounded corner it runs on level to the pillar
    if len(ok) < 10: return np.zeros((0, 3, 3))
    for i in [*range(ok[0]), *range(ok[-1] + 1, len(X))]: e = line[ok[0] if i < ok[0] else ok[-1]]; line[i] = np.array((X[i], e[1] - .5 * abs(X[i] - e[0]), e[2]))
    q = np.array(line)[ok[0]:ok[-1] + 1]; A = np.stack([np.ones(len(q)), q[:, 0] ** 2, q[:, 0] ** 4], 1); line = [np.array((x, *(np.array((1, x * x, x ** 4)) @ k))) for k in [np.linalg.lstsq(A, q[:, 1:], rcond=None)[0]] for x in X]      # one even bow instead of the corners of the mesh
    c = body.reshape(-1, 3); c = c[(c[:, 1] > 1.0) & (c[:, 1] < 2.0) & (np.abs(c[:, 0]) < .5) & (c[:, 2] < 1.1)]; m = line[len(X) // 2]; up = .014
    for y, z in ((-.55, 1.22), (-.20, 1.17)):      # from the middle of the car and from the driver's seat .016 of the highest line of the bonnet beside its scoops stay in sight
        crest = min(np.percentile((q[:, 2] - z) / (q[:, 1] - y), 99.5) for k in range(5) for q in [c[np.abs(np.abs(c[:, 0]) - .05 - .1 * k) < .05]] if len(q) > 20); up = min(up, z + (crest - .016) * (m[1] - y) - m[2])
    print("rubber of the windscreen: %+.3f m from the edge of the pane" % up); sill.up = up; line = [q + [0, 0, up + max(0, .010 - up) * t * t * (3 - 2 * t)] for x, q in zip(X, line) for t in [np.clip((abs(x) - .22) / .42, 0, 1)]]; e = line[-1]; side = [[np.array((s * (e[0] + a), e[1] - b, e[2])) for a, b in ((.004, .08), (.006, .18), (0, .30))] for s in (-1, 1)]; line = [*side[0][::-1], *line, *side[1]]; T = []      # towards the pillars it climbs, over the end of the bonnet, and turns back along the doors
    for a, b in zip(line, line[1:]):
        c, d = b + [0, .02, -.14], a + [0, .02, -.14]; T += [(a, d, c), (a, c, b)]
    return np.array(T).reshape(-1, 3, 3)


def backs(T, wheels):
    """The wheel houses, slots of the nose: faces that turn only their back to somebody outside, and so are not drawn. T: with the wheels and panes → triangles that need a second side."""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); c = T.mean(1); P = np.einsum("sk,nkc->nsc", SPOTS, T); near = (c[:, 1] > 1.5) & (c[:, 2] < .8)
    for w in wheels: near |= np.hypot(c[:, 1] - w[1], c[:, 2] - w[2]) < .60
    every = tree(T); out = np.zeros(len(T), bool); eyes = [(r * np.cos(k * np.pi / 12), r * np.sin(k * np.pi / 12), h, 0) for h, r in ((.5, 6), (1.2, 6), (1.8, 5.7), (3.5, 5)) for k in range(24)] + [(0, .01, 7, 1), (0, 6, 1.4, 1), (0, -6, 1.4, 1), (-4, 4.5, 1.8, 1), (4, 4.5, 1.8, 1)]
    for *eye, whole in eyes:
        E = Vector(eye)
        for i in np.nonzero((near | bool(whole)) & ~out & (((np.array(eye) - c) * n).sum(1) < 0))[0]:
            for q in P[i, :1 if whole else 4]:
                d = Vector(q) - E; far = d.length
                if every.ray_cast(E, d, far - .004)[0] is None:
                    h = every.ray_cast(Vector(q) + d * (.003 / far), d, .20)
                    if h[0] is None or h[1].dot(d) > 0: out[i] = True; break      # a thin edge with its front right behind it is no hole
    return out


def turned(T):
    """The same from the seats: the under side of a rim of the bonnet or the scuttle, T without panes. Only where nothing else closes the view behind it."""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); P = np.einsum("sk,nkc->nsc", SPOTS, T); c = P[:, 0]; near = (P[:, :, 1].max(1) > .55) & (np.abs(c[:, 0]) < np.where(c[:, 1] < .80, .57, .80)) & (T[:, :, 2].min(1) < 1.05) & ~((np.abs(c[:, 0]) > .615) & (c[:, 2] > .87) & ((c[:, 1] < .80) | (c[:, 1] < .95) & (np.abs(n[:, 0]) > .35 * np.linalg.norm(n, axis=1)))); every = tree(T); out = np.zeros(len(T), bool)
    for eye in EYES:
        front = tree(T[((np.array(eye) - T[:, 0]) * n).sum(1) > 0])
        for i in np.nonzero(near & ~out & (((np.array(eye) - c) * n).sum(1) < 0))[0]:
            for q in P[i]:
                if q[2] > 1.05 or q[1] < .55: continue
                d = q - np.array(eye); far = np.linalg.norm(d)
                if every.ray_cast(eye, Vector(d), far - .003)[0] is None and front.ray_cast(eye, Vector(d), 3)[0] is None: out[i] = True; break
    return out


def wipers(T, solid):
    """The wipers of the model, parked on the windscreen: whole parts that lie close over the pane. From the seat they stay out, the cabin has one that moves. → triangles"""
    glass = tree(T[~solid]); c = T.mean(1); out = np.zeros(len(T), bool); z = np.nonzero(solid & (c[:, 1] > .25) & (c[:, 1] < 1.25) & (c[:, 2] > .80) & (c[:, 2] < 1.25) & (np.abs(c[:, 0]) < .85))[0]
    _, p = np.unique(np.round(T[z].reshape(-1, 3) / 2e-4).astype(int), axis=0, return_inverse=True); p = p.reshape(-1, 3); root = np.arange(p.max() + 1)
    while True:      # parts: points that share a triangle
        low = root[p].min(1); new = root.copy(); np.minimum.at(new, p.ravel(), np.repeat(low, 3)); new = new[new]
        if (new == root).all(): break
        root = new
    part = root[p[:, 0]]; toward = Vector((0, -.6, -.8))
    for q in np.unique(part):
        k = z[part == q]; P = T[k].reshape(-1, 3); size = np.ptp(P, axis=0)
        if size[0] > 1.2 or size[1] > .35: continue
        near = np.mean([glass.ray_cast(Vector(v), toward, .13)[0] is not None for v in c[k[:: max(1, len(k) // 40)]]]); out[k] = near > .6
    ids, at = np.unique(part, return_inverse=True); lone = np.array([(np.ptp(T[z[part == q]].reshape(-1, 3), axis=0) < (.7, .3, .3)).all() for q in ids])[at]      # never single triangles out of the skin of the bonnet
    for _ in range(4 if out.any() else 0):      # screws, clips and springs on them, step by step along the arm
        arms = tree(T[out])
        body = tree(T[solid & ~out]); small = lone & (np.ptp(T[z], axis=1).max(1) < .05) & (np.abs(c[z, 0]) < .62)
        for k in z[small & ~out[z]]:      # near an arm and in the air over the bonnet
            if arms.find_nearest(Vector(c[k]), .12)[0] is not None and np.linalg.norm(T[k, 0] - T[k, 1]) < .05:
                h = body.ray_cast(Vector(c[k]) - Vector((0, 0, .012)), Vector((0, 0, -1)), .3); out[k] = c[k][2] > .955 and h[0] is not None and (body.ray_cast(Vector(c[k]) + Vector((0, 0, .02)), Vector((0, 0, 1)), .2)[0] is None) and h[3] > .002
        for q in np.unique(part[out[z]]):
            k = z[part == q]; size = np.ptp(T[k].reshape(-1, 3), axis=0)
            if size[0] < .7 and size[1] < .3 and out[k].mean() > .15: out[k] = True
    return out


SCUTTLE = 200        # high byte of the number of a vertex: the sheet under the windscreen; car.wgsl gives it the neutral light of the cabin


def skin(folder):
    """→ picture of the baked skin beside a pack: light from 24 directions, and coat, roughness, metal; or None"""
    from PIL import Image
    f = lambda n: np.asarray(Image.open(os.path.join(folder, f"exterior_{n}.avif")).convert("RGB")); return (np.concatenate([f(f"prt{k}") for k in range(8)], 2), f("orm")) if os.path.exists(os.path.join(folder, "exterior_prt0.avif")) else None


def plastic(T, uv, picture):
    """One point of the roof: the scuttle is lit like it. Colour and roughness come from car.wgsl (SCUTTLE). uv: (n, 3, 2), picture: skin() → number of the triangle, its middle, and what it is like, or None"""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(n, axis=1); up = n[:, 2] / np.maximum(area, 1e-12); c = T.mean(1); q = uv.mean(1); at = lambda p, k: p[np.minimum((q[k, 1] * p.shape[0]).astype(int), p.shape[0] - 1), np.minimum((q[k, 0] * p.shape[1]).astype(int), p.shape[1] - 1)].astype(float)
    roof = np.nonzero((up > .95) & (c[:, 2] > 1.25) & (area > 1e-5))[0]
    if not len(roof): return None
    light = at(picture[0], roof); off = np.abs(light - np.median(light, 0)).mean(1); j = np.argmin(off); return roof[j], q[roof[j]], f"light {off[j]:.1f} from the middle of the roof, strength {(light[j] ** 2).sum() / 65025:.2f}, at {c[roof[j]].round(2).tolist()}"


DRAWN = ("golf", "kadett", "renault", "subaru", "mazda", "celica", "supra", "nissan", "sierra", "xr4x4")


def lip(T, own, front, rest, near, a, picture):
    """The rear edge of the bonnet of the drawn cars looks backwards and so carries the paint and the lettering of the tail. It takes the colour of the bonnet right before it. → number of faces"""
    ib = a["ib"]; at = np.concatenate([np.arange(d["first"], d["first"] + d["count"]) for d in near]).reshape(-1, 3); uv = a["vb"][ib[at]][:, :, 16:20].copy().view("<u2").reshape(-1, 3, 2); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(n, axis=1); n /= np.maximum(l, 1e-12)[:, None]; c = T.mean(1); skin = (own == front) | (own == rest); M = picture[1].shape[0]
    q = uv.mean(1) / 65535; coat = picture[1][np.minimum((q[:, 1] * M).astype(int), M - 1), np.minimum((q[:, 0] * M).astype(int), M - 1), 0]; paint = skin & (coat > 60)
    k = np.nonzero(paint & (n[:, 1] < -.30) & (n[:, 2] > -.6) & (c[:, 1] > .40) & (c[:, 1] < 1.25) & (c[:, 2] > .80) & (c[:, 2] < 1.06) & (np.abs(c[:, 0]) < .70))[0]; top = np.nonzero(paint & (n[:, 2] > .93) & (c[:, 1] > .50) & (c[:, 1] < 1.45) & (c[:, 2] > .78) & (l > 2e-5))[0]
    if not len(k) or not len(top): return 0
    d = np.abs(c[k][:, None, 0] - c[top][None, :, 0]) * 3 + np.where(c[top][None, :, 1] > c[k][:, None, 1] + .02, c[top][None, :, 1] - c[k][:, None, 1], 9); j = top[d.argmin(1)]; v = a["vb"][ib[at[k]]].reshape(-1, a["vb"].shape[1]).copy(); v[:, 16:20] = np.repeat(uv[j].mean(1).round().astype("<u2"), 3, 0).view(np.uint8).reshape(-1, 4)
    a["ib"] = ib.copy(); a["ib"][at[k].ravel()] = np.arange(len(v)) + len(a["vb"]); a["vb"] = np.concatenate([a["vb"], v]); return len(k)


def mark(meta, a, dash, picture=None):
    """Sorts the plain draws of the body anew and closes what is open. dash: triangles of the cabin this car uses. → (faces moved to the bonnet, faces of the scuttle, second sides in the wheel houses, faces of the wipers)"""
    nodes = {n["name"]: n for n in meta["nodes"]}; b = nodes["body"]; lo, size = np.array(b["lo"]), np.array(b["size"]); ib = a["ib"]; place = lambda n, i: a["vb"][i][:, :6].copy().view("<u2").reshape(-1, 3) / 65535 * np.array(n["size"]) + n["lo"]; pos = lambda n, d: place(n, ib[d["first"]:d["first"] + d["count"]]).reshape(-1, 3, 3)
    near = [d for d in b["draws"] if d["lod"] == 0]; T = [pos(b, d) for d in near]; own = np.repeat(np.arange(len(near)), [len(t) for t in T]); T = np.concatenate(T); solid = np.array([d["kind"] != "glass" for d in near])[own]
    plain = [k for k, d in enumerate(near) if d["kind"] == "opaque" and not d.get("light")]; front = next(k for k in plain if near[k]["hero"]); rest = next(k for k in plain if not near[k]["hero"]); A, B = near[front], near[rest]; assert A["first"] + A["count"] == B["first"], "the two draws have to lie side by side"
    wheels = [np.array(n["lo"]) + np.array(n["size"]) / 2 for k, n in nodes.items() if k.startswith("wheel_f") or k.startswith("wheel_r")]; tyres = [pos(n, d) for k, n in nodes.items() if k.startswith(("wheel_", "hub_", "flap_")) for d in n["draws"] if d["lod"] == 0 and d["kind"] == "opaque"]
    blades = wipers(T, solid); see, under = outer(T, solid & ~blades, ~solid); see &= ~blades; two = backs(np.concatenate([T, *tyres]), wheels)[:len(T)] & ((own == rest) | (own == front)) & ~blades; keep = solid & ~under & ~blades; sheet = shelf(T[keep], dash) if dash is not None else None; sheet = tuck(sheet, T[keep]) if sheet is not None else None; behind = np.zeros(len(T), bool); rise = None
    if sheet is not None:
        strip = sill(T[~solid], T[keep]); high = np.zeros((len(sheet) + len(strip), 3)); high[len(sheet)::2, 0] = 127; high[len(sheet) + 1::2, 0] = 127; high[len(sheet) + 1::2, 2] = 127; sheet = np.concatenate([sheet, strip])      # high: the upper edge of the rubber, car.wgsl reads the height on it from the tangent
        if len(strip):      # splinters of the wings and the drip rail on the driver's side of the rubber: over it they go, under it they turn as dark as the scuttle
            e = strip[::2, 0]; e = e[np.argsort(e[:, 0])]; c = T.mean(1); over = lambda q, k: np.interp(q[..., 0], e[:, 0], e[:, k]); rise = lambda q: 127 * np.clip(1 - (over(q, 2) - q[..., 2]) / .14, 0, .62); behind = keep & (np.abs(c[:, 0]) < .80) & np.where(np.abs(c[:, 0]) > .5, (T[:, :, 1] < over(T, 1) + .012).any(1) & (c[:, 1] < over(c, 1) + .06), (T[:, :, 1] < over(T, 1) + .012).all(1)) & (c[:, 1] > .30) & (c[:, 2] > .80) & (c[:, 2] < over(c, 2) + .09); drop = behind & (T[:, :, 1] < over(T, 1) + .012).all(1) & (c[:, 2] > over(c, 2) - .004) & (meta["car"] in DRAWN) & ((sill.up > .012) | (np.abs(c[:, 0]) > .72)); under |= drop; see &= ~drop; keep &= ~drop; behind &= ~drop & (c[:, 2] < over(c, 2) + .004) & ((own == front) | (see & (own == rest)))
    gone = []
    if sheet is not None and picture is not None:      # what is left of the car's own dashboard, hinges and drip rail lies on the scuttle as black scraps: faces close above it, back from the edge of the bonnet, that are not lacquered, become part of the scuttle
        open_ = tree(sheet); low = lambda q: (open_.ray_cast(Vector(q) + Vector((0, 0, .10)), Vector((0, 0, -1)), .18)[0]) is not None; at = np.concatenate([a["vb"][ib[d["first"]:d["first"] + d["count"]]][:, 16:20].copy().view("<u2").reshape(-1, 3, 2) for d in near]) / 65535; W = picture[1].shape[0]; bare = np.min([picture[1][np.minimum((q[:, 1] * W).astype(int), W - 1), np.minimum((q[:, 0] * W).astype(int), W - 1), 0] for q in ((at.mean(1), *(at.mean(1) * .3 + at[:, k] * .7 for k in range(3))) if meta["car"] not in DRAWN else (at.mean(1),))], 0) < 90
        k = np.nonzero(bare & ~blades & ~under & ((own == front) | (see & (own == rest))) & (T[:, :, 1].max(1) < .97) & (T[:, :, 2].min(1) > np.where(np.abs(T[:, :, 0]).min(1) > .60, .70, .80)))[0]; k = np.union1d(k, np.nonzero(behind)[0]); k = k[~(bare[k] & (np.abs(T[k][:, :, 0]).min(1) > .66) & (meta["car"] in DRAWN))]; out = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); span = np.linalg.norm(out, axis=1); out = (out[:, 0] * np.sign(T[:, :, 0].mean(1)) > .30 * span) & (out[:, 1] > -.5 * span); k = k[~(out[k] & (np.abs(T[k][:, :, 0]).max(1) > .62)) & (np.abs(T[k][:, :, 0]).max(1) < .84) & (T[k][:, :, 1].min(1) > .30)]      # never the outside of a door or a wing, nor the black walls of the joint of the door
        gone = [i for i in k if behind[i] or low(T[i].mean(0)) or all(low(q) for q in T[i]) or meta["car"] not in DRAWN and T[i][:, 2].max() < 1.02]; see[gone] = False; under[gone] = True; print("scraps on the scuttle:", len(gone))
    rims = T[keep] if sheet is None else np.concatenate([T[keep], sheet]); rims = rims[turned(rims)]
    # one dark point of the skin for everything new: under the roof of the front wheel house
    w = wheels[0]; c = T.mean(1); k = np.nonzero((own == rest) & (np.hypot(c[:, 1] - w[1], c[:, 2] - w[2]) < .45) & (c[:, 2] > w[2] + .25) & (np.abs(c[:, 0]) < .62) & (np.abs(c[:, 0]) > .45))[0]; start = np.cumsum([0] + [len(t) for t in [pos(b, d) for d in near]]); dark = a["vb"][ib[B["first"] + 3 * (k[0] - start[rest])]].copy() if len(k) else None

    grey = None; edge = lip(T, own, front, rest, near, a, picture) if meta["car"] in DRAWN and picture is not None else 0
    if edge: print("rear edge of the bonnet: %d faces in its own colour" % edge); ib = a["ib"]
    if picture is not None:
        idx = np.concatenate([ib[d["first"]:d["first"] + d["count"]] for d in near]).reshape(-1, 3); seen = np.nonzero(((own == front) | (own == rest)) & ~under)[0]; at = plastic(T[seen], (a["vb"][idx[seen]][:, :, 16:20].copy().view("<u2") / 65535).reshape(-1, 3, 2), picture)
        if at: grey = a["vb"][idx[seen[at[0]], 0]].copy(); grey[16:20] = pack.unorm(at[1], 16).view(np.uint8); grey[12:15] = np.array([127, 0, 0], np.int8).view(np.uint8); print("scuttle:", at[2])

    def new(S, dark=dark, one=None, mark=0, high=None):      # triangles → numbers of new points
        n = np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]); n = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None], 3, 0); n = n if one is None else np.repeat([one], len(n), 0); v = np.repeat(dark[None], len(S) * 3, 0); v[:, :6] = np.ascontiguousarray(pack.unorm((S.reshape(-1, 3) - lo) / size, 16)).view(np.uint8).reshape(-1, 6); v[:, 8:12] = np.ascontiguousarray(pack.snorm(pack.oct_encode(n), 16)).view(np.uint8).reshape(-1, 4); v[:, 7] = mark; v[:, 12:15] = np.stack([np.zeros(len(v)) if high is None else high.ravel(), np.zeros(len(v)), np.full(len(v), 127)], 1).astype(np.int8).view(np.uint8) if mark == SCUTTLE else v[:, 12:15]; at = len(a["vb"]); _, first, same = np.unique(v[:, :6], axis=0, return_index=True, return_inverse=True); a["vb"] = np.concatenate([a["vb"], v[first]]); return (at + same.reshape(-1)).astype(ib.dtype)
    none = np.zeros(0, ib.dtype); assert dark is not None, "no wheel house found"; plate = np.concatenate([new(sheet, dark if grey is None else grey, (0, -.15, .99), SCUTTLE, high) if sheet is not None else none, new(T[gone], dark if grey is None else grey, (0, -.15, .99), SCUTTLE, None if rise is None else rise(T[gone])) if len(gone) else none, new(rims[:, ::-1]) if len(rims) else none]); second = new(T[two][:, ::-1]) if two.any() else none
    f = ib[A["first"]:A["first"] + A["count"]].reshape(-1, 3); t = ib[B["first"]:B["first"] + B["count"]].reshape(-1, 3); fw, tw = blades[own == front], blades[own == rest]; out = under[own == front] & ~fw; m = see[own == rest]; end = B["first"] + B["count"]; more = len(plate) + len(second)
    parts = [ib[:A["first"]], f[~out & ~fw].ravel(), t[m].ravel(), plate, t[~m & ~tw].ravel(), f[out].ravel(), second, f[fw].ravel(), t[tw].ravel(), ib[end:]]; a["ib"] = np.concatenate(parts); size = [len(q) for q in parts]
    for d in nodes.get("popup", dict(draws=[]))["draws"]: d["hero"] = int(d["lod"] == 0)      # lamps on the nose show over the bonnet
    for n in meta["nodes"]:
        for d in n["draws"]:
            if d["first"] >= end: d["first"] += more
    A["count"] = sum(size[1:4]); B["first"] = A["first"] + A["count"]; B["count"] = sum(size[4:7]); wipe = sum(size[7:9])
    if wipe: b["draws"].insert(b["draws"].index(B) + 1, dict(B, name="wipers", first=B["first"] + B["count"], count=wipe))
    return int(m.sum()), len(plate) // 3, len(second) // 3, wipe // 3


def dashboard(assets, car):
    """The dashboard the game puts into this car, as insideOf() in src/render/car.ts."""
    f = os.path.join(assets, dict(delta="delta", hf4wd="delta", coupe="coupe", quattro="coupe").get(car, "field"), "cabin.raw.pack")
    if not os.path.exists(f): return None
    meta, a = pack.read_pack(f); T = [(a["vb"][a["ib"][d["first"]:d["first"] + d["count"]]][:, :6].copy().view("<u2").reshape(-1, 3) / 65535 * np.array(n["size"]) + n["lo"]).reshape(-1, 3, 3) for n in meta["nodes"] for d in n["draws"] if d["lod"] == 0 and d["kind"] != "glass"]; T = np.concatenate(T); return T[(T[:, :, 1].max(1) > .1) & (T[:, :, 2].max(1) < 1.02)]


if __name__ == "__main__":
    assets = sys.argv[1]      # folder with <inside>/cabin.raw.pack (pipeline/lib/unsqueeze.mjs makes them)
    for f in sys.argv[2:]:
        meta, a = pack.read_pack(f); n = mark(meta, a, dashboard(assets, meta["car"]), skin(os.path.dirname(f))); pack.write_pack(f, meta, a, dict(vb="vertex", ib="index")); print(f, "%d faces moved to the bonnet, %d of the scuttle, %d second sides in the wheel houses, %d of the wipers" % n)
