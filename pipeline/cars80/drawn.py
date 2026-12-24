"""Rivals of 1988 of which no free model exists, drawn on the skin of skin.py: outline from the side, from above and across in metres of the road car, then windows, joints and lamps cut out of the sheet."""
import math
import numpy as np, bpy, bmesh
import shape as S
import field as R
from skin import Skin, curve, rmax, rmin, step, put
from real import LIFT, HERE, Source
import os
PLATE = (.16, .575)  # middle of the plate on the doors, the same place as in paint.py field() and numbers(): a sheet that lies elsewhere cuts the plate in two


def body_field(d):
    """Distance field of a car. d: deck, width, sill, nose, tail, side = lines of the lower body; roof = line over the middle of the car from the foot of the screen to the end of the rear window; cab = half width over the height; see sierra()."""
    deck, width, sill, nose, tail, side, roof, cab, taper = (curve(d[k], d.get("soft", {}).get(k, s)) for k, s in (("deck", .05), ("width", .10), ("sill", .06), ("nose", .018), ("tail", .018), ("side", .03), ("roof", .035), ("cab", .04), ("taper", .12)))
    slope = lambda y: (roof(y + .004) - roof(y - .004)) / .008; h = d["wheelbase"] / 2; r_sh = curve(d.get("shoulder", [(-3, .05), (3, .05)]), .1); r_f, r_t = d.get("corner", (.07, .06)); bf, br, pw = d.get("bow", (.20, .13, 2.8)); crown = d.get("crown", .030)
    def f(x, y, z):
        x = np.abs(x); u = x / .80; w = width(y) - side(z)
        for k, wy in ((0, h), (1, -h)):                                                                    # wings swell over the wheels
            q = d["flare"][k]; e = np.hypot((y - wy) / q.get("long", 1.0), np.maximum(z - .30, 0)) - d["arch"]; w = w + q["out"] * (1 - step(q["lip"], q["reach"], e)) * (1 - step(q["top"] - .09, q["top"], z))
        a = x - w; b = z - deck(y) + crown * u ** 2 * step(.62, .95, y) + crown * .6 * u ** 2 * step(-1.7, -2.0, y)
        for z0, z1, out in d.get("bands", ()): z1 = np.where(y > 0, d.get("seam", z1), z1); m = out * step(z0 - .006, z0 + .006, z) * (1 - step(z1 - .006, z1 + .006, z)); a = a - m * step(h + .46, h + .56, np.abs(y))
        c = y - nose(z) + bf * u ** pw; t = tail(z) + br * u ** pw - y; low = rmax(rmax(a, b, r_sh(y)), sill(y) - z, .03); low = rmax(rmax(low, c, r_f), t, r_t)
        yy = y + np.where(y > -.3, d.get("screen", .20), -d.get("rear", .16)) * x ** 2 * (step(-.1, .3, y) + step(-.9, -1.3, y)); s = slope(yy); top = (z - roof(yy) + d.get("dome", .10) * x ** 2 * step(.86, 1.25, z)) / np.sqrt(1 + s * s)
        up = rmax(x - cab(z) + taper(y), top, d.get("cant", .065)); up = np.maximum(up, np.maximum(.72 - z, np.maximum(np.maximum(y - 1.10, -2.12 - y), t + .012))); return rmin(low, up, d.get("waist", .012))
    return f


def ring(poly, r, n=5): return S.rounded(poly, r, n)
def grow(poly, k):
    """Closed line moved outwards by k."""
    p = np.array(poly, float); a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); t = np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); return p + np.c_[t[:, 1], -t[:, 0]] * k * np.sign(a)


# what lies round a pane, from the glass to the sheet: (out from the edge of the pane, height over the skin) in metres. The glass lies GLASS_IN under the skin.
GLASS_IN = .009
SEAL_SIDE, FRAME_SIDE = ((-.005, -.012), (-.004, -.0055), (-.001, -.0030), (.004, -.0030), (.007, -.0060)), ((.006, -.0060), (.0072, .0016), (.0165, .0018), (.0185, .0002), (.0185, -.0060))
SEAL_SCREEN = ((-.005, -.011), (-.004, -.0010), (-.001, .0020), (.004, .0036), (.009, .0036), (.0125, .0022), (.0140, 0), (.0140, -.0060))          # proud of the glass: seen flat, a lower one let flecks of the pane show past the far edge
HOLE = dict(x=.0165, z=.0115)          # the frame and the seal lie over the edge of the sheet: a gap beside them showed every small bend of that edge


def window(s, name, axis, poly, frame=None, look=.2, where=None):
    """Pane: the hole in the sheet, 2 mm narrower than the frame, and the line of the pane, along which assemble() draws the seal and the frame (surround())."""
    s.region(name, axis, poly, look, where); s.region("SEAL", axis, grow(poly, HOLE[axis]), look, where); s.__dict__.setdefault("panes", []).append((name, axis, poly))


def surround(s, axis, poly, profile, smooth):
    """A strip of the same section all round a pane, on both sides of the car. Drawn, not cut out of the skin: what is cut out gets a wavy edge when its triangles are thinned out."""
    p = dense(poly, .035); full = axis == "x"
    if not full: k = np.flatnonzero(p[:, 0] > .004); a, b = k[0], k[-1]; p = np.concatenate([[(0, p[a, 1])], p[a:b + 1], [(0, p[b, 1])]])          # half a screen, from the middle to the middle
    P = reach(s, np.c_[np.zeros(len(p)), p], 0, .2, .95) if full else reach(s, np.c_[p, np.zeros(len(p))], 2, .85, 1.5); t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not full: t[0], t[-1] = P[1] - P[0], P[-1] - P[-2]; t[[0, -1], 1:] = 0
    N = s.normal(P); o = np.cross(t, N); o /= np.linalg.norm(o, axis=1, keepdims=True); o *= np.sign((o * (P - (P.min(0) + P.max(0)) / 2 * ([1, 1, 1] if full else [0, 1, 1]))).sum()); rows, up = [], []
    low = 1 - .7 * np.clip((o[:, 1] - .2) / .5, 0, 1) * (not full and P[:, 1].mean() > 0)          # at the foot of the windscreen the seal stays flat, from the seat it would stand out over the bonnet
    for u, h in profile:
        q = s.on(P + o * u); n = s.normal(q); h = np.where(h > 0, h * low, h)[:, None]
        if not full: q[[0, -1], 0] = 0
        rows.append(q + n * h); up.append(n)
    d = np.diff(np.array(profile), axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); seg = [up[k] * d[k, 0] - o * d[k, 1] for k in range(len(d))]; m = len(p); Q, M = [], []
    at = lambda k, r: seg[k] if not smooth else sum(seg[j] for j in (r - 1, r) if 0 <= j < len(seg))
    for k in range(len(seg)):
        a, b, na, nb = rows[k], rows[k + 1], at(k, k), at(k, k + 1)
        for i in range(m if full else m - 1):
            j = (i + 1) % m
            for f, n in (((a[i], b[i], b[j]), (na[i], nb[i], nb[j])), ((a[i], b[j], a[j]), (na[i], nb[j], na[j]))):
                turn = np.cross(f[1] - f[0], f[2] - f[0]) @ seg[k][i] < 0; Q += f[::-1] if turn else f; M += n[::-1] if turn else n
    Q, M = np.array(Q), np.array(M); M /= np.linalg.norm(M, axis=1, keepdims=True); f = lambda v: v.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3) * [-1, 1, 1]; return np.concatenate([Q, f(Q)]), np.concatenate([M, f(M)])


def dense(p, n=.03, closed=True):
    """The same closed line with a point at least every n metres."""
    p = np.array(p, float); out = []
    for a, b in zip(p, np.roll(p, -1, 0)): k = max(1, int(np.hypot(*(b - a)) / n)); out += [a + (b - a) * i / k for i in range(k)]
    return np.array(out if closed else out[:len(out) - k + 1])


def reach(s, p, axis, a, b):
    """Outermost place of the skin along an axis between a and b."""
    q = np.linspace(a, b, 60); D = []
    for v in q: r = p.copy(); r[:, axis] = v; D.append(s.f(*r.T))
    k = np.stack(D) < 0; last = len(q) - 1 - np.argmax(k[::-1], 0); r = p.copy(); r[:, axis] = np.where(k.any(0), q[last], a); return s.on(r, axis)


PILLAR = .080          # from the glass of the windscreen to the glass of the door over the skin, as measured on photos of the real cars (80 to 90 mm)


class Glass:
    """Where the panes may lie: the sides, the screen and the rear window end where the sheet begins to bend into the pillars and the roof."""
    def __init__(self, s, d):
        self.s = s; z = np.linspace(.98, 1.50, 105); y = np.linspace(-2.2, 1.0, 129); Y, Z = np.meshgrid(y, z, indexing="ij"); P = reach(s, np.c_[np.zeros(Y.size), Y.ravel(), Z.ravel()], 0, .2, .95); n = s.normal(P)[:, 0].reshape(Y.shape); ok = (np.abs(s.f(*P.T)).reshape(Y.shape) < .002) & (n > .72)
        top = np.array([z[np.flatnonzero(~r)[0] - 1] if (~r).any() and r[0] else (z[-1] if r[0] else 0) for r in ok]); k = np.flatnonzero(top > .985); hull = []
        for i in k:      # the limit has a dent where the roof becomes the pillar of the screen; a window has none, its upper edge is one bow
            while len(hull) > 1 and (top[hull[-1]] - top[hull[-2]]) * (y[i] - y[hull[-1]]) <= (top[i] - top[hull[-1]]) * (y[hull[-1]] - y[hull[-2]]): hull.pop()
            hull.append(i)
        t = np.interp(y[k], y[hull], top[hull]); w = np.exp(-.5 * (np.arange(-6, 7) / 2.2) ** 2); w /= w.sum(); e = np.concatenate([t[0] + (t[1] - t[0]) * np.arange(-6, 0), t, t[-1] + (t[-1] - t[-2]) * np.arange(1, 7)]); top[k] = np.convolve(e, w, "valid"); self.y, self.t = y, top
    def top(self, y): return np.interp(y, self.y, self.t)
    def front(self, z): k = self.y > -.2; q = self.y[k & (self.t >= z)]; return q.max() if len(q) else 0
    def bar(self, wide=PILLAR):
        """Front edge of the door window as a curve y(z): everywhere the same way over the skin from the edge of the windscreen, so that the pillar between them is a bar. Before, it followed the bend of the sheet and the pillar had a waist."""
        q = self.screen; q = q[q[:, 0] > .3]; q = dense(q, .01, False); d = np.gradient(q, axis=0); q = q[np.abs(d[:, 1]) > .9 * np.abs(d[:, 1] / np.hypot(*d.T)).max() * np.hypot(*d.T)]; q = q[np.argsort(q[:, 1])][4:-4]          # the straight part between the round corners
        P = reach(self.s, np.c_[q, np.zeros(len(q))], 2, .85, 1.5); u = np.linspace(-1, 1, len(P)); C = np.polyfit(u, P, 2); t = np.array([np.polyval(np.polyder(C[:, i]), u) for i in range(3)]).T
        for _ in range(8): o = np.cross(t, self.s.normal(P)); o /= np.linalg.norm(o, axis=1, keepdims=True); o *= np.sign(o[:, :1]); P = self.s.on(P + o * wide / 8)
        return np.polyfit(P[:, 2], P[:, 1], 2)

    def side(self, belt, yf, yr, lean=0.0, m=.030, r=(.02, .02, .03, .03)):
        """Pane of the side: belt = line of its foot, yf = front edge at the foot (None = along the screen), yr = rear edge at the foot, lean = how much further forward that edge is at the top."""
        t = lambda y: self.top(y) - m; ya = yr + lean; pts = [(yr, belt(yr))]
        if yf is None:
            # the pillar of the screen is a bar and the edge of the roof nearly a straight line: they meet in a corner, not in a bow
            yy = np.linspace(-.4, 1, 281); h = self.t.max(); C = self.bar(); Y = lambda z: np.polyval(C, z); lean = lambda z: abs(np.polyval(np.polyder(C), z))          # lean: metres back for each metre up
            b = max(y for y in yy if self.top(y) > h - .022); v = (self.top(b) - self.top(b - .07)) / .07; T = (v, t(b) - v * b); up, low = h, belt(.4)
            for _ in range(30): up = T[0] * Y(up) + T[1]; low = belt(Y(low))
            a = Y(low) - .010 * lean(low); self.sail = a - .085 * lean(low); q = [(a, belt(a)), *((Y(z), z) for z in np.linspace(low + .010, up, 9))]; b = min(b, Y(up) - .05); q += [(b, t(b))]; r = (.004, .006, .035, *r[1:])
        else: b = yf; q = [(yf, belt(yf)), (yf, t(yf))]
        q += [(y, t(y)) for y in np.linspace(b, ya, 24)[1:]] + pts; return corners(q, r)
    def top_edge(self, y, m=.03):
        """Half width of the screen or the rear window in that place."""
        x = np.linspace(.2, .8, 121); P = reach(self.s, np.c_[x, np.full(121, y), np.zeros(121)], 2, .85, 1.5); n = self.s.normal(P)[:, 2]; k = np.flatnonzero((n < .55 * n[0] + .1) | (np.abs(self.s.f(*P.T)) > .002)); return x[k[0]] - m if len(k) else .7
    def pane(self, y0, y1, bow, m=.03, r=.05, head=None):
        """Screen or rear window from y0 (foot) to y1 (head); its ends bend back by bow * x squared."""
        yy = np.linspace(y0, y1, 9); x = [self.top_edge(y - bow * .3, m) for y in yy]; k = np.polyfit(yy[3:8], x[3:8], 1); q = [(float(np.polyval(k, y)), y) for y in (y0, y1)]; q = corners([(-.3, y0), *q, (-.3, y1)], (0, r, head or r, 0)); q = dense(q, .06); q[:, 1] -= bow * np.maximum(q[:, 0], 0) ** 2; return q


def corners(q, r):
    """Closed line of many points; only its real corners are rounded."""
    p = np.array(q, float); keep = [0]
    for i in range(1, len(p)):
        if np.hypot(*(p[i] - p[keep[-1]])) > .004: keep.append(i)
    p = p[keep]; bend = lambda p: np.abs(np.degrees(np.arctan2((a := p - np.roll(p, 1, 0))[:, 0] * (b := np.roll(p, -1, 0) - p)[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))); c = np.flatnonzero(bend(p) > 14); near = np.zeros(len(p), bool)
    for i, k in zip(c, list(r) + [r[-1]] * 9): near |= np.hypot(*(p - p[i]).T) < k * 1.2          # the points of a curve that lie within the round of a corner would keep it small
    near[c] = False; p = p[~near]; a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; turn = np.abs(np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))); out = []; big = np.flatnonzero(turn > 14); rr = dict(zip(big, list(r) + [r[-1]] * 9)); L = np.hypot(*a.T)
    for i, c in enumerate(p):
        if i not in rr or not rr[i]: out.append(c); continue
        k = min(rr[i], L[i] * .8, np.hypot(*b[i]) * .8); u, v = c - a[i] / np.hypot(*a[i]) * k, c + b[i] / np.hypot(*b[i]) * k; out += [u * (1 - t) ** 2 + 2 * t * (1 - t) * (c * .8 + (u + v) * .1) + v * t * t for t in np.linspace(0, 1, 9)]
    return np.array(out)


def sail(s, g, door): s.region("SAIL", "x", clip(door, g.sail), .25)


def mirrors(c, s, g, belt, mv, mat):
    """The mirrors stand on the black corners of the door windows."""
    y = g.sail + .055; z = belt(y) + .078; x = reach(s, np.array([[0, y, belt(y) + .03]]), 0, .2, .95)[0, 0]; a = mv(np.array([[x + .035, y, z]]))[0]
    for sd in (-1, 1): S.mirror(c, sd, a[1], a[2], a[0], mat)


def tail_at(s, z):
    """Where the number plate stands: on the floor of its recess, 8 mm under the skin of the tail."""
    y = np.linspace(-2.6, -1.4, 1201); return float(y[np.flatnonzero(s.f(np.zeros(1201), y, np.full(1201, z)) < 0)[0]]) + .003


def tow(s, mv, eyes, z0):
    """The towing eyes: rings that come out of the bumper, wherever its skin is at that height, beside its slots and lamps."""
    out = []; T = s.V[s.F]; full = np.isin(s.tag, [i for i, n in enumerate(s.names) if n is None or n.startswith(("BUMP", "STRIP", "LIP"))])
    for x, y, e, *o in eyes:
        def skin(x, z): q = np.linspace(y + e * .25, y - e * .35, 1201); k = np.flatnonzero(s.f(np.full(1201, abs(x)), q, np.full(1201, z - LIFT)) < 0); return float(q[k[0]]) if len(k) else y - e * .35
        def free(x, z):          # whole sheet under the ring and round it
            at = skin(x, z); k = np.abs(T[:, :, 1].mean(1) - at) < .12; A, B, C = (T[k][:, i][:, [0, 2]] for i in range(3)); ok = full[k]
            for a in (-.03, 0, .03):
                for b in (-.036, 0, .036):
                    p = np.array([abs(x) + a, z - LIFT + b]); u, v, w = ((Q[:, 0] - P[:, 0]) * (p[1] - P[:, 1]) - (Q[:, 1] - P[:, 1]) * (p[0] - P[:, 0]) for P, Q in ((A, B), (B, C), (C, A))); h = ((u >= 0) & (v >= 0) & (w >= 0)) | ((u <= 0) & (v <= 0) & (w <= 0))
                    if not h.any() or not ok[h].all(): return False
            return True
        z = o[0] if o else z0; found = [(x + a, z + b) for b in (0, -.03, -.06, -.09, -.12, -.14, -.16, .03, .06, .09) for a in sorted(np.arange(-.20, .21, .01), key=abs) if free(x + a, z + b)]
        if not found: print("no free place for the towing eye", x, y)
        x, z = found[0] if found else (x, z); out.append((x, mv(np.array([[x, skin(x, z), 0]]))[0, 1] - e * .014, e, z))
    return tuple(out)


def clip(p, y0):
    """The part of a closed line in front of y0."""
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        if a[0] >= y0: out.append(a)
        if (a[0] - y0) * (b[0] - y0) < 0: out.append(a + (b - a) * (y0 - a[0]) / (b[0] - a[0]))
    return np.array(out)


def post(s, g, belt, a, b, m):
    """Black sheet of the middle pillar, from one pane to the next: it ends with the frames beside it, above and below, and fills the corners under their rounds."""
    y = np.linspace(a + .045, b - .045, 9); s.region("BLACK", "x", [*((v, belt(v) - .0175) for v in y), *((v, g.top(v) - m + .0175) for v in y[::-1])], .25)


def door_joint(s, g, front, rear, belt, door):
    """Gap of the door below the window: from the tip of the window down the front edge, along the sill and up again. Round the window the gap beside the frame is the joint. front, rear = points from the sill to the belt and back; door = line of the pane."""
    a = max(p[0] for p in door); tip = (a + .012, belt(a) - .004); y, top = front[-1]
    # the front corner goes down until the whole way there lies on the side of the car: on the crest of the wing the sheet looks up, the cut from the side misses it and leaves splinters in a torn gap
    for z in np.arange(top, top - .12, -.005):
        w = np.linspace(0, 1, 25)[:, None]; w = np.array([tip]) * (1 - w) + np.array([(y, z)]) * w
        if s.normal(reach(s, np.c_[np.zeros(25), w], 0, .2, .95))[:, 0].min() > .64: break
    front = [*front[:-1], (y, z)]; way = [np.array(p, float) for p in [tip, *front[::-1], *rear[::-1]]]; out = [way[0]]
    for p, c, n in zip(way, way[1:], way[2:]): u, v = p - c, n - c; k = min(.035, np.hypot(*u) * .45, np.hypot(*v) * .45); u, v = c + u / np.hypot(*u) * k, c + v / np.hypot(*v) * k; out += [u * (1 - w) ** 2 + 2 * w * (1 - w) * c + v * w * w for w in np.linspace(0, 1, 6)]
    s.joint("x", dense([*out, way[-1]], .10, False), look=.25)


def arches(d):
    out = []
    for wy in (d["wheelbase"] / 2, -d["wheelbase"] / 2): out.append([(wy + d["arch"] * math.cos(a), .30 + d["arch"] * math.sin(a)) for a in np.linspace(0, math.pi, 41)] + [(wy - d["arch"], -.1), (wy + d["arch"], -.1)])
    return out


def assemble(d, s, mats, lamps):
    """Parts of the game's car out of the cut skin. mats: name → (material, how deep it lies); lamps: name → (material, light, depth of the bowl)."""
    c = S.Car(); mv = R.moved(d["wheelbase"] / 2 - 1.23); half = d["wheelbase"] / 2
    put(c, "BODY", s.part(s.take(None), wall=.014, keep=.62), "paint", mv)
    for n in sorted({q for q in s.names if q}):
        F = s.take(n)
        if not len(F) or n == "ARCH": continue
        if n.startswith("PANE"): put_pane(c, n[5:], s, F, mv)
        elif n in lamps: lens(c, n, s, F, mv, *lamps[n])
        elif n == "SEAL": put(c, "RUBBER", s.part(F, sink=.012), "rubber", mv)          # floor under seal and frame
        elif n == "SAIL": put(c, "SAIL", s.part(F, sink=.004, wall=.010), "trim", mv)          # black corner of the door window that carries the mirror
        elif n == "GAP": put(c, "JOINT", s.part(F, sink=.011, wall=-1e-6, but=s.take(None)), "black", mv)
        elif n in mats: m, k = mats[n]; put(c, n, s.part(F, sink=k, wall=-d.get("walls", .0135) if k > .02 else 0), m, mv)          # a deep opening has walls up to the edge of the sheet, which is 14 mm thick
    for n, axis, poly in s.panes:
        put(c, "RUBBER", surround(s, axis, poly, SEAL_SIDE if axis == "x" else SEAL_SCREEN, True), "rubber", mv)
        if axis == "x": put(c, "FRAME", surround(s, axis, poly, FRAME_SIDE, False), "trim", mv)
    # lining of the cabin: the inside of doors, pillars and roof
    F = s.F[np.isin(s.tag, [i for i, q in enumerate(s.names) if q is None or q in ("SEAL", "GAP", "BLACK")])]; m = s.V[F].mean(1); lo, hi = d["cabin"]; k = (m[:, 1] > lo) & (m[:, 1] < hi) & (m[:, 2] > .42); q = s.part(F[k], sink=.022, flip=True); thinner(put(c, "INSIDE", q, "black", mv), .22)
    # a black kernel in the nose and in the tail: slots of the grille and joints lead into an empty shell, and the grass behind the car showed in them
    m, flat = s.V[s.F].mean(1), s.normal(s.V[s.F].mean(1))[:, 2] > .8; e = half + d["arch"] + .03; deep = lambda N: np.interp(N[:, 2], (.5, .9), (.115, .030))[:, None]
    for n, k in (("KERNEL_F", (m[:, 1] > e) | flat & (m[:, 1] > .98) & (np.abs(m[:, 0]) < .74) & (m[:, 2] > .6)), ("KERNEL_R", (m[:, 1] < -e) & (m[:, 2] < .88) | flat & (m[:, 1] < -1.5) & (m[:, 2] < 1.0))): thinner(put(c, n, s.part(s.F[k & ~np.isin(s.tag, [i for i, q in enumerate(s.names) if q and q.startswith(("PANE", "SEAL"))])], sink=deep), "black", mv), .10)          # never under a pane, there it would be seen
    for sd in (-1, 1):
        for wy in (half, -half):
            r = d["arch"]; foot = lambda y: next((z for z in np.arange(.16, .27, .01) if reach(s, np.array([[0, y, z]]), 0, .60, .95)[0, 0] > .72), .27); f0, f1 = foot(wy + r), foot(wy - r); p = [(wy + r, f0), (wy + r, .28)] + [(wy + r * math.cos(a), .30 + r * math.sin(a)) for a in np.linspace(0, math.pi, 31)] + [(wy - r, .28), (wy - r, f1)]; q = np.array(p); lip = reach(s, np.c_[np.zeros(len(q)), q], 0, .60, .95)[:, 0]; lip = np.minimum(lip, d["arch_x"] + .06) - d.get("lip", .010); bm = bmesh.new(); A, B, C = [[bm.verts.new(tuple(mv(np.array([[sd * x, a, b]]))[0])) for (a, b), x in zip(p, w)] for w in (lip * 0 + .50, lip - .05, lip)]
            for a, b in ((A, B), (B, C)):
                for i in range(len(p) - 1): f = (a[i], a[i + 1], b[i + 1], b[i]); bm.faces.new(f[::-1] if sd > 0 else f)
            c.add("WELL", bm, "under"); w = S.prism(p, 0, sd * .49, sd * .50); [setattr(v, "co", tuple(mv(np.array([v.co]))[0])) for v in w.verts]; c.add("WELLSIDE", w, "under")
    return c, mv


def thinner(ob, k):
    """What is only seen through the panes needs few triangles."""
    m = ob.modifiers.new("d", "DECIMATE"); m.ratio = k; S.apply(ob); ob["exact"] = 0; return ob


def round_corner(s, name, view, a, b, z0, z1, y, where, only=None):
    """Lamp that goes round the corner of the car: seen from the front or back between a and b, then on along the side as far as y."""
    e = 3 if view == "y" else -3; far = (lambda m: (m[:, 1] - y) * np.sign(e) > -.0002) if b is None else None
    if b is None: s.split(view, (a, z0), (a, z1), .1, where); s.region(name, "x", [(y, z0), (e, z0), (e, z1), (y, z1)], .25, where, mark=lambda m: far(m) & (m[:, 0] > a - .0002), only=only)
    s.region(name, view, [(a, z0), (b or 1, z0), (b or 1, z1), (a, z1)], .05, where, mark=far, only=only)


def put_pane(c, n, s, F, mv):
    """Pane: mirrored sides get names of their own, the game knows the panes by them."""
    if n in ("FRONT", "REAR"):          # an even net of its own: the triangles of the skin drew a ragged edge against the sky where the glass is seen flat
        p = dense(next(q for m, _, q in s.panes if m == "PANE_" + n), .008); e = p[:, 0].max() - 5e-4; X = np.concatenate([np.linspace(0, e - .06, 17)[:-1], e - .06 + .06 * np.sin(np.linspace(0, math.pi / 2, 9))]); G = []
        for x in X: w = [u[1] + (v[1] - u[1]) * (x + 1e-6 - u[0]) / (v[0] - u[0]) for u, v in zip(p, np.roll(p, -1, 0)) if (u[0] - x - 1e-6) * (v[0] - x - 1e-6) < 0]; G.append(np.c_[np.full(19, x), np.linspace(min(w), max(w), 19), np.zeros(19)])
        P = reach(s, np.concatenate(G), 2, .85, 1.5); N = s.normal(P); P = P - N * GLASS_IN; i = np.arange(len(P)).reshape(len(X), 19); a, b, d, e = i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]; T = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, e], -1).reshape(-1, 3)]); Q, M = P[T].reshape(-1, 3), N[T].reshape(-1, 3); f = lambda v: v.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3) * [-1, 1, 1]
        put(c, "GLASS_" + n, (np.concatenate([Q, f(Q)]), np.concatenate([M, f(M)])), "glass", mv, kind="glass"); return
    Q, M = s.part(F, sink=GLASS_IN, mirror=False); put(c, f"GLASS_{n}_R", (Q, M), "glass", mv, kind="glass"); f = lambda a: a.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3) * [-1, 1, 1]; put(c, f"GLASS_{n}_L", (f(Q), f(M)), "glass", mv, kind="glass")


def lens(c, n, s, F, mv, mat, light, deep=.0, bulbs=(), sink=.0015):
    """Lamp: the lens is a piece of the skin; a head lamp has a clear pane and behind it a bowl that follows the same outline."""
    if not deep: put(c, n, s.part(F, sink=.0015), mat, mv, kind="lamp" if light else "opaque", light=light); return
    put(c, "GLASS_HEAD", s.part(F, sink=sink), "lamp_glass", mv, kind="glass"); i, G = np.unique(F, return_inverse=True); G = G.reshape(-1, 3); V = s.V[i] - [0, sink - .0015, 0]; m = (V.min(0) + V.max(0)) / 2; e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]).tolist(); q = {tuple(a) for a in e}; e = [a for a in q if (a[1], a[0]) not in q]; nx = {a: b for a, b in e}; way = [e[0][0]]
    while nx.get(way[-1], way[0]) != way[0] and len(way) < 9999: way.append(nx[way[-1]])
    p = V[way]; front = p[:, 1]; rings = []
    for k, t in ((1, .003), (.985, .012), (.93, .45), (.78, .8), (.45, 1)):
        r = m + (p - m) * [k, 0, k]; r[:, 1] = front + (front.min() - front) * min(t, .9) - deep * t if t < .8 else front.min() - deep * t; rings.append(r)
    for sd in (1, -1):
        bm = S.loft([[tuple(a) for a in mv(r * [sd, 1, 1])] for r in rings], caps=False); bm.verts.ensure_lookup_table(); bm.faces.new(bm.verts[-len(way):]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if sum(f.normal.y * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        c.add("HEAD", bm, "reflector", kind="lamp", light=light, smoothing=50)
        for x, z in bulbs: a = mv(np.array([[sd * (m[0] + x), front.min() - deep * .82, m[2] + z]]))[0]; c.add("BULB", S.loft([[(a[0] + r * math.cos(t), a[1] + y, a[2] + r * math.sin(t)) for t in np.linspace(0, math.tau, 14, endpoint=False)] for y, r in ((0, .013), (.026, .013), (.032, .007))]), "bulb", kind="lamp", light=light)


def lattice(c):
    """Cast lattice rims, from the M3 of Martin Trafas (CC BY 4.0), as the same kind stood on the Sierra."""
    src = Source(os.path.join(HERE, "models", "m3.npz")); return [p for p in src.pieces("RIM") if p[2][1] > 0 and len(p[1]) > 1000]


def cabin(c, mv, roof, belt, dash=.945, **k):
    c.add("INSIDE", S.loft([[(x, y, z) for x, z in ((-.70, .88), (-.70, .37), (.70, .37), (.70, .88), (.69, .88), (.69, .38), (-.69, .38), (-.69, .88))] for y in (-1.25, .80)]), "under"); c.add("INSIDE", S.box((-.64, -1.24, .38), (.64, -1.22, .92)), "black")
    R.dashboard(c, .62, .44 - max(0, .74 - k.get("foot", .70) - .04), .76 - max(0, .74 - k.get("foot", .70) - .04), dash); R.cage(c, roof, belt, **k)


def shelf(c, s, mv, foot):
    """Black sheet behind the seats and from there to the foot of the rear window (y): without it one looks past the bulkhead into the empty tail and out of it, and the stays of the cage end in the air."""
    wide = lambda y, z: reach(s, np.array([[0, y, z]]), 0, .20, .95)[0, 0] - .026; end = reach(s, np.array([[0, foot, 0]]), 2, .85, 1.5)[0, 2] - .045; rows = []
    for y, z in [(-1.215, z) for z in (.40, .60, .80)] + [(y, .905 + (end - .905) * (y + 1.215) / (foot + 1.215)) for y in np.linspace(-1.215, foot, 9)]: w = wide(y, z); rows.append([(w * t, y, z) for t in np.linspace(1, -1, 13)])
    P = np.array(rows); G = mv(P.reshape(-1, 3)).reshape(P.shape); Q, M = Loft.grid(G[:, :, :], False); put(c, "INSIDE", (Q, M), "black", lambda p: p)


def sierra_lines():
    return dict(lip=.003, wheelbase=2.608, cant=.045, arch=.352, arch_x=.835, cabin=(-1.95, .86),
        deck=[(-2.4, .945), (-1.95, .955), (-1.2, .945), (0, .925), (.80, .905), (1.2, .868), (1.6, .806), (1.9, .738), (2.06, .678), (2.3, .58)], width=[(-2.4, .775), (-1.9, .812), (-1.3, .828), (0, .838), (1.0, .834), (1.5, .822), (1.9, .800), (2.2, .775)], sill=[(-2.4, .36), (-1.75, .23), (-1.2, .185), (1.4, .185), (1.75, .19), (2.2, .20)],
        nose=[(.15, 2.06), (.24, 2.105), (.40, 2.125), (.535, 2.125), (.565, 2.090), (.62, 2.078), (.70, 2.050), (.80, 2.0), (1.0, 1.9)], tail=[(.2, -2.20), (.34, -2.29), (.42, -2.325), (.575, -2.325), (.60, -2.285), (.80, -2.262), (.93, -2.235), (1.1, -2.2)], side=[(.15, .075), (.22, .040), (.30, .016), (.50, .003), (.64, 0), (.72, .007), (.83, .026), (.93, .055), (1.1, .09)],
        roof=[(1.18, .74), (.875, .905), (.10, 1.338), (-.22, 1.372), (-.65, 1.364), (-1.10, 1.318), (-1.24, 1.290), (-1.97, .962), (-2.5, .70)], cab=[(.6, .83), (.90, .782), (1.06, .728), (1.32, .592), (1.5, .50)], taper=[(-2.2, .115), (-1.5, .055), (-.5, .004), (.2, 0), (.9, .02)],
        shoulder=[(-2.4, .05), (-1.4, .045), (.8, .045), (1.6, .055), (2.1, .035)], corner=(.045, .045), bow=(.19, .12, 2.8), flare=(dict(out=.040, lip=.03, reach=.17, top=.86, long=1.0), dict(out=.044, lip=.03, reach=.19, top=.86, long=1.0)), soft=dict(roof=.030))


def sierra():
    """Ford Sierra RS Cosworth with the parts of the RS500 (1987): three doors, closed nose with a slot, big wing in the middle of the tailgate and a lip under it."""
    d = sierra_lines()
    s = Skin(body_field(d), (-.03, -2.40, .12), (.93, 2.20, 1.42)); h = d["wheelbase"] / 2
    for p in arches(d): s.region("ARCH", "x", p, -2, where=lambda m: m[:, 0] > .45)
    g = Glass(s, d); belt = curve([(-2, .962), (-1.4, .955), (0, .938), (1, .930)], .1)
    g.screen = g.pane(.835, .118, .20, head=.035)
    door = g.side(belt, None, -.385); sail(s, g, door); window(s, "PANE_DOOR", "x", door, look=.25); window(s, "PANE_BACK", "x", g.side(lambda y: belt(y) + .014 * step(-.9, -1.35, y), -.465, -1.495, .36, r=(.02, .02, .05, .06)), look=.25)
    window(s, "PANE_FRONT", "z", g.screen, look=.25, where=lambda m: (m[:, 2] > .88) & (m[:, 1] > -.2)); window(s, "PANE_REAR", "z", g.pane(-1.885, -1.255, -.16, r=.06), look=.25, where=lambda m: (m[:, 2] > .9) & (m[:, 1] < -1))
    post(s, g, belt, -.385, -.465, .030)
    # joints
    door_joint(s, g, [(.86, .24), (.90, .62), (.846, .876)], [(-.425, .925), (-.405, .24)], belt, door)
    s.joint("z", [(-.02, .885), (.35, .870), (.60, .830), (.685, .800), (.690, 1.2), (.678, 1.6), (.655, 1.84), (.60, 1.930), (.35, 1.980), (-.02, 1.992)], where=lambda m: m[:, 2] < 1.0)
    s.joint("z", [(-.02, -1.195), (.35, -1.195), (.52, -1.180), (.60, -1.55), (.655, -1.93), (.665, -2.30)], where=lambda m: m[:, 2] > .8); s.joint("-y", [(.665, .97), (.668, .60)], look=.3); s.joint("-y", [(-.02, .598), (.90, .598)], look=.1, where=lambda m: m[:, 1] < -1.9)
    s.joint("x", [(-1.6, .598), (-2.4, .598)], look=.25, where=lambda m: m[:, 1] < -1.6); s.joint("x", [(1.6, .566), (2.3, .566)], look=.25, where=lambda m: m[:, 1] > 1.6); s.joint("y", [(-.02, .566), (.90, .566)], look=.1, where=lambda m: m[:, 1] > 1.7)
    s.joint("x", ring([(-1.62, .69), (-1.62, .83), (-1.78, .83), (-1.78, .69)], .02), wide=.0035, closed=True)
    # nose: lamps that go round the corner, slot, mouth, ducts of the RS500
    s.region("HEAD", "y", ring([(.345, .592), (.738, .592), (.738, .690), (.345, .702)], .012), .1, where=lambda m: m[:, 1] > 1.6); round_corner(s, "IND_F", "y", .744, None, .592, .688, 1.80, lambda m: m[:, 1] > 1.6); s.region("RIM_L", "y", grow(ring([(.345, .592), (.738, .592), (.738, .690), (.345, .702)], .012), .006), .1, where=lambda m: m[:, 1] > 1.6)
    s.region("MOUTH", "y", ring([(-.2, .655), (.315, .655), (.315, .690), (-.2, .690)], .008), .1); s.region("MOUTH", "y", ring([(-.2, .275), (.36, .275), (.40, .415), (-.2, .415)], .02), .1); s.region("MOUTH", "y", ring([(.47, .315), (.70, .315), (.70, .415), (.47, .415)], .02), .1)
    s.region("STRIP", "y", [(-.2, .468), (.95, .468), (.95, .500), (-.2, .500)], .05, where=lambda m: m[:, 1] > 1.65); s.region("STRIP", "x", [(1.65, .468), (2.3, .468), (2.3, .500), (1.65, .500)], .05); s.region("STRIP", "-y", [(-.2, .478), (.95, .478), (.95, .510), (-.2, .510)], .05, where=lambda m: m[:, 1] < -1.7); s.region("STRIP", "x", [(-1.70, .478), (-2.4, .478), (-2.4, .510), (-1.70, .510)], .05)
    # tail
    T = dict(TAIL_A=(.62, None, .800, .848), TAIL_R=(.62, None, .672, .800), TAIL_B=(.50, .62, .672, .848), TAIL_W=(.425, .50, .672, .848))
    for n, (a, b, z0, z1) in T.items(): round_corner(s, n, "-y", a, b, z0, z1, -2.06, lambda m: m[:, 1] < -1.9)
    s.region("PLATE_IN", "-y", ring([(-.2, .672), (.395, .672), (.395, .800), (-.2, .800)], .012), .2)
    c, mv = assemble(d, s, dict(MOUTH=("black", .07), STRIP=("trim", -.003), BLACK=("trim", .001), PLATE_IN=("trim", .008), RIM_L=("trim", .002)), dict(HEAD=("lamp_glass", "head", .085, ((-.08, 0), (.09, 0))), IND_F=("lens_amber", "indicator"), TAIL_A=("lens_amber", "indicator"), TAIL_R=("lens_red", "rear"), TAIL_B=("lens_red", "brake"), TAIL_W=("lens_white", "reverse")))
    # the wing: a blade on a broad foot, drawn like the body
    top, thick = curve([(-1.80, 1.165), (-1.98, 1.205), (-2.15, 1.235), (-2.30, 1.262)], .05), curve([(-1.80, .010), (-1.90, .022), (-2.10, .024), (-2.29, .008)], .03)
    bow, drop = lambda x: .12 * (x / .6) ** 2.2, lambda x: .035 * max(x / .6 - .72, 0) / .28; w = Loft(top, thick, -1.83, -2.295, .615, bow, drop); put(c, "SPOILER_R", w.part(), "paint", mv)
    def foot(x, y, z): x = np.abs(x); k = np.clip((z - .95) / .25, 0, 1); yy = y - .12 * (x / .6) ** 2.2; return rmax(rmax(rmax(x - .235 + .055 * np.sin(k * math.pi), np.abs(y + 2.02 + .045 * k) - .115 + .04 * k, .035), z - top(yy) + thick(yy), .004), .90 - z, .01)
    w = Skin(foot, (-.03, -2.25, .86), (.30, -1.80, 1.26), h=.010, keep=1500); put(c, "SPOILER_F", w.part(w.F), "paint", mv)
    lip = curve([(-2.10, .950), (-2.20, .968), (-2.31, .992)], .03); l = Skin(lambda x, y, z: rmax(np.maximum(z - lip(y - .10 * (np.abs(x) / .7) ** 2.6), lip(y - .10 * (np.abs(x) / .7) ** 2.6) - .035 - z), np.maximum(np.maximum(y - .10 * (np.abs(x) / .7) ** 2.6 + 2.12, -2.315 - y + .10 * (np.abs(x) / .7) ** 2.6), np.abs(x) - .69), .008), (-.03, -2.36, .88), (.75, -1.98, 1.03), h=.008, keep=1300); put(c, "LIP", l.part(l.F), "trim", mv)
    y = mv(np.array([[0, tail_at(s, .732), 0]]))[0, 1]; c.add("PLATE", S.box((-.255, y - .004, .737), (.255, y + .006, .837)), "plate", bevel=.002)
    mirrors(c, s, g, belt, mv, "paint")
    cabin(c, mv, (.470, 1.300), (.600, .92)); shelf(c, s, mv, -1.885); R.rally(c, ((.52, 1.72),), vent=None, tow=tow(s, mv, ((.40, 2.02, 1), (-.40, -2.21, -1)), .375), z_tow=.375); S.antenna(c, .0, -.55, 1.405); S.exhaust(c, -.42, -2.092, .30); R.door_plate(c, .13, .595)
    ray = S.surface(c, ("BODY",))
    for sd in (-1, 1): p, _ = ray((sd * 1.4, -.25, .848), (-sd, 0, 0)); S.merged(c, "HANDLE", [S.box((min(p.x + sd * .014, p.x - sd * .01), -.33, .835), (max(p.x + sd * .014, p.x - sd * .01), -.17, .862))], "trim", bevel=.006)
    R.wiper(c, ((-.12, .955, -.54, .975), (.40, .955, -.04, .975)))
    R.wheels(c, lattice(c)); S.nuts(c, 0, .794, .826, 0, lock=.036); return c, dict(whole=True, joints=edges(s, "GAP", mv), roof=1.34, far=22000)


def edges(s, name, mv):
    """Points every millimetre along the edges of the pieces of that name, with the direction of the sheet there, on both sides of the car."""
    F = s.F[np.isin(s.tag, [i for i, q in enumerate(s.names) if q == name])]; e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, n = np.unique(e, axis=0, return_counts=True); a, b = s.V[e[n == 1]].transpose(1, 0, 2); k = np.ceil(np.linalg.norm(b - a, axis=1) / .001).astype(int) + 1
    p = np.concatenate([x + (y - x) * np.linspace(0, 1, m)[:, None] for x, y, m in zip(a, b, k)]); n = s.normal(p); p = mv(p); return np.concatenate([np.c_[p, n], np.c_[p * [-1, 1, 1], n * [-1, 1, 1]]])


def level(s, name, z0, z1, y0):
    """All of the skin between two heights, ahead of y0 (behind it when negative): a bumper or a strip round the end of the car."""
    k = np.sign(y0); far = lambda m: m[:, 1] * k > abs(y0) - .0002; loose = lambda m: m[:, 1] * k > abs(y0) - .12
    for z in (z0, z1):
        for v in ("x", "y" if k > 0 else "-y"): s.split(v, (-3, z), (3, z), .05, loose)
        s.split("z", (-1, y0), (1, y0), .05, loose); s.split("x", (y0, z0 - .01), (y0, z1 + .01), .05, loose)
    m = s.V[s.F].mean(1); s.names.append(name); s.tag[far(m) & (m[:, 2] > z0) & (m[:, 2] < z1) & (s.tag == 0)] = len(s.names) - 1


def build(q):
    """Any car of the field. q: the lines for body_field() and
    screen, rear = (foot, head, bow) of the panes as seen from above; belt = height of the foot of the side windows; sides = panes behind the door: (front edge, rear edge, lean); doors = y of the gaps, from the front; hood, lid = gaps of the bonnet and the tailgate from above; lid_down = (half width, height) where the tailgate ends
    head, ind, mouth = openings in the nose (seen from the front), tails = lamps at the back; bumper = (z0, z1, material) in front and behind; strip; plate = (z0, z1, half width of the recess); extra(c, mv, s) = what only this car has."""
    s = Skin(body_field(q), (-.03, min(q["tail"], key=lambda t: t[1])[1] - .06, .12), (.95, max(q["nose"], key=lambda t: t[1])[1] + .06, 1.48)); h = q["wheelbase"] / 2; g = Glass(s, q); r = q["arch"]; mats = dict(MOUTH=("black", .06), STRIP=("trim", -.003), BLACK=("trim", .001), PLATE_IN=("trim", .008), GRILLE=("black", .018), RIM_L=("trim", .002), FACE=("trim", .002), ARCH_TRIM=("trim", -.004), SILL_T=("trim", 0.0), REDLINE=("red", -.001)); lamps = {}
    nose = lambda m: m[:, 1] > h + .42; back = lambda m: m[:, 1] < -h - .42; wide = lambda m: m[:, 0] > .45
    for p in arches(q): s.region("ARCH", "x", p, -2, where=wide)          # -2: the underside too, or a strip of it stays across the wheel
    if q.get("arch_trim"):
        for wy in (h, -h): k = r + q["arch_trim"]; s.region("ARCH_TRIM", "x", [(wy + k * math.cos(a), .30 + k * math.sin(a)) for a in np.linspace(-.3, math.pi + .3, 41)], .25, where=wide)
    if "sill_trim" in q: s.region("SILL_T", "x", [(-3, .0), (3, .0), (3, q["sill_trim"]), (-3, q["sill_trim"])], .2, where=lambda m: wide(m) & (np.abs(m[:, 1]) < h))
    belt = curve(q["belt"], .1); doors = q["doors"]; m = q.get("margin", .024) + .003; four = len(doors) > 2
    g.screen = g.pane(*q["screen_"], head=.035)
    door = g.side(belt, None, doors[1] + .035, m=m); sail(s, g, door); window(s, "PANE_DOOR", "x", door, look=.25)
    for yf, yr, lean, *rr in q["sides"]: window(s, "PANE_BACK", "x", g.side(lambda y, up=rr[1] if len(rr) > 1 else 0: belt(y) + up, yf, yr, lean, m=m, r=rr[0] if rr else (.02, .02, .04, .04)), look=.25)
    window(s, "PANE_FRONT", "z", g.screen, look=.2, where=lambda m: (m[:, 2] > .85) & (m[:, 1] > -.2))
    y0, y1, bow, *v = q["rear_"]; window(s, "PANE_REAR", "z", g.pane(y0, y1, bow, v[1] if len(v) > 1 else .03, r=.06), look=v[0] if v else .2, where=lambda m: (m[:, 2] > .85) & (m[:, 1] < -.9))
    for a, b in q.get("posts", [(doors[1] + .035, q["sides"][0][0])]): post(s, g, belt, a, b, m)
    zs = q.get("door_z", .24); y = doors[0]; door_joint(s, g, [(y, zs), (y + .035, .62), (y - .012, belt(y) - .05)], [(doors[1], belt(doors[1]) - .012), (doors[1] + (.02 if not four else 0), zs)], belt, door)
    if four:                                                                                              # rear door: round the wheel, up to the belt and along the roof
        a, b = doors[1], doors[2]; way = [(a, zs), (-h + r + .16, zs), (-h + r + .05, .42), (-h + r * .72, .30 + r * .92), (b - .02, .80), (b, belt(b) - .012)]; s.joint("x", dense(corners(way, (0, .08, .1, .06, .05, 0)), .08, False), look=.25)
    e = lambda p: [(-.02, p[0][1]), *p]
    s.joint("z", q["hood"], where=lambda m: m[:, 2] < 1.02); s.joint("z", q["lid"], where=lambda m: m[:, 2] > .7)
    if q.get("lid_top"): s.joint("z", q["lid_top"], where=lambda m: m[:, 2] > 1.0, look=.05)              # head of the tailgate, across the roof to the side windows
    if "lid_down" in q: x, z0, z1, *in_ = q["lid_down"]; s.joint("-y", [(x, z1), (x, in_[1]), (in_[0], in_[1]), (in_[0], z0)] if in_ else [(x, z1), (x, q.get("lid_line", z0))], where=back); s.joint("-y", [(-.02, z0), (1, z0)], look=.1, where=back); s.joint("x", [(-h - .3, z0), (-3, z0)], look=.25, where=back) if "skirt" not in q else s.joint("x", [(-h - .165, z0 - .062), (-h - .30, z0 - .040), (-h - .46, z0), (-3, z0)], wide=.007, look=.2, where=lambda m: m[:, 1] < -h - .15)      # the bumper is a part of its own as far as the wheel
    if "lid_line" in q: s.joint("-y", [(-.02, q["lid_line"]), (q["lid_down"][0], q["lid_line"])], where=back)                             # tailgate that ends above the lamps
    if "seam" in q: s.joint("x", [(h + .3, q["seam"]), (3, q["seam"])] if "skirt" not in q else [(h + .165, q["seam"] - .045), (h + .30, q["seam"] - .030), (h + .46, q["seam"]), (3, q["seam"])], wide=.0045 if "skirt" not in q else .007, look=.2, where=(lambda m: m[:, 1] > h + .15) if "skirt" in q else nose); s.joint("y", [(-.02, q["seam"]), (1, q["seam"])], look=.1, where=nose)
    y, z = q.get("cap", (-h - .28, .76)); s.joint("x", ring([(y + .08, z - .07), (y + .08, z + .07), (y - .08, z + .07), (y - .08, z - .07)], .02), wide=.0055, closed=True)
    # nose
    for i, (kind, p, *o) in enumerate(q["front"]):
        n = f"{kind}_{i}"
        if kind == "HEAD": p = ring(p, .012) if len(p) < 9 else p; s.region(n, "y", p, .08, where=nose); s.region("RIM_L", "y", grow(p, .006), .08, where=nose); lamps[n] = ("lamp_glass", o[0] if o else "head", q.get("bowl", .085), o[1] if len(o) > 1 else ((0, 0),))
        elif kind in ("IND", "PARK", "TURN"): a, b, z0, z1, *y = p; round_corner(s, n, "y", a, b, z0, z1, y[0] if y else 9, nose); lamps[n] = ("lens_amber" if kind == "IND" else "lens_white", "indicator" if kind != "PARK" else None)
        elif kind == "SMOKE": a, b, z0, z1, *y = p; round_corner(s, n, "y", a, b, z0, z1, y[0] if y else 9, nose); lamps[n] = ("smoke", None)          # dark cover over the lamps
        elif kind == "FOG": s.region(n, "y", p, .08, where=nose); s.region("RIM_F", "y", grow(p, .008), .08, where=nose); mats["RIM_F"] = ("trim", .0205); lamps[n] = ("lens_fog", "aux", .050, ((0, 0),), .013)          # a bowl behind clear glass, sunk into the bumper with a dark edge
        else: s.region(kind, "y", ring(p, .012), .08, where=nose)
    if "ribs" in q:
        name, x1, z0, z1, n, mat, deep = q["ribs"]; t = (z1 - z0) / n; own = [i for i, w in enumerate(s.names) if w == name]; mats["RIBS"] = (mat, deep)
        for i in range(n): a = z0 + t * i; s.region("RIBS", "y", [(-.3, a + t * .25), (x1, a + t * .25), (x1, a + t * .80), (-.3, a + t * .80)], .08, where=nose, over=True, only=own)
    for i, (kind, a, b, z0, z1, *y) in enumerate(q["tails"]): n = f"TAIL_{i}"; round_corner(s, n, "-y", a, b, z0, z1, y[0] if y else -9, back, only=[0] + [k for k, w in enumerate(s.names) if w == "GAP"]); lamps[n] = dict(A=("lens_amber", "indicator"), R=("lens_red", "rear"), B=("lens_red", "brake"), W=("lens_white", "reverse"), X=("lens_red", None))[kind]
    if "lamp_lines" in q:                                                                                 # fine black lines across the lamps
        own = [k for k, w in enumerate(s.names) if w and w.startswith("TAIL_")]; a, z0, z1, n, y = q["lamp_lines"]; mats["LAMP_LINE"] = ("trim", -.0005)
        for i in range(1, n): z = z0 + (z1 - z0) * i / n; round_corner(s, "LAMP_LINE", "-y", a, None, z - .0022, z + .0022, y, back, only=own)
    for kind, a, b, z0, z1, *y in q["tails"]: round_corner(s, "RIM_L", "-y", a - .006, b and b + .006, z0 - .006, z1 + .006, y[0] + .006 if y else -9, back)      # frame of black rubber round the lamps
    if "plate" in q: z0, z1, x = q["plate"]; s.region("PLATE_IN", "-y", ring([(-.3, z0), (x, z0), (x, z1), (-.3, z1)], .012), .2, where=back)
    for i, (z0, z1, y) in enumerate(q.get("strips", [])): level(s, "STRIP", z0, z1, y)
    for i, (z0, z1, y) in enumerate(q.get("bumpers", [])): level(s, f"BUMP_{i}", z0, z1, math.copysign(h + r - .03, y)); mats[f"BUMP_{i}"] = ("trim", 0.0)
    c, mv = assemble(q, s, mats, lamps); P = lambda x, y, z: tuple(mv(np.array([[x, y, z]]))[0])
    z = q["plate_at"][1]; a = P(0, tail_at(s, z), z); c.add("PLATE", S.box((-.255, a[1] - .004, a[2] - .05), (.255, a[1] + .006, a[2] + .05)), "plate", bevel=.002)
    mirrors(c, s, g, belt, mv, q.get("mirror", "paint"))
    xr, zr = float(np.interp(-.3, [0, 1], [0, 0])), g.top(-.35) + LIFT - .025; cabin(c, mv, (.475 if "cage" not in q else q["cage"], zr), (.60, .92), q.get("dash", .945), y0=min(-.44, doors[1] - .02), y1=min(.18, q["screen_"][1] - .06), foot=min(.70, q["cabin"][1] - .20)); shelf(c, s, mv, q["rear_"][0]); f = q.get("works", {}); R.rally(c, f.get("pins", ((.50, 1.65),)), vent=f.get("vent"), tow=tow(s, mv, f["tow"], f.get("z_tow", .375)), z_tow=f.get("z_tow", .375)); S.antenna(c, .0, -.55, reach(s, np.array([[0, -.55, 0]]), 2, 1.0, 1.5)[0, 2] + LIFT); ex = f.get("exhaust", (-.42, None, .30)); S.exhaust(c, ex[0], mv(np.array([[0, min(t[1] for t in q["tail"]), 0]]))[0, 1] + .10, ex[2]); R.door_plate(c, *PLATE)
    ray = S.surface(c, ("BODY",))
    for y in q.get("handles", [doors[1] + .15]):
        for sd in (-1, 1):
            p, _ = ray((sd * 1.4, y, belt(y) - .055), (-sd, 0, 0))
            if p: c.add("HANDLE", S.box((min(p.x + sd * .014, p.x - sd * .01), y - .075, p.z - .013), (max(p.x + sd * .014, p.x - sd * .01), y + .075, p.z + .013)), "trim", bevel=.006)
    ray = S.surface(c, ("GLASS_FRONT",)); z = min(v.co.z for o in c.parts if o["name0"] == "GLASS_FRONT" for v in o.data.vertices) + .022; R.wiper(c, ((-.12, z, -.52, z + .02), (.40, z, -.04, z + .02)))
    if "extra" in q: q["extra"](c, mv, s)
    if q.get("rim") == "lattice": R.wheels(c, lattice(c)); S.nuts(c, 0, .794, .826, 0, lock=.036)
    else: spokes, style, nuts = q["rim"]; own_wheels(c, spokes, style)
    return c, dict(whole=True, roof=g.top(-.4) + LIFT + .03, far=22000, joints=edges(s, "GAP", mv), lids=getattr(c, "lids", None), hood=[tuple(mv(np.array([[x, y, .8]]))[0][:2]) for x, y in q["hood"]])


def own_wheels(c, spokes, style):
    """Rims from numbers, on the tyres of the real bodies."""
    def rim(sd): S.wheel(c, sd, spokes, "rim", style)
    for sd in (-1, 1): rim(sd)
    keep = [o for o in c.parts if o["name0"] in ("RIM", "SPOKES", "CENTRE", "CAP", "NUTS")]; parts = list(c.parts); n = {id(o) for o in parts if o["node"].startswith(("wheel", "hub", "flap")) or o["name0"] == "STRUT"}
    S.narrow_wheels(c, .98, .052); S.flaps(c); S.press(c)


class Loft:
    """A thin blade swept across the car. It is thinner than the net a Skin is cut from, which left it lumpy like snow with a torn edge. top, thick: curves over y; bow, drop: how far the blade goes forwards and down at x; foot: (x, half width, y, half length, z of the bottom)."""
    def __init__(self, t, w, a, b, half, bow, drop, foot=None, R=.05):
        r = .010; X = np.concatenate([np.linspace(0, half - R, 15)[:-1], half - R + (R - r) * np.sin(np.linspace(0, math.pi / 2, 7))[:-1], half - r + r * np.sin(np.linspace(0, math.pi / 2, 5))]); s = (1 - np.cos(np.linspace(0, math.pi, 15))) / 2; rows = []
        for x in X:
            c = R - math.sqrt(max(R * R - max(x - half + R, 0) ** 2, 0)); lo, hi = b + c, a - c; y = hi + (lo - hi) * s; h = w(y); e = np.minimum(np.minimum(hi - y, y - lo) / np.maximum(h, 1e-4), 1); h = h * np.sqrt(np.maximum(1 - (1 - e) ** 2, 0)) * math.sqrt(max(1 - max((x - half + r) / r, 0) ** 2, 0)); m = t(y) - w(y) - drop(x)
            y = y + bow(x); top = np.stack([np.full(len(y), x), y, m + h], 1); low = np.stack([np.full(len(y), x), y, m - h], 1); rows.append(np.concatenate([top, low[-2:0:-1]]))
        G = np.array(rows); G = np.concatenate([G[:0:-1] * (-1, 1, 1), G]); parts = [self.grid(G)]
        if foot:
            fx, fw, fy, fl, z0 = foot; spans = [(-fx - fw, fx + fw)] if fx < fw else [(fx - fw, fx + fw), (-fx - fw, -fx + fw)]
            for x0, x1 in spans:
                q = .008; k = np.linspace(0, math.pi / 2, 5); side = np.linspace(x0 + q, x1 - q, max(2, int((x1 - x0) / .05) + 1))[1:-1]
                P = [(x1 - q + q * math.cos(u), fl - q + q * math.sin(u)) for u in k] + [(x, fl) for x in side[::-1]] + [(x0 + q - q * math.sin(u), fl - q + q * math.cos(u)) for u in k] + [(x0 + q - q * math.cos(u), -fl + q - q * math.sin(u)) for u in k] + [(x, -fl) for x in side] + [(x1 - q + q * math.sin(u), -fl + q - q * math.cos(u)) for u in k]
                P = np.array(P); d = np.array([bow(abs(x)) for x in P[:, 0]]); y = fy + P[:, 1]; up = t(np.clip(y, b, a)) - w(np.clip(y, b, a)) - np.array([drop(abs(x)) for x in P[:, 0]]); parts.append(self.grid(np.stack([np.stack([P[:, 0], y + d, z], 1) for z in (np.full(len(P), z0), up)])))
        self.F = None; self.Q, self.M = (np.concatenate([p[i] for p in parts]) for i in (0, 1))

    @staticmethod
    def grid(G, ring=True):
        n, m = G.shape[:2]; i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 1); a, b, c, d = i[:-1], i[1:], j[1:], j[:-1]; a, b, c, d = (a, b, c, d) if ring else (v[:, :-1] for v in (a, b, c, d)); F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        F = F[:, ::-1]
        V, at = np.unique(np.round(G.reshape(-1, 3), 7), axis=0, return_inverse=True); F = at.reshape(-1)[F]; N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); k = np.linalg.norm(N, axis=1) > 1e-11; F, N = F[k], N[k]; S_ = np.zeros_like(V)
        for q in range(3): np.add.at(S_, F[:, q], N)
        return V[F].reshape(-1, 3), (S_ / np.maximum(np.linalg.norm(S_, axis=1, keepdims=True), 1e-12))[F].reshape(-1, 3)

    def part(self, *_): return self.Q, self.M


def blade(top, thick, half, bow=.10, foot=None, tip=.0, crown=0):
    """Spoiler: a blade along the line top (y, z) as wide as half, bent forwards at its ends; crown: it follows a roof that falls to the sides."""
    return Loft(curve(top, .03), curve(thick, .02), max(p[0] for p in top), min(p[0] for p in top), half, lambda x: bow * (x / half) ** 2.2, lambda x: crown * x * x + tip * min(max((x / half - .7) / .3, 0), 1) ** 2, foot)


def overhang(q, front, rear):
    """The same car with its nose and its tail moved so that they end at front and rear metres from the middle; nothing changes between the axles."""
    h = q["wheelbase"] / 2; n, t = max(v for _, v in q["nose"]), min(v for _, v in q["tail"]); a, b = h + .10, -h - .10
    def f(y): return y + (front - n) * min(max((y - a) / (n - a), 0), 1.3) + (rear - t) * min(max((y - b) / (t - b), 0), 1.3)
    q = dict(q); q.setdefault("lid_top", [])
    for k in ("deck", "width", "sill"): q[k] = [(f(y), v) for y, v in q[k]]
    for k in ("nose", "tail"): q[k] = [(z, f(y)) for z, y in q[k]]
    for k in ("hood", "lid", "lid_top"): q[k] = [(x, f(y)) for x, y in q[k]]
    q["front"] = [(k, (*p[:4], f(p[4]))) if k in ("IND", "PARK", "TURN", "SMOKE") and len(p) > 4 else (k, p, *o) for k, p, *o in q["front"]]; q["tails"] = [(*p[:5], f(p[5])) if len(p) > 5 else p for p in q["tails"]]
    q["strips"] = [(z0, z1, f(y)) for z0, z1, y in q.get("strips", [])]; y, z = q["plate_at"]; q["plate_at"] = (f(y), z); w = q["works"] = dict(q["works"]); w["tow"] = tuple((x, f(y), *o) for x, y, *o in w["tow"]); w["pins"] = tuple((x, f(y)) for x, y in w["pins"]); return q


FIVE, SEVEN, EIGHT = (5, dict(w=(.030, .040), x=(.040, .050, .062, .074, .078), nuts=4), 4), (7, dict(w=(.020, .028), x=(.036, .046, .060, .074, .078), nuts=4), 4), (8, dict(w=(.018, .024), x=(.036, .046, .060, .074, .078), nuts=4), 4)
circle = lambda x, z, r, n=36: [(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]


def golf():
    """Volkswagen Golf GTI 16V as built until the summer of 1989 (the big bumpers came later): upright hatchback with three doors, very thick rear pillar, two round lamps on each side of a black grille with a red line, slim black bumpers over a painted apron, black lip over the rear window."""
    face = [(-.3, .616), (.690, .616), (.690, .790), (-.3, .790)]
    def extra(c, mv, s):
        top, thick = curve([(-1.50, 1.383), (-1.62, 1.378), (-1.725, 1.374)], .03), curve([(-1.49, .004), (-1.56, .016), (-1.66, .019), (-1.72, .007)], .02)   # lies on the edge of the roof and follows its bow
        k = Loft(top, thick, -1.50, -1.728, .565, lambda x: .10 * x * x, lambda x: .075 * x * x + .030 * float(step(.40, .58, x))); put(c, "SPOILER_R", k.part(k.F), "trim", mv)
    return build(dict(wheelbase=2.475, arch=.345, arch_x=.83, cabin=(-1.72, .92), cant=.045, crown=.024, dome=.075, screen=.16, rear=.10, waist=.014,
        deck=[(-2.2, .95), (-1.2, .955), (0, .945), (.92, .935), (1.3, .908), (1.7, .866), (1.93, .820), (2.1, .785)], width=[(-2.1, .765), (-1.6, .792), (-1.0, .803), (.9, .803), (1.5, .795), (2.05, .765)], sill=[(-2.1, .33), (-1.6, .22), (-1.0, .19), (1.4, .19), (1.8, .20), (2.1, .21)],
        nose=[(.15, 1.94), (.24, 1.965), (.385, 1.985), (.408, 2.045), (.548, 2.045), (.575, 1.982), (.62, 1.972), (.78, 1.950), (.86, 1.915), (1.0, 1.85)], tail=[(.2, -1.83), (.32, -1.872), (.405, -1.888), (.428, -1.948), (.572, -1.948), (.598, -1.888), (.80, -1.874), (.95, -1.850), (1.4, -1.80)], side=[(.15, .065), (.22, .035), (.32, .012), (.50, .002), (.62, 0), (.74, .006), (.86, .020), (.95, .040), (1.1, .07)],
        roof=[(1.3, .74), (1.02, .935), (.36, 1.340), (.05, 1.388), (-.40, 1.403), (-1.10, 1.396), (-1.56, 1.366), (-1.66, 1.315), (-1.858, .955), (-1.872, .70)], cab=[(.6, .80), (.92, .755), (1.1, .715), (1.36, .620), (1.5, .57)], taper=[(-1.9, .050), (-1.2, .015), (-.4, 0), (.4, 0), (1.0, .015)], corner=(.05, .05), bow=(.10, .085, 3.2), flare=(dict(out=.045, lip=.045, reach=.12, top=.84), dict(out=.045, lip=.045, reach=.12, top=.84)), shoulder=[(-2, .04), (1.2, .05), (2, .05)],
        belt=[(-1.6, .985), (-.5, .965), (.9, .950)], doors=(.93, -.40), sides=[(-.475, -1.22, .17, (.02, .02, .06, .05))], screen_=(.985, .385, .16), rear_=(-1.832, -1.680, -.10, .1, .085), hood=[(-.02, .985), (.40, .965), (.62, .930), (.690, .90), (.690, 1.4), (.680, 1.80), (.655, 1.885), (.35, 1.925), (-.02, 1.932)], lid=[(-.02, -1.60), (.50, -1.59), (.60, -1.62), (.655, -1.82)], lid_down=(.655, .612, .96, .392, .848), cap=(-1.60, .80),
        front=[("HEAD", circle(.588, .703, .080), "head"), ("HEAD", circle(.408, .703, .066), "head"), ("FACE", face), ("REDLINE", grow(face, .007)), ("FACE", grow(face, .017)), ("IND", (.585, .73, .445, .508)), ("MOUTH", [(-.3, .262), (.44, .262), (.44, .368), (-.3, .368)])], bowl=.075, ribs=("FACE", .318, .626, .780, 5, "black", -.006),
        tails=[("A", .575, None, .765, .838, -1.78), ("R", .575, None, .630, .765, -1.78), ("B", .46, .575, .630, .838), ("W", .40, .46, .630, .838)], plate=(.655, .800, .372), plate_at=(-1.884, .728), bumpers=[(.398, .560, 1.655), (.418, .584, -1.65)], arch_trim=.036, sill_trim=.262, mirror="trim", handles=(-.27,),
        works=dict(pins=((.50, 1.72),), tow=((.40, 1.96, 1), (-.40, -1.83, -1)), z_tow=.335, exhaust=(-.42, None, .27)), extra=extra, rim=EIGHT))


def celica():
    """Toyota Celica GT-Four (ST165, 1987): low rounded coupe with a hatch, lamps that rise out of the nose, slim mouth in the bumper."""
    def extra(c, mv, s):
        S.popups(c, 1.945, .738, .545, .25, .115); k = blade([(-1.96, .985), (-2.06, .995), (-2.165, .990)], [(-1.96, .010), (-2.04, .016), (-2.16, .009)], .70, .10, foot=(.60, .020, -2.06, .072, .87), tip=.05); put(c, "SPOILER_R", k.part(k.F), "paint", mv)
    return build(overhang(dict(wheelbase=2.525, arch=.348, arch_x=.835, cabin=(-1.85, .90), cant=.05, crown=.045, dome=.13, screen=.26, rear=.18, waist=.02,
        deck=[(-2.4, .885), (-2.0, .905), (-1.2, .915), (0, .905), (.85, .885), (1.2, .848), (1.6, .798), (1.85, .755), (2.02, .722), (2.2, .685)], width=[(-2.4, .755), (-1.9, .805), (-1.3, .830), (0, .838), (1.0, .832), (1.5, .818), (1.9, .800), (2.2, .782)], sill=[(-2.4, .34), (-1.75, .22), (-1.2, .18), (1.4, .18), (1.8, .19), (2.2, .21)],
        nose=[(.15, 2.04), (.25, 2.095), (.38, 2.118), (.50, 2.116), (.545, 2.098), (.60, 2.088), (.70, 2.062), (.80, 2.03)], tail=[(.2, -2.16), (.32, -2.225), (.44, -2.250), (.625, -2.248), (.650, -2.206), (.85, -2.192), (1.0, -2.17)], side=[(.15, .085), (.22, .048), (.32, .018), (.50, .003), (.62, 0), (.72, .010), (.82, .032), (.91, .062), (1.1, .10)],
        roof=[(1.25, .70), (.93, .885), (.18, 1.240), (-.15, 1.283), (-.55, 1.285), (-1.02, 1.232), (-1.20, 1.195), (-1.98, .905), (-2.4, .74)], cab=[(.6, .83), (.88, .770), (1.05, .708), (1.25, .575), (1.4, .48)], taper=[(-2.2, .13), (-1.5, .065), (-.5, .005), (.2, 0), (.9, .03)], corner=(.036, .070), bow=(.23, .16, 2.7), flare=(dict(out=.032, lip=.02, reach=.20, top=.84), dict(out=.036, lip=.02, reach=.22, top=.84)), shoulder=[(-2.4, .06), (-1.2, .055), (.8, .06), (1.7, .050), (2.0, .024), (2.2, .020)],
        soft=dict(deck=.08, side=.04, roof=.045), belt=[(-1.6, .935), (-.5, .918), (.9, .905)], doors=(.86, -.46), sides=[(-.535, -1.42, .33, (.02, .02, .05, .08))], margin=.022, screen_=(.885, .215, .26), rear_=(-1.90, -1.19, -.18), hood=[(-.02, .915), (.35, .895), (.60, .845), (.700, .80), (.705, 1.2), (.690, 1.6), (.655, 1.86), (.645, 1.915), (.55, 1.962), (.30, 2.022), (-.02, 2.036)], lid=[(.655, -1.88), (.665, -1.92), (.675, -2.24)], lid_top=[(-.02, -1.095), (.40, -1.095), (.72, -1.075)], lid_down=(.675, .645, .90), seam=.547, skirt=True, bands=((.12, .628, .010),), cap=(-1.66, .74),
        front=[("GRILLE", [(-.3, .562), (.438, .562), (.438, .692), (-.3, .692)]), ("SMOKE", (.446, .690, .562, .692)), ("SMOKE", (.697, None, .628, .690, 1.90)), ("IND", (.697, None, .562, .622, 1.90)), ("MOUTH", [(-.3, .282), (.278, .282), (.278, .392), (-.3, .392)]), ("FOG", circle(.345, .336, .056, 28)), ("MOUTH", [(.435, .288), (.700, .288), (.715, .390), (.435, .390)])],
        ribs=("GRILLE", .434, .566, .652, 3, "trim", .006), tails=[("R", .36, None, .748, .832, -2.00), ("A", .60, None, .660, .748, -2.00), ("W", .48, .60, .660, .748), ("B", .36, .48, .660, .748)], plate=(.664, .828, .350), lid_line=.852, plate_at=(-2.232, .742), strips=[(.497, .528, 1.68), (.470, .492, -1.68)], mirror="paint", handles=(-.32,), dash=.925,
        works=dict(pins=((.50, 1.62),), tow=((.40, 2.02, 1), (-.40, -2.17, -1)), z_tow=.425, exhaust=(-.42, None, .29), vent=(.02, .16)), extra=extra, rim=FIVE), 2.19, -2.173))


def mazda():
    """Mazda 323 4WD (BF, 1986): square hatchback with three doors, wide lamps round the corner, slot between them, scoop on the bonnet."""
    def extra(c, mv, s):
        k = blade([(-1.42, 1.345), (-1.56, 1.350), (-1.70, 1.335)], [(-1.42, .006), (-1.55, .013), (-1.69, .008)], .54, .06, tip=.030, crown=.085); put(c, "SPOILER_R", k.part(k.F), "paint", mv)
    return build(dict(wheelbase=2.40, arch=.345, arch_x=.83, cabin=(-1.70, .90), cant=.045, crown=.024, dome=.085, screen=.17, rear=.11,
        deck=[(-2.2, .93), (-1.2, .935), (0, .925), (.88, .915), (1.3, .872), (1.7, .806), (1.92, .748), (2.1, .69)], width=[(-2.1, .755), (-1.6, .785), (-1.0, .800), (.9, .800), (1.5, .790), (2.05, .755)], sill=[(-2.1, .33), (-1.6, .22), (-1.0, .185), (1.4, .185), (1.8, .19), (2.1, .20)],
        nose=[(.15, 1.96), (.24, 2.000), (.36, 2.025), (.53, 2.025), (.56, 1.985), (.62, 1.972), (.72, 1.945), (.80, 1.90), (1.0, 1.82)], tail=[(.2, -1.85), (.32, -1.915), (.42, -1.940), (.575, -1.940), (.60, -1.900), (.80, -1.885), (.93, -1.865), (1.3, -1.83)], side=[(.15, .065), (.22, .035), (.32, .012), (.50, .002), (.62, 0), (.74, .008), (.85, .024), (.93, .048), (1.1, .08)],
        roof=[(1.22, .72), (.94, .915), (.26, 1.300), (-.02, 1.342), (-.45, 1.356), (-1.10, 1.346), (-1.45, 1.312), (-1.56, 1.270), (-1.862, .935), (-1.880, .70)], cab=[(.6, .80), (.90, .752), (1.08, .708), (1.31, .608), (1.5, .53)], taper=[(-1.9, .060), (-1.2, .018), (-.4, 0), (.4, 0), (1.0, .02)], corner=(.045, .045), bow=(.13, .09, 3.0), flare=(dict(out=.046, lip=.03, reach=.15, top=.82), dict(out=.046, lip=.03, reach=.15, top=.82)), shoulder=[(-2, .04), (1.2, .045), (2, .04)],
        belt=[(-1.6, .955), (-.5, .940), (.9, .925)], doors=(.88, -.42), sides=[(-.495, -1.40, .16, (.02, .02, .05, .05))], screen_=(.905, .285, .17), rear_=(-1.815, -1.565, -.11, .15), hood=[(-.02, .930), (.40, .910), (.62, .872), (.690, .84), (.690, 1.3), (.680, 1.72), (.655, 1.835), (.35, 1.895), (-.02, 1.905)], lid=[(-.02, -1.49), (.50, -1.48), (.59, -1.51), (.655, -1.84)], lid_down=(.655, .625, .94), seam=.562, cap=(-1.56, .77),
        front=[("HEAD", [(.36, .592), (.712, .592), (.712, .699), (.36, .706)], "head", ((-.07, 0), (.08, 0))), ("IND", (.718, None, .592, .698, 1.76)), ("IND", (.46, .62, .450, .492)), ("MOUTH", [(-.3, .618), (.345, .618), (.345, .694), (-.3, .694)]), ("MOUTH", [(-.3, .285), (.46, .285), (.50, .400), (-.3, .400)])],
        tails=[("A", .60, None, .790, .845, -1.80), ("R", .60, None, .655, .790, -1.80), ("B", .48, .60, .655, .845), ("W", .41, .48, .655, .845)], plate=(.665, .805, .39), plate_at=(-1.892, .735), ribs=("MOUTH", .345, .622, .690, 4, "trim", .010), strips=[(.465, .495, -1.62)], mirror="trim", handles=(-.28,),
        works=dict(pins=((.50, 1.62),), tow=((.40, 1.93, 1), (-.40, -1.86, -1)), exhaust=(-.42, None, .29), vent=(.10, .15)), extra=extra, rim=SEVEN))


def supra():
    """Toyota Supra Turbo (A70, 1986): long bonnet with lamps that rise out of it, round nose with a thin mouth, large glass hatch, loop spoiler."""
    def extra(c, mv, s):
        S.popups(c, 2.00, .712, .56, .26, .115); k = blade([(-2.12, 1.010), (-2.22, 1.022), (-2.345, 1.016)], [(-2.12, .010), (-2.20, .016), (-2.34, .009)], .72, .10, foot=(.655, .026, -2.24, .080, .86), tip=.06); put(c, "SPOILER_R", k.part(k.F), "paint", mv)
    return build(overhang(dict(wheelbase=2.595, arch=.350, arch_x=.838, cabin=(-1.95, .78), cant=.05, crown=.050, dome=.13, screen=.27, rear=.18, waist=.02,
        deck=[(-2.5, .895), (-2.1, .915), (-1.2, .925), (0, .910), (.75, .888), (1.2, .842), (1.6, .775), (1.95, .695), (2.12, .632), (2.3, .55)], width=[(-2.5, .765), (-2.0, .815), (-1.3, .838), (0, .840), (1.0, .836), (1.5, .826), (1.95, .795), (2.3, .74)], sill=[(-2.5, .34), (-1.8, .22), (-1.2, .18), (1.4, .18), (1.85, .19), (2.3, .21)],
        nose=[(.15, 2.13), (.25, 2.185), (.38, 2.215), (.51, 2.212), (.59, 2.175), (.65, 2.12), (.8, 1.98)], tail=[(.2, -2.26), (.32, -2.335), (.44, -2.365), (.625, -2.362), (.650, -2.320), (.86, -2.300), (1.0, -2.27)], side=[(.15, .085), (.22, .048), (.32, .018), (.50, .003), (.61, 0), (.71, .010), (.82, .032), (.91, .060), (1.1, .10)],
        roof=[(1.15, .70), (.80, .888), (.06, 1.250), (-.25, 1.296), (-.62, 1.300), (-1.10, 1.250), (-1.28, 1.212), (-2.08, .915), (-2.5, .75)], cab=[(.6, .83), (.88, .775), (1.05, .715), (1.26, .580), (1.4, .49)], taper=[(-2.3, .13), (-1.6, .065), (-.6, .005), (.1, 0), (.8, .03)], corner=(.085, .070), bow=(.29, .17, 2.6), flare=(dict(out=.034, lip=.02, reach=.20, top=.85), dict(out=.038, lip=.02, reach=.22, top=.86)), shoulder=[(-2.4, .06), (-1.2, .055), (.8, .06), (2.1, .055)],
        soft=dict(deck=.08, side=.04, roof=.045), belt=[(-1.7, .945), (-.6, .926), (.8, .910)], doors=(.74, -.56), sides=[(-.635, -1.52, .33, (.02, .02, .05, .08))], margin=.022, screen_=(.755, .095, .27), rear_=(-2.00, -1.27, -.18), hood=[(-.02, .785), (.35, .765), (.60, .715), (.705, .67), (.712, 1.2), (.705, 1.6), (.670, 1.92), (.56, 2.04), (.30, 2.10), (-.02, 2.112)], lid=[(.665, -1.96), (.675, -2.0), (.685, -2.36)], lid_top=[(-.02, -1.18), (.40, -1.18), (.74, -1.16)], lid_down=(.685, .645, .91), seam=.592, skirt=True, bands=((.12, .628, .010),), cap=(-1.74, .74),
        front=[("IND", (.43, .60, .533, .582)), ("PARK", (.606, .70, .533, .582)), ("IND", (.706, None, .533, .582, 1.80)), ("GRILLE", [(-.3, .531), (.422, .531), (.422, .584), (-.3, .584)]), ("MOUTH", [(-.3, .280), (.50, .280), (.54, .400), (-.3, .400)]), ("FOG", [(.58, .315), (.70, .315), (.70, .385), (.58, .385)])],
        tails=[("A", .64, None, .672, .806, -2.12), ("R", .47, .64, .740, .806), ("B", .47, .64, .672, .740), ("W", .33, .47, .672, .740), ("R", .33, .47, .740, .806)], plate=(.668, .810, .318), lid_line=.848, plate_at=(-2.345, .748), strips=[(.462, .484, 1.75), (.462, .484, -1.75)], mirror="paint", handles=(-.42,), dash=.93,
        works=dict(pins=((.52, 1.72),), tow=((.40, 2.10, 1), (-.40, -2.27, -1)), z_tow=.425, exhaust=(-.42, None, .29), vent=None), extra=extra, rim=FIVE), 2.245, -2.375))


def kadett():
    """Opel Kadett GSi 16V (E, 1988): smooth hatchback with three doors, low nose with wide lamps, black spoiler under the rear window. Only the GSi has fine black lines across the tail lamps and a black strip between them, only the 16V two exhaust pipes (ascona-info.de, kadett-info.de)."""
    def extra(c, mv, s): k = blade([(-1.70, 1.030), (-1.84, 1.046), (-1.975, 1.040)], [(-1.70, .008), (-1.82, .018), (-1.96, .009)], .63, .06, foot=(.28, .335, -1.83, .055, .92), tip=.05); put(c, "SPOILER_R", k.part(k.F), "trim", mv); S.exhaust(c, -.345, mv(np.array([[0, -1.983, 0]]))[0, 1] + .10, .29)
    return build(overhang(dict(wheelbase=2.52, arch=.345, arch_x=.83, cabin=(-1.72, .98), cant=.05, crown=.030, dome=.10, screen=.21, rear=.15,
        deck=[(-2.2, .935), (-1.75, .945), (-1.2, .935), (0, .925), (.96, .915), (1.3, .872), (1.65, .800), (1.90, .722), (2.02, .672), (2.2, .59)], width=[(-2.1, .755), (-1.6, .788), (-1.0, .803), (.9, .803), (1.5, .795), (2.1, .755)], sill=[(-2.1, .33), (-1.6, .22), (-1.0, .185), (1.4, .185), (1.8, .19), (2.1, .20)],
        nose=[(.15, 2.00), (.24, 2.045), (.38, 2.075), (.53, 2.075), (.565, 2.040), (.62, 2.028), (.70, 1.990), (.80, 1.92), (1.0, 1.82)], tail=[(.2, -1.86), (.32, -1.920), (.42, -1.945), (.598, -1.945), (.623, -1.908), (.80, -1.900), (.95, -1.875), (1.2, -1.85)], side=[(.15, .070), (.22, .036), (.32, .013), (.50, .002), (.63, 0), (.73, .008), (.84, .026), (.93, .052), (1.1, .085)],
        roof=[(1.28, .73), (1.00, .915), (.26, 1.325), (-.05, 1.374), (-.45, 1.390), (-1.05, 1.366), (-1.30, 1.330), (-1.40, 1.290), (-1.79, .945), (-1.95, .80)], cab=[(.6, .80), (.90, .752), (1.08, .702), (1.34, .590), (1.5, .52)], taper=[(-1.9, .085), (-1.3, .035), (-.4, 0), (.4, 0), (1.0, .025)], corner=(.055, .055), bow=(.18, .12, 2.8), flare=(dict(out=.044, lip=.025, reach=.16, top=.83), dict(out=.044, lip=.025, reach=.17, top=.84)), shoulder=[(-2, .045), (1.2, .05), (2, .045)],
        belt=[(-1.6, .962), (-.5, .942), (.9, .925)], doors=(.93, -.40), sides=[(-.475, -1.40, .33, (.02, .02, .17, .05))], screen_=(.960, .285, .21), rear_=(-1.725, -1.395, -.15, .15), hood=[(-.02, .985), (.40, .955), (.62, .905), (.690, .87), (.690, 1.3), (.678, 1.72), (.650, 1.855), (.35, 1.935), (-.02, 1.950)], lid=[(-.02, -1.33), (.48, -1.31), (.56, -1.35), (.635, -1.72), (.650, -1.92)], lid_down=(.650, .618, .95, .452, .862), seam=.568, skirt=True, bands=((.12, .600, .010),), cap=(-1.56, .77),
        front=[("HEAD", [(.350, .588), (.668, .588), (.668, .696), (.372, .706)], "head", ((-.07, 0), (.08, 0))), ("TURN", (.674, None, .588, .694, 1.80)), ("GRILLE", [(-.3, .632), (.318, .632), (.332, .684), (-.3, .684)]), ("MOUTH", [(-.3, .285), (.44, .285), (.48, .410), (-.3, .410)])],
        tails=[("A", .46, None, .798, .850, -1.80), ("R", .46, None, .712, .798, -1.80), ("B", .60, None, .640, .712, -1.80), ("W", .46, .60, .640, .712)], lamp_lines=(.46, .640, .850, 7, -1.80), plate=(.640, .850, .446), plate_at=(-1.907, .74), bumpers=[(.12, .245, 1.60)], strips=[(.478, .530, 1.66), (.468, .500, -1.66)], mirror="paint", handles=(-.27,),
        works=dict(pins=((.50, 1.65),), tow=((.40, 1.98, 1), (-.40, -1.87, -1)), z_tow=.415, exhaust=(-.42, None, .29), vent=(.06, .15)), extra=extra, rim=SEVEN), 2.015, -1.983))


def renault():
    """Renault 11 Turbo (1987): hatchback with three doors and a round glass hatch, two square lamps on each side, grey bumpers."""
    def extra(c, mv, s): k = blade([(-1.74, 1.030), (-1.83, 1.046), (-1.935, 1.040)], [(-1.74, .008), (-1.79, .015), (-1.91, .008)], .56, .06, foot=(.44, .05, -1.79, .05, .90), tip=.04); put(c, "SPOILER_R", k.part(k.F), "trim", mv)
    return build(dict(walls=.0005, wheelbase=2.483, arch=.345, arch_x=.83, cabin=(-1.70, .94), cant=.045, crown=.024, dome=.085, screen=.17, rear=.26,
        deck=[(-2.2, .905), (-1.72, .925), (-1.2, .930), (0, .925), (.92, .915), (1.3, .880), (1.65, .822), (1.90, .764), (2.1, .70)], width=[(-2.1, .755), (-1.6, .785), (-1.0, .800), (.9, .800), (1.5, .792), (2.05, .760)], sill=[(-2.1, .33), (-1.6, .22), (-1.0, .185), (1.4, .185), (1.8, .19), (2.1, .20)],
        nose=[(.15, 1.98), (.24, 2.020), (.36, 2.042), (.545, 2.042), (.575, 1.995), (.62, 1.985), (.72, 1.962), (.80, 1.92), (1.0, 1.84)], tail=[(.2, -1.85), (.32, -1.910), (.42, -1.935), (.585, -1.935), (.61, -1.890), (.80, -1.875), (.92, -1.855), (1.2, -1.83)], side=[(.15, .065), (.22, .035), (.32, .012), (.50, .002), (.62, 0), (.74, .008), (.85, .024), (.93, .048), (1.1, .08)],
        roof=[(1.25, .73), (.96, .915), (.28, 1.310), (-.02, 1.352), (-.45, 1.366), (-1.02, 1.350), (-1.26, 1.318), (-1.38, 1.275), (-1.735, .925), (-1.86, .72)], cab=[(.6, .80), (.90, .752), (1.08, .708), (1.32, .606), (1.5, .53)], taper=[(-1.9, .080), (-1.2, .022), (-.4, 0), (.4, 0), (1.0, .02)], corner=(.045, .045), bow=(.12, .09, 3.0), flare=(dict(out=.046, lip=.03, reach=.14, top=.82), dict(out=.046, lip=.03, reach=.14, top=.82)), shoulder=[(-2, .04), (1.2, .045), (2, .04)],
        belt=[(-1.6, .955), (-.5, .940), (.9, .925)], doors=(.90, -.40), sides=[(-.475, -1.24, .12, (.02, .02, .05, .05))], screen_=(.925, .305, .17), rear_=(-1.660, -1.365, -.22, .1), hood=[(-.02, .950), (.40, .930), (.62, .892), (.690, .86), (.690, 1.3), (.680, 1.74), (.655, 1.855), (.35, 1.912), (-.02, 1.922)], lid=[(-.02, -1.285), (.42, -1.28), (.54, -1.29), (.610, -1.62), (.640, -1.90)], lid_down=(.640, .625, .92), cap=(-1.54, .77),
        front=[("HEAD", [(.490, .600), (.688, .600), (.688, .712), (.490, .712)]), ("HEAD", [(.345, .600), (.482, .600), (.482, .712), (.372, .712)], "aux"), ("TURN", (.694, None, .600, .710, 1.80)), ("GRILLE", [(-.3, .603), (.330, .603), (.338, .650), (-.3, .650)]), ("FOG", [(.40, .335), (.52, .335), (.52, .388), (.40, .388)]), ("MOUTH", [(-.3, .325), (.372, .325), (.372, .398), (-.3, .398)]), ("MOUTH", [(.548, .335), (.70, .335), (.70, .388), (.548, .388)])], ribs=("GRILLE", .326, .606, .648, 2, "trim", .006), seam=.560, strips=[(.512, .526, 1.60), (.512, .526, -1.60)],
        tails=[("A", .60, None, .775, .835, -1.80), ("R", .60, None, .650, .775, -1.80), ("B", .48, .60, .650, .835), ("W", .41, .48, .650, .835)], plate=(.665, .805, .39), plate_at=(-1.884, .735), mirror="paint", handles=(-.27,),
        works=dict(pins=((.50, 1.66),), tow=((.40, 1.99, 1), (-.40, -1.85, -1)), exhaust=(-.42, None, .29), vent=None), extra=extra, rim=SEVEN))


def nissan():
    """Nissan 200SX (S12, 1988): wedge with a hatch, lamps that rise out of the nose, slot grille, thick bumpers."""
    def extra(c, mv, s): S.popups(c, 1.905, .752, .55, .25, .112); k = blade([(-2.08, .985), (-2.19, .998), (-2.305, .994)], [(-2.08, .009), (-2.17, .015), (-2.30, .008)], .66, .06, foot=(.50, .020, -2.19, .070, .87), tip=.04); put(c, "SPOILER_R", k.part(k.F), "paint", mv)
    return build(overhang(dict(wheelbase=2.425, arch=.345, arch_x=.832, cabin=(-1.85, .82), cant=.045, crown=.026, dome=.10, screen=.20, rear=.13,
        deck=[(-2.4, .905), (-2.0, .925), (-1.2, .930), (0, .918), (.80, .900), (1.2, .855), (1.6, .800), (1.90, .745), (2.05, .714), (2.2, .67)], width=[(-2.4, .760), (-1.9, .795), (-1.2, .810), (.9, .810), (1.5, .800), (2.1, .765)], sill=[(-2.4, .34), (-1.75, .22), (-1.1, .185), (1.4, .185), (1.8, .19), (2.2, .21)],
        nose=[(.15, 2.03), (.24, 2.080), (.36, 2.105), (.545, 2.105), (.585, 2.078), (.64, 2.068), (.70, 2.050), (.80, 2.01)], tail=[(.2, -2.20), (.32, -2.270), (.42, -2.300), (.615, -2.300), (.640, -2.258), (.80, -2.245), (.93, -2.220), (1.2, -2.18)], side=[(.15, .070), (.22, .037), (.32, .013), (.50, .002), (.62, 0), (.72, .008), (.83, .026), (.92, .050), (1.1, .085)],
        roof=[(1.12, .72), (.84, .900), (.16, 1.262), (-.15, 1.306), (-.55, 1.312), (-1.05, 1.268), (-1.22, 1.232), (-1.98, .925), (-2.4, .76)], cab=[(.6, .81), (.90, .757), (1.06, .706), (1.27, .588), (1.4, .51)], taper=[(-2.2, .10), (-1.5, .045), (-.5, .004), (.2, 0), (.9, .02)], corner=(.034, .045), bow=(.16, .10, 2.9), flare=(dict(out=.040, lip=.03, reach=.15, top=.83), dict(out=.042, lip=.03, reach=.16, top=.84)), shoulder=[(-2.3, .045), (1.2, .045), (1.8, .04), (2.05, .022), (2.3, .02)],
        belt=[(-1.6, .950), (-.5, .935), (.8, .920)], doors=(.78, -.52), sides=[(-.595, -1.46, .30, (.02, .02, .05, .06))], margin=.022, screen_=(.800, .195, .20), rear_=(-1.90, -1.21, -.13), hood=[(-.02, .825), (.40, .800), (.62, .760), (.690, .73), (.690, 1.3), (.680, 1.75), (.655, 1.915), (.35, 1.985), (-.02, 2.000)], lid=[(.645, -1.90), (.650, -1.95), (.655, -2.28)], lid_top=[(-.02, -1.12), (.40, -1.12), (.72, -1.10)], lid_down=(.655, .635, .92), skirt=True, seam=.574, bands=((.12, .618, .010),), cap=(-1.60, .76),
        front=[("GRILLE", [(-.3, .612), (.588, .612), (.588, .684), (-.3, .684)]), ("PARK", (.597, None, .614, .682, 1.86)), ("IND", (.45, .63, .478, .536)), ("MOUTH", [(-.3, .285), (.46, .285), (.50, .400), (-.3, .400)])], ribs=("GRILLE", .584, .614, .684, 3, "trim", .010),
        tails=[("A", .655, None, .655, .840, -2.08), ("R", .43, .655, .765, .840), ("B", .43, .655, .710, .765), ("W", .43, .655, .655, .710)], plate=(.655, .840, .418), lid_line=.856, plate_at=(-2.254, .745), posts=[], strips=[(.472, .542, 1.62), (.480, .520, -1.66)], mirror="trim", handles=(-.38,), dash=.94,
        works=dict(pins=((.50, 1.62),), tow=((.40, 2.01, 1), (-.40, -2.275, -1)), z_tow=.425, exhaust=(-.42, None, .29), vent=(.02, .15)), extra=extra, rim=EIGHT), 2.13, -2.33))


def subaru():
    """Subaru RX Turbo (Leone, 1987): plain saloon with four doors, square lamps, scoop on the bonnet, thin rear pillars."""
    return build(dict(wheelbase=2.465, arch=.345, arch_x=.83, cabin=(-1.50, .92), cant=.045, crown=.024, dome=.085, screen=.17, rear=.14,
        deck=[(-2.4, .925), (-2.1, .945), (-1.5, .955), (-1.0, .940), (0, .925), (.90, .912), (1.3, .872), (1.7, .812), (1.95, .764), (2.15, .71)], width=[(-2.4, .755), (-1.9, .788), (-1.0, .800), (.9, .800), (1.5, .792), (2.1, .758)], sill=[(-2.4, .34), (-1.75, .23), (-1.1, .185), (1.4, .185), (1.8, .19), (2.2, .20)],
        nose=[(.15, 2.01), (.24, 2.055), (.36, 2.080), (.535, 2.080), (.565, 2.035), (.62, 2.028), (.74, 2.005), (.80, 1.97), (1.0, 1.88)], tail=[(.2, -2.18), (.32, -2.245), (.42, -2.275), (.58, -2.275), (.605, -2.232), (.80, -2.215), (.93, -2.190), (1.2, -2.15)], side=[(.15, .065), (.22, .035), (.32, .012), (.50, .002), (.62, 0), (.74, .008), (.85, .024), (.93, .048), (1.1, .08)],
        roof=[(1.22, .72), (.94, .912), (.28, 1.302), (-.02, 1.346), (-.45, 1.360), (-.95, 1.346), (-1.12, 1.318), (-1.22, 1.275), (-1.66, .955), (-1.95, .74)], cab=[(.6, .80), (.90, .752), (1.08, .706), (1.32, .600), (1.5, .52)], taper=[(-1.9, .085), (-1.2, .025), (-.4, 0), (.4, 0), (1.0, .02)], corner=(.040, .045), bow=(.11, .08, 3.0), flare=(dict(out=.046, lip=.03, reach=.14, top=.82), dict(out=.046, lip=.03, reach=.14, top=.83)), shoulder=[(-2.3, .04), (1.2, .045), (2, .04)],
        belt=[(-1.6, .965), (-.5, .942), (.9, .925)], doors=(.90, -.20, -1.02), sides=[(-.275, -1.13, .10, (.02, .02, .04, .04))], posts=[(-.176, -.264)], screen_=(.905, .305, .17), rear_=(-1.585, -1.215, -.14, .1), hood=[(-.02, .930), (.40, .910), (.62, .872), (.690, .84), (.690, 1.3), (.680, 1.78), (.655, 1.895), (.35, 1.955), (-.02, 1.965)], lid=[(-.02, -1.655), (.45, -1.635), (.62, -1.60), (.655, -1.85), (.655, -2.25)], lid_down=(.655, .635, .935), seam=.572, cap=(-1.72, .76),
        front=[("HEAD", [(.335, .600), (.664, .600), (.664, .716), (.335, .716)], "head", ((-.07, 0), (.08, 0))), ("TURN", (.670, None, .600, .716, 1.83)), ("GRILLE", [(-.3, .600), (.327, .600), (.327, .716), (-.3, .716)]), ("IND", (.48, .63, .462, .508)), ("MOUTH", [(-.3, .290), (.46, .290), (.48, .400), (-.3, .400)])], ribs=("GRILLE", .322, .602, .714, 4, "paint", .002),
        tails=[("A", .60, None, .775, .840, -2.10), ("R", .60, None, .660, .775, -2.10), ("B", .46, .60, .660, .840), ("W", .40, .46, .660, .840)], plate=(.670, .810, .38), plate_at=(-2.226, .74), bumpers=[(.440, .545, 1.62), (.450, .580, -1.66)], mirror="trim", handles=(-.07, -.88),
        works=dict(pins=((.50, 1.70),), tow=((.40, 2.02, 1), (-.40, -2.18, -1)), exhaust=(-.42, None, .29), vent=(1.32, .18)), rim=EIGHT))


def xr4x4():
    """Ford Sierra XR4x4 (1987): the same shell with five doors, four lamps in the nose, grey bumpers and a low spoiler over the lid."""
    def extra(c, mv, s): k = blade([(-1.86, 1.075), (-1.98, 1.092), (-2.10, 1.086)], [(-1.86, .008), (-1.96, .016), (-2.09, .009)], .60, .07, foot=(.46, .06, -1.96, .06, .93), tip=.05); put(c, "SPOILER_R", k.part(k.F), "trim", mv)
    d = sierra_lines(); return build(dict(d, belt=[(-2, .962), (-1.4, .955), (0, .938), (1, .930)], doors=(.86, -.24, -1.10), sides=[(-.315, -1.14, .06, (.02, .02, .03, .03)), (-1.20, -1.555, .30, (.02, .02, .05, .05), .014)], posts=[(-.216, -.304)], screen_=(.835, .118, .20), rear_=(-1.885, -1.255, -.16), hood=[(-.02, .885), (.35, .870), (.60, .830), (.685, .800), (.690, 1.2), (.678, 1.6), (.655, 1.84), (.60, 1.930), (.35, 1.980), (-.02, 1.992)], lid=[(.645, -1.88), (.655, -1.93), (.665, -2.30)], lid_top=[(-.02, -1.165), (.40, -1.165), (.74, -1.145)], lid_down=(.665, .598, .97), cap=(-1.70, .76),
        front=[("HEAD", [(.375, .596), (.650, .592), (.650, .696), (.480, .704), (.415, .684)], "head", ((-.06, 0), (.07, 0))), ("IND", (.656, None, .592, .694, 1.82)), ("MOUTH", [(-.3, .578), (.350, .578), (.350, .600), (-.3, .600)]), ("MOUTH", [(-.3, .275), (.40, .275), (.44, .400), (-.3, .400)]), ("PARK", (.53, .70, .335, .395))],
        tails=[("A", .62, None, .800, .848, -2.06), ("R", .62, None, .672, .800, -2.06), ("B", .50, .62, .672, .848), ("W", .425, .50, .672, .848)], plate=(.672, .800, .395), plate_at=(-2.262, .737), strips=[(.468, .540, 1.74), (.490, .560, -1.74)], mirror="paint", handles=(-.11, -.96),
        works=dict(pins=((.52, 1.72),), tow=((.40, 2.02, 1), (-.40, -2.21, -1)), exhaust=(-.42, None, .30)), extra=extra, rim=SEVEN))


CARS = dict(sierra=sierra, xr4x4=xr4x4, golf=golf, celica=celica, mazda=mazda, supra=supra, kadett=kadett, renault=renault, nissan=nissan, subaru=subaru)
