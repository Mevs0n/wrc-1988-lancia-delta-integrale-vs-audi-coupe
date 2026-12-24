"""Boards, tape and timber of a generated stage -> OUT/props.pack. The shapes and the pictures are those of the film's stage (pipeline/stage/props_shapes.py, props_*.avif), only the places are new. No marker posts, snow poles or road signs: those are Norwegian."""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "film"), os.path.join(HERE, "../stage")]
from film import R, STAGE as OUT
from pack import write_pack, oct_encode, snorm
import race as RACE, props_shapes as S
c = R.c; D = max(3.0, c.HALF + (.55 if c.HALF > 2.65 else .35))                                                                              # boards stand on the shoulder, in front of the ditch
SIGNS = [("start", 17.0, D), ("start", 17.0, -D), ("ahead", 1400.0, D), ("ahead", 1400.0, -D), ("finish", 1500.0, D), ("finish", 1500.0, -D), ("stop", 1603.4, D)]; TAPES = [(1479.4, 1501.0, 4.6), (1479.4, 1501.0, -4.6)]
def z_at(s, d): return float((R._i(np.array([s]), R.Z) + R.shape(np.array([s]), np.array([d])))[0])
def foot(s, d): return np.array([*R.xy(np.array([float(s)]), np.array([float(d)]))[0], z_at(float(s), float(d))])
def upright(P, heading, lean=(0, 0)): q, w = np.cos(heading), np.sin(heading); a, b = lean; M = np.eye(4); M[:3, :3] = np.array([[q, w, 0], [-w, q, 0], [0, 0, 1]]) @ np.array([[1, 0, b], [0, 1, -a], [-b, a, 1]]); q, r = np.linalg.qr(M[:3, :3]); M[:3, :3] = q * np.sign(np.diag(r)); M[:3, 3] = P; return M


def plan():
    """Everything that can fall: (type, matrix, height, half width, what). Always the same numbers."""
    rng = np.random.default_rng(84); out = []; head = lambda s: float(R._i(s, R.HEAD))
    for what, s, d in SIGNS: out.append(("sign", upright(foot(s, d), head(s) + np.sign(d) * np.radians(6), rng.normal(0, .012, 2)), RACE.TOP, RACE.WIDTH / 2, what))
    for s, d, way, back in getattr(c, "ARROWS", ()): out.append(("board", upright(foot(s, d), head(s) + (.12 if d > 0 else -.12) * (-1 if back else 1) + np.pi * back, rng.normal(0, .02, 2)), 1.18, .31, way))
    for run in TAPES:
        a, b, d = run; P = np.arange(a, b, 5.2)
        for i, s in enumerate(P): out.append(("tape", upright(foot(s, d + rng.uniform(-.12, .12)), rng.uniform(0, S.TAU), rng.normal(0, .03, 2)), 1.15, .0135, (d, i, len(P))))
    return out


def pieces():
    from plants import T
    out = [(*M[:2, 3], .035 if t == "sign" else .30 if t == "board" else .014, M[2, 3] + h, T[t]) for t, M, h, _, _ in plan()]
    for s, d in c.STACKS: out += [(*(R.xy(np.array([s + a]), np.array([d + b]))[0]), .55, z_at(s, d) + 1.3, T["stack"]) for a in np.linspace(-1.55, 1.55, 5) for b in np.linspace(-1.25, 1.25, 4)]
    return np.array(out, float).reshape(-1, 5)


def logs(rng):
    """A stack of spruce logs, 3.3 m long, lying across x."""
    out = []; row = 0
    for z, n in ((.13, 9), (.36, 8), (.58, 7), (.80, 5), (1.01, 3)):
        for i in range(n):
            r = rng.uniform(.095, .135); y = (i - (n - 1) / 2) * .262 + rng.normal(0, .012); x = np.linspace(-1.65, 1.65, 9) + rng.normal(0, .06); an = np.arange(26) / 26 * S.TAU; rr = r * (1 + .10 * np.linspace(-1, 1, 9))[:, None] * (1 + .03 * np.sin(3 * an + rng.uniform(0, 6)))[None]; out.append(np.stack([np.repeat(x[:, None], 26, 1), y + rr * np.cos(an), z + .10 + rr * np.sin(an)], -1)); row += 1
    return out


def main():
    from birch import raw
    old, _ = raw("stage/props.pack"); place, SIZE = old["islands"], old["atlas"]; level = {n: float(np.clip(np.log2(min(p[2:])) - 3, 3, 6)) for n, p in place.items()}; so = np.load(f"{os.environ['BUILD_DIR']}/solids.npz"); types = [str(x) for x in so["types"]]; soup = {0: [], 1: []}; rows = []; rng = np.random.default_rng(5); P = plan(); first = int(so["first"])
    def add(l, parts, M, k=0, ground=None, vis=None): [soup[l].append((p.moved(M), k, M[2, 3] if ground is None else ground, vis)) for p in parts]
    for i, (t, M, h, half, what) in enumerate(P):
        rows.append((*M[:3, 3], first + i, types.index(t), half, *(M[:3, :3] @ [0, 0, h]), *(M[:3, :3] @ [1., 0, 0]))); isl, u = f"wood_{rng.integers(4)}", rng.uniform(0, .7)
        for l in (0, 1): add(l, S.race(what, l) if t == "sign" else S.board(what, l) if t == "board" else [S.stake(isl, 6 - 2 * l, u)], M, i + 1)
        if t == "tape" and what[1] + 1 < what[2]:                                             # to the next stake, hanging a little
            a, b = (q[1][:3, 3] + [0, 0, 1.0] for q in (M_ for M_ in (P[i], P[i + 1]))); w = np.linspace(0, 1, 26); mid = a + (b - a) * w[:, None] - np.array([0, 0, .16]) * (4 * w * (1 - w))[:, None]; tw = .5 * np.sin(w * np.pi * 2 + i); n = np.array([-(b - a)[1], (b - a)[0], 0]) / np.hypot(*(b - a)[:2]); side = np.cos(tw)[:, None] * [0, 0, 1.] + np.sin(tw)[:, None] * n; V = np.stack([mid - side * .035, mid + side * .035], 1); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]
            for l in (0, 1): add(l, [S.tape(V, al, 5 if l else 1)], np.eye(4), i + 1, (P[i][1][2, 3] + P[i + 1][1][2, 3]) / 2)
    for s, d in c.STACKS:
        M = upright(foot(s, d), float(R._i(s, R.HEAD)) + np.pi / 2 * 1.0); M[2, 3] = min(z_at(s + a, d + b) for a in (-1, 1) for b in (-1, 1)) - .02
        for i, V in enumerate(logs(rng)):
            for l, (k, m) in enumerate(((16, 3), (7, 2))): add(l, S.log(V, k, m, f"end_{i % 4}"), M, 0, None, np.clip(.35 + .6 * (V[..., 2].mean() - .2), .25, .95))
    # ---- vertices, as in pipeline/stage/make_props.py
    dt = np.dtype([("p", "<u2", 4), ("n", "<i2", 2), ("t", "i1", 4), ("uv", "<u2", 2)]); vb, wh, ib, groups, nodes, nv, at = [], [], [], {}, [], 0, 0
    def tangents(p):
        Q, F = p.surface(), p.F; a, b = Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]; e, d = p.U[F[:, 1]] - p.U[F[:, 0]], p.U[F[:, 2]] - p.U[F[:, 0]]; s = np.sign(e[:, 0] * d[:, 1] - d[:, 0] * e[:, 1])[:, None]; T_, B = (a * d[:, 1:] - b * e[:, 1:]) * s, (b * e[:, :1] - a * d[:, :1]) * s; t, q = np.zeros_like(Q), np.zeros_like(Q)
        for k in range(3): np.add.at(t, F[:, k], T_); np.add.at(q, F[:, k], B)
        t = t - p.N * (t * p.N).sum(1, keepdims=True); bad = np.linalg.norm(t, axis=1) < 1e-12; t[bad] = np.array([S.frame(n)[0] for n in p.N[bad]]).reshape(-1, 3); return S.unit(t), np.where((np.cross(p.N, t) * q).sum(1) < 0, -1, 1)
    for l in (0, 1):
        for p, k, g, vis in soup[l]:
            Q = p.surface(); s, d = R.sd(R.fold(Q[:, :2])[0]); kind = p.island if p.island == "tape" else "thin" if (p.R != 0).any() else "opaque"; T_, sign = tangents(p); a = np.zeros(len(Q), dt); W = np.zeros((len(Q), 4), np.int16)
            if kind == "tape": T_ = p.S; a["uv"] = np.round(np.clip(p.U, 0, 1) * 65535)
            else: x, y, w, h = place[p.island]; a["uv"][:, 0] = np.round((x + p.U[:, 0] * w) / SIZE * 65535); a["uv"][:, 1] = np.round((y + (1 - p.U[:, 1]) * h) / SIZE * 65535); W[:, 3] = round(level[p.island] * 100)
            a["n"] = snorm(oct_encode(p.N), 16); a["t"][:, :2] = snorm(oct_encode(T_), 8); a["t"][:, 2] = sign * 127; a["t"][:, 3] = np.sign(p.R) * np.clip(np.round(np.abs(p.R) * 2000), 0, 127); q = p.W if k else np.full(len(Q), 1.0 if vis is None else vis); a["p"][:, 3] = k << 6 | np.round(np.clip(q, 0, 1) * 63).astype(int); W[:, 0], W[:, 1], W[:, 2] = np.round(s * 20), np.round(d * 200), np.round(np.clip(Q[:, 2] - g, 0, 300) * 100); groups.setdefault((int(s.mean() // 50), kind, l), []).append((p.V, Q, a, W, p.F))
    for node in sorted({k[0] for k in groups}):
        Q = np.concatenate([np.concatenate([v, q]) for (n, _, _), e in groups.items() if n == node for v, q, *_ in e]); lo = Q.min(0) - .01; size = Q.max(0) + .01 - lo; draws = []
        for kind in ("opaque", "thin", "tape"):
            for l in (0, 1):
                e = groups.get((node, kind, l)); start = at
                if not e: continue
                for V, _, a, W, F in e: a["p"][:, :3] = np.round((V - lo) / size * 65535); vb.append(a); wh.append(W); ib.append(F.reshape(-1).astype(np.uint32) + nv); nv += len(a); at += F.size
                draws.append(dict(kind=kind, lod=l, first=start, count=at - start))
        nodes.append(dict(name=f"s{node * 50:04d}", parent=None, lo=lo.round(5).tolist(), size=size.round(5).tolist(), draws=draws))
    t = f"{os.environ['BUILD_DIR']}/props.raw"; write_pack(t, dict(nodes=nodes, atlas=SIZE, lodDistance=60, wireDistance=45, pieceTypes=types, islands=place, note=old["note"]), dict(vb=np.concatenate(vb).view(np.uint8).reshape(-1, 20), wh=np.concatenate(wh), ib=np.concatenate(ib), pieces=np.array(rows, np.float32)), dict(vb="vertex", wh="vertex", ib="index", pieces="vertex")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, os.path.join(OUT, "props.pack")], check=True); print(len(nodes), "nodes", nv, "vertices", len(rows), "pieces")
if __name__ == "__main__": main()
