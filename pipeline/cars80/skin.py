"""One smooth skin for a car of which no free model exists. The car is written down as in a drawing: outline from the side, from above and across; the outside is where these meet, with round edges (a distance field), so that light runs over it as over pressed sheet.
Windows, joints and lamps are then cut out of that skin along exact lines: a pane or a lens is a piece of the skin itself and always lies flush.

Metres of the real road car: X right, Y forward from the middle between the axles, Z up from the road. Everything is made for the right half and mirrored."""
import math
import bpy, bmesh, numpy as np
import shape as S

SNAP = 6e-4          # a point this near to a cut counts as lying on it: otherwise the cut leaves triangles a metre long and a hair wide, which draw dotted lines over the doors


def curve(nodes, soft=.03):
    """Line through nodes with round corners; soft = how far the rounding reaches."""
    a, v = np.array(sorted(nodes), float).T; g = np.arange(a[0] - .5, a[-1] + .5, .004); y = np.interp(g, a, v)
    if soft:
        n = int(3 * soft / .004); k = np.exp(-.5 * (np.arange(-n, n + 1) * .004 / soft) ** 2); k /= k.sum()
        e = np.r_[y[0] + (v[1] - v[0]) / (a[1] - a[0]) * (np.arange(-n, 0) * .004) * 0, y, np.full(n, y[-1])]; e[:n] = y[0]; y = np.convolve(e, k, "valid")
    return lambda q: np.interp(q, g, y)


def rmax(a, b, r):
    """Both have to hold; the edge between them is an arc of radius r."""
    r = np.maximum(r, 1e-4); return np.minimum(np.maximum(a, b), -r) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0))
def rmin(a, b, r): return -rmax(-a, -b, r)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Skin:
    def __init__(self, field, lo, hi, h=.016, keep=11500):
        """field(x, y, z) < 0 inside. Skin of the half x >= 0, its triangles as arrays: self.V, self.F."""
        self.f = field; self.V, self.F = self.net(lo, hi, h); self.V[self.V[:, 0] < h * .4, 0] = 0; self.clean(); self.V, self.F = self.thin(keep); self.V = self.on(self.V); self.V[np.abs(self.V[:, 0]) < .004, 0] = 0; self.clean(); self.tag = np.zeros(len(self.F), int); self.names = [None]

    def grad(self, p, e=5e-4):
        q = [self.f(*(p + s * e * np.eye(3)[i]).T) for i in range(3) for s in (1, -1)]; return np.stack([(q[2 * i] - q[2 * i + 1]) / (2 * e) for i in range(3)], 1)
    def normal(self, p):
        g = self.grad(p); g[p[:, 0] < 1e-5, 0] = 0; return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    def on(self, p, axis=None):
        """Points moved onto the skin, straight or along one axis only."""
        p = p.copy()
        for _ in range(6):
            d = self.f(*p.T)[:, None]; g = self.grad(p)
            if axis is None: m = -d * g / np.maximum((g ** 2).sum(1, keepdims=True), 1e-6)
            else: m = np.zeros_like(p); k = g[:, axis]; m[:, axis] = -d[:, 0] / np.where(np.abs(k) < .15, np.copysign(.15, k), k)
            p += np.clip(m, -.02, .02)
        return p

    def net(self, lo, hi, h):
        """Surface nets: one point for each cell the skin runs through."""
        g = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; X, Y, Z = np.meshgrid(*g, indexing="ij"); D = self.f(X.ravel(), Y.ravel(), Z.ravel()).reshape(X.shape); I = D < 0
        n = np.array(D.shape) - 1; c = sum(I[a:a + n[0], b:b + n[1], d:d + n[2]].astype(int) for a in (0, 1) for b in (0, 1) for d in (0, 1)); cell = (c > 0) & (c < 8); idx = np.full(cell.shape, -1); idx[cell] = np.arange(cell.sum())
        P = np.zeros((cell.sum(), 3)); W = np.zeros(cell.sum()); at = np.argwhere(cell)
        for ax in range(3):
            for u in (0, 1):
                for v in (0, 1):
                    o = [0, 0, 0]; b, d = [i for i in range(3) if i != ax]; o[b], o[d] = u, v; p = at + o; q = p.copy(); q[:, ax] += 1; a0, a1 = D[tuple(p.T)], D[tuple(q.T)]; m = (a0 < 0) != (a1 < 0); t = np.where(m, a0 / np.where(m, a0 - a1, 1), 0); r = p.astype(float); r[:, ax] += t; P[m] += r[m]; W[m] += 1
        P = P / W[:, None] * h + np.array(lo); F = []
        for ax in range(3):
            b, d = [(1, 2), (2, 0), (0, 1)][ax]; s = [slice(None)] * 3; s[ax] = slice(0, -1); e = [slice(None)] * 3; e[ax] = slice(1, None); q = np.argwhere(I[tuple(s)] != I[tuple(e)]); q = q[(q[:, b] > 0) & (q[:, d] > 0) & (q[:, b] < n[b]) & (q[:, d] < n[d])]; inside = I[tuple(q.T)]
            def cellat(i, j): r = q.copy(); r[:, b] -= i; r[:, d] -= j; return idx[tuple(r.T)]
            Q = np.stack([cellat(1, 1), cellat(0, 1), cellat(0, 0), cellat(1, 0)], 1); Q[~inside] = Q[~inside][:, ::-1]; F += [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
        F = np.concatenate(F); return self.on(P), F[(F >= 0).all(1)]

    def clean(self):
        """Triangles that have become a line are left out."""
        a, b, c = (self.V[self.F[:, i]] for i in range(3)); self.F = self.F[(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9) & ~((a[:, 0] == 0) & (b[:, 0] == 0) & (c[:, 0] == 0))]

    def thin(self, keep):
        me = bpy.data.meshes.new("t"); me.from_pydata(self.V.tolist(), [], self.F.tolist()); ob = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new("d", "DECIMATE"); m.ratio = min(1, keep / len(self.F)); m.use_collapse_triangulate = True; S.apply(ob); me = ob.data
        V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); me.calc_loop_triangles(); F = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", F); bpy.data.objects.remove(ob); return V.reshape(-1, 3), F.reshape(-1, 3)

    # ---- cutting
    def view(self, axis):
        """The two coordinates a cut is drawn in, seen along the axis, and which triangles look that way."""
        ax = "xyz".index(axis[-1]); u, v = [(1, 2), (0, 2), (0, 1)][ax]; s = -1 if axis[0] == "-" else 1; n = np.cross(self.V[self.F[:, 1]] - self.V[self.F[:, 0]], self.V[self.F[:, 2]] - self.V[self.F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); return ax, u, v, n[:, ax] * s

    def split(self, axis, a, b, look=.3, only=None):
        """Edges along the line a-b in that view."""
        ax, u, v, n = self.view(axis); a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.hypot(*d)
        if L < 1e-7: return
        d /= L; P = self.V[:, [u, v]] - a; s = P[:, 0] * d[1] - P[:, 1] * d[0]; t = P @ d; s = np.where(np.abs(s) < SNAP, 0, s); T = self.F; k = n > look; k &= (t[T].max(1) > -.001) & (t[T].min(1) < L + .001); g = np.sign(s[T]); k &= (g.min(1) < 0) & (g.max(1) > 0)
        if only is not None: k &= only(self.V[T].mean(1))
        k = np.flatnonzero(k)
        if not len(k): return
        T = T[k]; g = g[k]; new, tags = [], []; E = {}; pts = []
        def cutp(i, j):
            q = (min(i, j), max(i, j))
            if q not in E: w = s[q[0]] / (s[q[0]] - s[q[1]]); E[q] = len(self.V) + len(pts); pts.append(self.V[q[0]] * (1 - w) + self.V[q[1]] * w)
            return E[q]
        done = {}
        for r, (f, c) in enumerate(zip(T, g)):
            if (c == 0).any(): i = int(np.flatnonzero(c == 0)[0]); A, B, C = f[i], f[(i + 1) % 3], f[(i + 2) % 3]; m = cutp(B, C); out = [(A, B, m), (A, m, C)]
            else: i = int(np.flatnonzero(c == (1 if (c > 0).sum() == 1 else -1))[0]); A, B, C = f[i], f[(i + 1) % 3], f[(i + 2) % 3]; m, o = cutp(A, B), cutp(A, C); out = [(A, m, o), (m, B, C), (m, C, o)]
            new += out; tags += [self.tag[k[r]]] * len(out)
        # neighbours that were not cut themselves get the new point too, or a crack would open
        keep = np.ones(len(self.F), bool); keep[k] = False; F = self.F[keep]; G = self.tag[keep]; have = {q for q in E}; vs = np.zeros(len(self.V) + len(pts), bool); vs[[i for q in have for i in q]] = True; near = np.flatnonzero(vs[F].sum(1) >= 2); drop = []
        for r in near:
            f = [int(i) for i in F[r]]; poly = []; hit = False
            for i in range(3):
                q = (min(f[i], f[(i + 1) % 3]), max(f[i], f[(i + 1) % 3])); poly.append(f[i])
                if q in E: poly.append(E[q]); hit = True
            if hit: drop.append(r); j = next(i for i, w in enumerate(poly) if w >= len(self.V)); poly = poly[j:] + poly[:j]; o = [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]; new += o; tags += [G[r]] * len(o)
        K = np.ones(len(F), bool); K[drop] = False; p = np.array(pts); q = self.on(p, ax); far = np.linalg.norm(q - p, axis=1) > .02; q[far] = p[far]; self.V = np.concatenate([self.V, q]); self.F = np.concatenate([F[K], np.array(new)]); self.tag = np.concatenate([G[K], np.array(tags, int)])

    def region(self, name, axis, poly, look=.3, where=None, over=False, mark=None, only=None):
        """Marks what lies inside of a closed line as `name`."""
        poly = [tuple(p) for p in poly]
        for a, b in zip(poly, poly[1:] + poly[:1]): self.split(axis, a, b, look, where)
        ax, u, v, n = self.view(axis); m = self.V[self.F].mean(1); k = inside(poly, m[:, [u, v]]) & (n > look)
        for q in (where, mark):
            if q: k &= q(m)
        if only: k &= np.isin(self.tag, only)
        elif not over: k &= self.tag == 0
        self.names.append(name); self.tag[k] = len(self.names) - 1

    def joint(self, axis, line, wide=.006, name="GAP", look=.3, closed=False, where=None):
        """Gap between two sheets along a line."""
        p = [np.array(q, float) for q in line]; n = len(p); L, R = [], []
        for i in range(n):
            a = p[i - 1] if i or closed else p[i] * 2 - p[i + 1]; b = p[(i + 1) % n] if i < n - 1 or closed else p[i] * 2 - p[i - 1]; d, e = p[i] - a, b - p[i]; d, e = d / np.hypot(*d), e / np.hypot(*e); m = d + e; m /= max(np.hypot(*m), 1e-6); o = np.array([-m[1], m[0]]) * wide / 2 / max(m @ d, .5); L.append(p[i] + o); R.append(p[i] - o)
        for i in range(n if closed else n - 1): j = (i + 1) % n; self.region(name, axis, [L[i], L[j], R[j], R[i]], look, where)

    # ---- what comes out
    def take(self, name):
        """Triangles of that name (None = what is left of the body), and their outer edges."""
        k = np.isin(self.tag, [i for i, q in enumerate(self.names) if q == name]); return self.F[k]

    def lighter(self, F, keep):
        """The same piece with fewer triangles: what the cuts have left as splinters is merged again."""
        i, G = np.unique(F, return_inverse=True); G = flip_needles(self.V[i], weld(self.V[i], G.reshape(-1, 3))); j, G = np.unique(G, return_inverse=True); i = i[j]; G = G.reshape(-1, 3); me = bpy.data.meshes.new("t"); me.from_pydata(self.V[i].tolist(), [], G.reshape(-1, 3).tolist()); ob = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(ob); e = np.concatenate([G.reshape(-1, 3)[:, [0, 1]], G.reshape(-1, 3)[:, [1, 2]], G.reshape(-1, 3)[:, [2, 0]]]); h, k = np.unique(np.sort(e, 1), axis=0, return_counts=True); rim = np.zeros(len(i), bool); rim[h[k == 1].ravel()] = True; g = ob.vertex_groups.new(name="g"); g.add(np.flatnonzero(~rim).tolist(), 1, "REPLACE")
        m = ob.modifiers.new("d", "DECIMATE"); m.vertex_group = "g"; m.ratio = keep; m.use_collapse_triangulate = True; S.apply(ob); me = ob.data
        V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); me.calc_loop_triangles(); G = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", G); bpy.data.objects.remove(ob); W = self.on(V); far = np.linalg.norm(W - V, axis=1) > .01; W[far] = V[far]; W[V[:, 0] < 1e-4, 0] = 0
        G = flip_needles(W, weld(W, G.reshape(-1, 3))); n = len(self.V); self.V = np.concatenate([self.V, W]); return G + n

    def part(self, F, sink=0.0, wall=0.0, flip=False, mirror=True, keep=1.0, but=None):
        """→ points, triangles, normals of these triangles, sunk by `sink` m, with walls of `wall` m going inward from their edges (for sunk pieces wall is negative: they go outward and end that far under the skin). No walls where a triangle of `but` lies on the other side: it has its own."""
        if keep < 1: F = self.lighter(F, keep)
        i, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); V = self.V[i]; N = self.normal(V); P = V - N * (sink(N) if callable(sink) else sink); C = F.copy(); Q, M = [P[C].reshape(-1, 3)], [N[C].reshape(-1, 3)]
        if wall:
            e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); s = {(a, b) for a, b in e.tolist()}; e = np.array([(a, b) for a, b in s if (b, a) not in s and not (V[a, 0] < 1e-4 and V[b, 0] < 1e-4)])
            if but is not None and len(e): n = len(self.V); own = np.unique(np.sort(np.concatenate([but[:, [0, 1]], but[:, [1, 2]], but[:, [2, 0]]]), 1) @ [n, 1]); e = e[~np.isin(np.sort(i[e], 1) @ [n, 1], own)]
            if len(e):
                a, b = V[e[:, 0]], V[e[:, 1]]; na, nb = N[e[:, 0]], N[e[:, 1]]; top, low = (0, wall) if wall > 0 else (sink, -wall)
                a0, b0, a1, b1 = a - na * top, b - nb * top, a - na * low, b - nb * low; t = np.stack([b0, a0, a1, b0, a1, b1], 1) if wall > 0 else np.stack([b0, a0, a1, b0, a1, b1], 1); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9); Q.append(t.reshape(-1, 3)); M.append(np.repeat(w, 6, 0))
        Q, M = np.concatenate(Q), np.concatenate(M)
        if flip: Q = Q.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); M = -M.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        if mirror: q = Q.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3) * [-1, 1, 1]; m = M.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3) * [-1, 1, 1]; Q, M = np.concatenate([Q, q]), np.concatenate([M, m])
        return Q, M


def weld(V, F, near=.0016):
    """Points that lie on top of each other become one; an edge is taken away only when that leaves every other edge with its two neighbours."""
    for _ in range(24):
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); q, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); rim = np.zeros(len(V), bool); rim[q[c == 1].ravel()] = True; L = np.linalg.norm(V[q[:, 0]] - V[q[:, 1]], axis=1); short = q[L < near]; ringed = {}
        for a, b in q[np.isin(q, short).any(1)]: ringed.setdefault(a, set()).add(b); ringed.setdefault(b, set()).add(a)
        to = np.arange(len(V)); busy = set(); twice = {tuple(k): n for k, n in zip(q[L < near].tolist(), c[L < near])}
        for a, b in short[np.argsort(L[L < near])].tolist():
            if rim[a] and rim[b] and twice[a, b] == 2: continue
            around = ringed[a] | ringed[b]
            if around & busy or len(ringed[a] & ringed[b]) != twice[a, b]: continue
            if rim[a]: a, b = b, a
            to[a] = b; busy |= around
        if (to == np.arange(len(V))).all(): break
        F = to[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    return F


def flip_needles(V, F, thin=.0012, passes=6):
    """A triangle a metre long and a hair wide lies on no texel of its own and draws a dotted line over the door. Its long edge is turned over to the neighbour, whose shape it takes without a change of the surface."""
    F = [list(map(int, f)) for f in F]; high = lambda f: float(np.linalg.norm(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])) / max(max(np.linalg.norm(V[f[i]] - V[f[i - 1]]) for i in range(3)), 1e-12))
    H = np.array([high(f) for f in F])
    for _ in range(passes):
        own = {}; turned = 0
        for i, f in enumerate(F):
            for k in range(3): own[f[k], f[(k + 1) % 3]] = i
        fresh = set()
        for i in np.argsort(H):
            if H[i] > thin: break
            if i in fresh: continue
            f = F[i]; k = max(range(3), key=lambda k: np.linalg.norm(V[f[k]] - V[f[(k + 1) % 3]])); a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; j = own.get((b, a))
            if j is None or j in fresh: continue
            d = next(v for v in F[j] if v not in (a, b))
            if (c, d) in own or (d, c) in own or d == c: continue
            p, q = [a, d, c], [d, b, c]; hp, hq = high(p), high(q)
            if min(hp, hq) <= min(H[i], H[j]) * 1.01: continue
            n = np.cross(V[b] - V[d], V[a] - V[d])          # the neighbour is the wider one, its side of the sheet counts
            if min(np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ n for g in (p, q)) <= 0: continue
            F[i], F[j], H[i], H[j] = p, q, hp, hq; fresh |= {i, j}; turned += 1
            for g, m in ((p, i), (q, j)):
                for k in range(3): own[g[k], g[(k + 1) % 3]] = m
            own.pop((a, b), None); own.pop((b, a), None)
        if not turned: break
    return np.array(F)


def inside(poly, p):
    p = np.asarray(p); r = np.zeros(len(p), bool)
    for (a, b), (c, d) in zip(poly, list(poly[1:]) + [poly[0]]):
        k = (b > p[:, 1]) != (d > p[:, 1])
        if b != d: r ^= k & (p[:, 0] < (c - a) * (p[:, 1] - b) / (d - b) + a)
    return r


BENDS = (-.72, -.40, .40, .72)          # where moved() in field.py begins and ends to stretch the car to its wheelbase


def slice_y(Q, M, at):
    """Triangles cut along the plane y = at. The game stretches the car between two such planes, each point by itself: on a triangle that reaches over one of them the paint slid, and the edges of the stripes on the doors came out wavy."""
    Q, M = Q.reshape(-1, 3, 3), M.reshape(-1, 3, 3); d = Q[:, :, 1] - at; d = np.where(np.abs(d) < 2e-5, 0, d); k = (d.min(1) < 0) & (d.max(1) > 0); A, B = [Q[~k]], [M[~k]]; Q, M, d = Q[k], M[k], d[k]
    if not len(Q): return A[0].reshape(-1, 3), B[0].reshape(-1, 3)
    g = np.sign(d); lone = np.where((g == 0).any(1), np.argmax(g == 0, 1), np.argmax(g == -np.sign(g.sum(1))[:, None], 1)); r = np.arange(len(Q)); o = (lone[:, None] + np.arange(3)) % 3; Q, M, d = Q[r[:, None], o], M[r[:, None], o], d[r[:, None], o]; flat = d[:, 0] == 0          # the corner that lies alone on its side, or on the plane, comes first
    def cut(i, j, k):          # always from the lower end of the edge, so that both neighbours find the same point
        up = d[k, i] > d[k, j]; w = d[k, i] / (d[k, i] - d[k, j]); P = np.where(up[:, None], Q[k, j] + (Q[k, i] - Q[k, j]) * (1 - w)[:, None], Q[k, i] + (Q[k, j] - Q[k, i]) * w[:, None]); P[:, 1] = at; n = M[k, i] * (1 - w)[:, None] + M[k, j] * w[:, None]; return P, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    def add(*c): A.append(np.stack([p for p, _ in c], 1)); B.append(np.stack([n for _, n in c], 1))
    if flat.any(): v = [(Q[flat, i], M[flat, i]) for i in range(3)]; x = cut(1, 2, flat); add(v[0], v[1], x); add(v[0], x, v[2])
    k = ~flat
    if k.any(): v = [(Q[k, i], M[k, i]) for i in range(3)]; x, y = cut(0, 1, k), cut(0, 2, k); add(v[0], x, y); add(x, v[1], v[2]); add(x, v[2], y)
    return np.concatenate(A).reshape(-1, 3), np.concatenate(B).reshape(-1, 3)


def put(c, name, QM, mat, edit, stretch=None, **k):
    """Triangles with their exact normals as a part of the car."""
    Q, M = QM
    if not len(Q): return
    for y in BENDS: Q, M = slice_y(Q, M, y)
    P = edit(Q); u, inv = np.unique(np.round(P, 6), axis=0, return_inverse=True); F = inv.reshape(-1, 3); ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); A = np.linalg.norm(np.cross(u[F[:, 1]] - u[F[:, 0]], u[F[:, 2]] - u[F[:, 0]]), axis=1); ok &= A > 1e-10; F = F[ok]; M = M.reshape(-1, 3, 3)[ok].reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.from_pydata(u.tolist(), [], F.tolist()); me.update(); ob = c.add(name, me, mat, **k)
    if len(me.polygons) == len(F): me.normals_split_custom_set(M.tolist())
    ob["exact"] = 1; return ob
