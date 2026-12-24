"""Does every part of the body touch the car? A spoiler that hangs in the air is seen by no test for holes. python touch.py [car ...]: prints each part, or piece of a part, that is further away from everything else than NEAR; what is screwed on has to touch."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils.bvhtree import BVHTree
import drawn

NEAR, FIXED = .012, .003          # plates on the doors and wipers stand a little off the sheet


def pieces(me, m):
    """Triangles of a mesh, split into the pieces that hang together (points on the same spot count as one)."""
    P = np.array([m @ v.co for v in me.vertices]); _, at = np.unique(np.round(P / 2e-4).astype(int), axis=0, return_inverse=True); at = at.ravel(); root = list(range(at.max() + 1))
    def find(a):
        while root[a] != a: root[a] = root[root[a]]; a = root[a]
        return a
    for p in me.polygons:
        v = [at[i] for i in p.vertices]
        for a in v[1:]: root[find(a)] = find(v[0])
    out = {}
    for p in me.polygons: out.setdefault(find(at[p.vertices[0]]), []).append(list(p.vertices))
    return P, list(out.values())


def loose(car):
    c = drawn.CARS[car]()[0]; bpy.context.view_layer.update(); all_ = []
    for o in c.parts:
        if o.get("node", "body") != "body" or o["name0"].startswith(("KERNEL", "BULB")): continue          # kernels hang in the empty nose and tail on purpose, bulbs in their bowls
        P, q = pieces(o.data, o.matrix_world)
        for F in q: i, G = np.unique(np.concatenate(F), return_inverse=True); k = np.cumsum([0] + [len(f) for f in F]); all_.append((o["name0"], P[i], [G[a:b].tolist() for a, b in zip(k, k[1:])]))
    V = np.concatenate([p for _, p, _ in all_]); n = np.cumsum([0] + [len(p) for _, p, _ in all_]); T = [BVHTree.FromPolygons(p.tolist(), f) for _, p, f in all_]; lo, hi = np.array([p.min(0) for _, p, _ in all_]), np.array([p.max(0) for _, p, _ in all_]); root = list(range(len(all_)))
    def find(a):
        while root[a] != a: a = root[a]
        return a
    for i, (name, p, f) in enumerate(all_):
        for j in np.flatnonzero(((lo - NEAR <= hi[i]) & (hi + NEAR >= lo[i])).all(1)):
            if j == i or find(i) == find(j): continue
            near = FIXED if {name, all_[j][0]} & {"TOW", "SPOILER_R", "SPOILER_F", "MIRROR", "PLATE", "EXHAUST"} else NEAR; a, b = (i, j) if len(all_[i][1]) < len(all_[j][1]) else (j, i)
            if T[a].overlap(T[b]) or any(T[b].find_nearest(v, near)[0] is not None for v in all_[a][1].tolist()) or any(T[a].find_nearest(v, near)[0] is not None for v in all_[b][1][((all_[b][1] > lo[a] - NEAR) & (all_[b][1] < hi[a] + NEAR)).all(1)].tolist()): root[find(i)] = find(j)
    body = max((i for i, q in enumerate(all_) if q[0] == "BODY"), key=lambda i: len(all_[i][1])); return [(q[0], q[1].mean(0).round(2).tolist(), len(q[1])) for i, q in enumerate(all_) if find(i) != find(body)]


if __name__ == "__main__":
    bad = 0
    for car in sys.argv[1:] or drawn.CARS:
        q = loose(car); bad += bool(q); print(f"{car:9s}", "all parts touch" if not q else f"LOOSE: {q[:12]}", flush=True)
    sys.exit(bad)
