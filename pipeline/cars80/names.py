"""Names of the makers in letters of their own, drawn as strokes of even width: a font would give every maker the same hand. A glyph is a list of strokes (points, radius of the corners, closed) and the room it takes; heights are in units of a small letter (quattro, mazda) or a capital (the rest). Drawn from memory, not after a photo."""
import math
import numpy as np

BOX = lambda w, r: ([(0, 0), (w, 0), (w, 1), (0, 1)], r, True)


def low(w, r):
    """Small letters: bowls are boxes with round corners, stems run past them."""
    return dict(q=([BOX(w, r), ([(w, 1), (w, -.42)], 0, False)], w), a=([BOX(w, r), ([(w, 1), (w, 0)], 0, False)], w), d=([BOX(w, r), ([(w, 1.42), (w, 0)], 0, False)], w), o=([BOX(w, r)], w), u=([([(0, 1), (0, 0), (w, 0), (w, 1)], r, False)], w),
                t=([([(.22, 1.36), (.22, 0), (.62, 0)], r * .8, False), ([(0, 1), (.62, 1)], 0, False)], .62), r=([([(0, 0), (0, 1), (.62, 1)], r, False)], .60), m=([([(0, 0), (0, 1), (1.7 * w, 1), (1.7 * w, 0)], r, False), ([(.85 * w, 1), (.85 * w, 0)], 0, False)], 1.7 * w), z=([([(0, 1), (w, 1), (0, 0), (w, 0)], .05, False)], w))


def high(w, r):
    """Capitals."""
    return dict(S=([([(w, 1), (0, 1), (0, .5), (w, .5), (w, 0), (0, 0)], min(r, .24), False)], w), U=([([(0, 1), (0, 0), (w, 0), (w, 1)], r, False)], w), O=([BOX(w, r)], w), N=([([(0, 0), (0, 1), (w, 0), (w, 1)], 0, False)], w), I=([([(0, 0), (0, 1)], 0, False)], 0), L=([([(0, 1), (0, 0), (w * .85, 0)], 0, False)], w * .85), T=([([(0, 1), (w, 1)], 0, False), ([(w / 2, 1), (w / 2, 0)], 0, False)], w),
                E=([([(w * .9, 1), (0, 1), (0, 0), (w * .9, 0)], 0, False), ([(0, .5), (w * .8, .5)], 0, False)], w * .9), P=([([(0, 0), (0, 1), (w, 1), (w, .42), (0, .42)], (0, 0, min(r, .26), min(r, .26), 0), False)], w), B=([([(0, 0), (0, 1), (w * .94, 1), (w * .94, .52), (0, .52)], (0, 0, min(r, .2), min(r, .2), 0), False), ([(0, .52), (w, .52), (w, 0), (0, 0)], (0, min(r, .2), min(r, .2), 0), False)], w), R=([([(0, 0), (0, 1), (w, 1), (w, .45), (0, .45)], (0, 0, min(r, .24), min(r, .24), 0), False), ([(w * .58, .37), (w, 0)], 0, False)], w),
                Y=([([(0, 1), (w / 2, .46), (w, 1)], 0, False), ([(w / 2, .46), (w / 2, 0)], 0, False)], w), A=([([(0, 0), (w / 2, 1), (w, 0)], 0, False), ([(w * .17, .28), (w * .83, .28)], 0, False)], w))


ROUND_A = lambda w, r: ([([(0, 0), (0, 1), (w, 1), (w, 0)], r, False), ([(0, .40), (w, .40)], 0, False)], w)             # A with a round head

# name: (glyphs, width of a stroke, room between letters, slant)
NAMES = dict(
    quattro=(low(1.0, .30), .21, .34, .16), mazda=(low(1.0, .40), .25, .36, 0),
    SUBARU=({**high(1.0, .34), "A": ROUND_A(1.0, .34)}, .22, .38, 0), NISSAN=(high(.90, .22), .27, .42, 0), TOYOTA=(high(.98, .42), .235, .32, 0),
    RENAULT=(high(.82, .30), .19, .36, 0), OPEL=(high(1.0, .34), .24, .40, 0))


def bend(P, r, closed, n=7):
    """Rounds the corners of a line: one radius, or one for every point."""
    out = []; m = len(P); R = r if isinstance(r, tuple) else (r,) * m
    for i, p in enumerate(P):
        r = R[i]
        p = np.array(p, float)
        if r <= 0 or not closed and i in (0, m - 1): out.append(p); continue
        a, b = np.array(P[i - 1], float) - p, np.array(P[(i + 1) % m], float) - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; half = math.acos(np.clip(a @ b, -1, 1)) / 2; d = min(r / math.tan(half), la * .5, lb * .5); q = d * math.tan(half); c = p + (a + b) / np.linalg.norm(a + b) * q / math.sin(half)
        u, v = p + a * d - c, p + b * d - c; t = math.acos(np.clip(u @ v / q / q, -1, 1))
        out += [c + (u * math.sin((1 - k) * t) + v * math.sin(k * t)) / math.sin(t) for k in np.linspace(0, 1, n)] if t > .05 else [p]
    return [p for i, p in enumerate(out) if i == 0 or np.linalg.norm(p - out[i - 1]) > 1e-4]


def strokes(name):
    """Middle lines of a name with their mitres → [(points, sideways, closed)], half a stroke wide, first letter at 0."""
    G, w, gap, slant = NAMES[name]; x = w / 2; out = []
    for ch in name:
        lines, room = G[ch]
        for P, r, closed in lines:
            q = np.array(bend(P, r, closed)); n = len(q)
            q[:, 1] = w / 2 + q[:, 1] * (1 - w)
            d = np.array([q[(i + 1) % n] - q[i] for i in range(n)]); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; side = []
            for i in range(n):
                a = d[i - 1] if closed or i else d[0]; b = d[i] if closed or i < n - 1 else d[n - 2]; m = np.array([-(a + b)[1], (a + b)[0]]); m /= np.linalg.norm(m); side.append(m * w / 2 / max(.42, m @ np.array([-b[1], b[0]])))
            side = np.array(side)
            if not closed:                                                  # free ends: half a stroke longer, so that they close with the line they meet; leaning ones longer still, the caller cuts capitals at 0 and 1
                lean = lambda v: w * (.5 if min(abs(v)) < .02 else 1.2); q[0] -= d[0] * lean(d[0]); q[-1] += d[n - 2] * lean(d[n - 2])
            q = q + [x, 0]; q[:, 0] += slant * q[:, 1]; side = side + np.c_[slant * side[:, 1], np.zeros(n)]; out.append((q, side, closed))
        x += room + gap + w
    return out, x - gap - w / 2
