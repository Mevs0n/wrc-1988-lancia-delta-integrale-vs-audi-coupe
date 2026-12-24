"""Parts every 1980s car is built with: lamps, mirrors, wheels, exhaust, and the tools to cut and join them. The bodies are in real.py, field.py and drawn.py. Car space: X right, Y forward, Z up, metres, wheels at y = +-1.23, x = +-.78, radius .325."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WY, WX, WR = 1.23, .78, .325


class Car:
    def __init__(self): self.parts = []

    def add(self, name, bm_or_mesh, mat, node="body", kind="opaque", light=None, smoothing=35, bevel=0.0, seg=2, hero=False):
        if isinstance(bm_or_mesh, bmesh.types.BMesh): me = bpy.data.meshes.new(name); bm_or_mesh.to_mesh(me); bm_or_mesh.free()
        else: me = bm_or_mesh
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat); me.materials.clear(); me.materials.append(m)
        for p in me.polygons: p.use_smooth = True; p.material_index = 0
        if bevel: b = ob.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(28); b.harden_normals = False
        ob["name0"] = name; ob["mat"], ob["node"], ob["kind"], ob["light"], ob["hero"], ob["smooth"] = mat, node, kind, light or "", int(hero), smoothing; self.parts.append(ob); return ob


def loft(rings, close=True, caps=True):
    """Rings of equal length -> skin."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rings]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n if close else n - 1): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if caps: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def prism(poly, axis, a, b):
    """Polygon in the plane of the two other axes, drawn out along axis from a to b."""
    def p(q, h): q = list(q); q.insert(axis, h); return q
    return loft([[p(q, a) for q in poly], [p(q, b) for q in poly]])


def box(lo, hi): return prism([(lo[1], lo[2]), (hi[1], lo[2]), (hi[1], hi[2]), (lo[1], hi[2])], 0, lo[0], hi[0])


def rounded(poly, r, n=5):
    """Polygon with round corners; r = one radius, or one for each corner."""
    out = []; rs = r if isinstance(r, (list, tuple)) else [r] * len(poly); P = [np.array(p, float) for p in poly]
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; h = math.acos(np.clip(a @ b, -1, 1)) / 2; rr = min(rs[i], .45 * min(la, lb) * math.tan(h)); t = rr / math.tan(h); c = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(h); s, e = p + a * t - c, p + b * t - c
        w = math.acos(np.clip(s @ e / rr ** 2, -1, 1))
        for k in range(n + 1): f = k / n; out.append(tuple(c + (s * math.sin((1 - f) * w) + e * math.sin(f * w)) / max(math.sin(w), 1e-6)))
    return out


def disc(x0, x1, r, y, z, n=48, axis=0):
    return prism([(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], axis, x0, x1)


def boolean(ob, cutters, op="DIFFERENCE"):
    """Cut now: later steps see the finished mesh."""
    bpy.context.view_layer.objects.active = ob; tmp = []
    for bm in cutters:
        me = bpy.data.meshes.new("cut"); bm.to_mesh(me); bm.free(); c = bpy.data.objects.new("cut", me); bpy.context.scene.collection.objects.link(c); tmp.append(c); m = ob.modifiers.new("x", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = c
        apply(ob)
    for c in tmp: me = c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(me)


def narrow_wheels(car, k, inset):
    """Tyres and rims k times as wide, their middle `inset` further in: the axle of the game stays."""
    for ob in car.parts:
        if ob["node"].startswith(("wheel", "hub")):
            for v in ob.data.vertices: s = math.copysign(1, v.co.x); v.co.x = s * (WX - inset + (abs(v.co.x) - WX) * k)
            ob.data.update()


def apply(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)


def soft_normals(me, lo=22.0, hi=46.0):
    """Smooth shading whose edges fade: neighbours that turn by less than lo degrees count fully, beyond hi not at all. A crease that runs out in the sheet then ends softly, not in a wedge."""
    n = len(me.loops); lv = np.zeros(n, np.int32); me.loops.foreach_get("vertex_index", lv); start = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", start); total = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", total); lf = np.repeat(np.arange(len(total)), total)
    N = np.zeros(len(total) * 3); me.polygons.foreach_get("normal", N); N = N.reshape(-1, 3); A = np.zeros(len(total)); me.polygons.foreach_get("area", A); order = np.argsort(lv, kind="stable"); first = np.searchsorted(lv[order], np.arange(len(me.vertices) + 1)); many = np.diff(first)[lv]
    a = np.repeat(np.arange(n), many); off = np.arange(len(a)) - np.repeat(np.cumsum(many) - many, many); b = order[first[lv[a]] + off]; fa, fb = lf[a], lf[b]; turn = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1))); t = np.clip((turn - lo) / (hi - lo), 0, 1); w = (1 - t * t * (3 - 2 * t)) * A[fb]
    out = np.stack([np.bincount(a, w * N[fb, k], n) for k in range(3)], 1); out /= np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
    if "fair" in me.attributes:                                                                          # fair(): the sheet under these points is known
        q = np.zeros(len(me.vertices) * 3); me.attributes["fair"].data.foreach_get("vector", q); q = q.reshape(-1, 3)[lv]; k = (q * N[lf]).sum(1) > .92; out[k] = q[k]
    me.set_sharp_from_angle(angle=math.pi); me.normals_split_custom_set(out.tolist())


def surface(c, names):
    """→ ray from a point in a direction onto the parts of these names: place, normal."""
    V, F = [], []
    for ob in c.parts:
        if ob["name0"] in names: n = len(V); V += [v.co.copy() for v in ob.data.vertices]; F += [[n + i for i in p.vertices] for p in ob.data.polygons]
    t = BVHTree.FromPolygons(V, F); return lambda o, d: t.ray_cast(Vector(o), Vector(d))[:2]


def fair(c, y0, y1, a0, a1, along=40.0, across=.6, near=.022, top=False, gap=.003, fine=0, steep=.40):
    """Planes the sides of the body (or, with top, the bonnet) between these limits along the car (y) and across (z, or x): one smooth sheet is laid through what rays meet, joints and openings left out; the points go onto it and take its normals. Ripples of a coarse model would show in every reflection. along, across = stiffness; gap = how deep a place must lie to count as a joint; fine = edges longer than this are divided first; steep = faces that look further away than this (cosine) do not belong to the sheet."""
    from scipy import sparse as sp, interpolate; from scipy.sparse.linalg import spsolve
    ray = surface(c, ("BODY",)); Y, Q = np.arange(y0, y1 + .001, .02), np.arange(a0, a1 + .001, .01); ny, nq = len(Y), len(Q); D = lambda n: sp.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(n - 2, n)); u, h = (0, 2) if top else (2, 0)          # u: axis across, h: axis of the height
    rough = along * (lambda d: d.T @ d)(sp.kron(D(ny), sp.eye(nq))) + across * (lambda d: d.T @ d)(sp.kron(sp.eye(ny), D(nq))) + 1e-7 * sp.eye(ny * nq)
    for s in (1,) if top else (-1, 1):
        x = np.full((ny, nq), np.nan)
        for i, a in enumerate(Y):
            for k, b in enumerate(Q):
                p, n = ray((b, a, 2), (0, 0, -1)) if top else ray((s * 1.4, a, b), (-s, 0, 0))
                if p and p[h] * s > .55 and abs(n[h]) > steep: x[i, k] = p[h] * s
        w = (~np.isnan(x)).astype(float); q = np.nan_to_num(x, nan=float(np.nanmean(x)))
        for _ in range(8): f = spsolve((sp.diags(w.ravel()) + rough).tocsc(), (w * q).ravel()).reshape(ny, nq); w = np.where(np.isnan(x), 0, np.where(q < f - gap, .02, 1))
        g = interpolate.RectBivariateSpline(Y, Q, f)
        for ob in c.parts:
            if ob["name0"] != "BODY": continue
            me = ob.data; inside = lambda v: v[h] * s > .55 and y0 < v[1] < y1 and a0 < v[u] < a1
            for _ in range(3 if fine else 0):
                bm = bmesh.new(); bm.from_mesh(me); long = [e for e in bm.edges if e.calc_length() > fine and inside(e.verts[0].co) and inside(e.verts[1].co)]
                if long: bmesh.ops.triangulate(bm, faces=list({f for e in long for f in e.link_faces})); long = [e for e in bm.edges if e.calc_length() > fine and inside(e.verts[0].co) and inside(e.verts[1].co)]; bmesh.ops.subdivide_edges(bm, edges=long, cuts=1); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me)
                bm.free()
            co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); i = np.nonzero((co[:, h] * s > .55) & (co[:, 1] > y0) & (co[:, 1] < y1) & (co[:, u] > a0) & (co[:, u] < a1))[0]
            if not len(i): continue
            at = me.attributes.get("fair") or me.attributes.new("fair", "FLOAT_VECTOR", "POINT"); v = np.zeros(len(co) * 3); at.data.foreach_get("vector", v); v = v.reshape(-1, 3); a, b = co[i, 1], co[i, u]; t = g.ev(a, b); n = np.zeros((len(i), 3)); n[:, h] = 1; n[:, 1] = -g.ev(a, b, dx=1); n[:, u] = -g.ev(a, b, dy=1); n /= np.linalg.norm(n, axis=1)[:, None]
            ok = (np.abs(co[i, h] * s - t) < near) & (n[:, h] > .45); co[i[ok], h] = s * t[ok]; n[:, h] *= s; v[i[ok]] = n[ok]; me.vertices.foreach_set("co", co.ravel()); at.data.foreach_set("vector", v.ravel().astype(np.float32)); me.update()


# ------------------------------------------------------------------------------------------------ things on the body
def lamp(car, x, y, z, w, h, mat, light, r=0.0, depth=.03, name="LAMP", frame=.008, tilt=0.0, front=True):
    """Lens with a dark frame, round when r > 0."""
    s = 1 if front else -1; q = [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)] if r else rounded([(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)], .012, 3)
    c = np.array([x, z]); ring = lambda k, o: [(a[0] + np.sign(a[0] - x) * 0 + (a[0] - x) * k, y + o * s - tilt * s * (a[1] + (a[1] - z) * k - z), a[1] + (a[1] - z) * k) for a in q]
    k = frame / (r or min(w, h) / 2); car.add(name + "_RIM", loft([ring(k * 1.2, -depth), ring(k, 0), ring(k * .3, .003), ring(-k * .1, .0), ring(-k * .1, -.012)], caps=False), "chrome" if r else "trim")
    bm = loft([ring(0, -.008), ring(-.1, .001), ring(-.5, .006 if not r else .012), ring(-.9, .008 if not r else .017)], caps=False); bm.verts.ensure_lookup_table(); bm.faces.new(bm.verts[-len(q):]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y * f.calc_area() for f in bm.faces) * s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    car.add(name, bm, mat, kind="lamp" if light else "opaque", light=light)
    if r: car.add(name + "_POT", loft([[(x + (a[0] - x) * f, y - depth * g * s, z + (a[1] - z) * f) for a in q] for f, g in ((1.07, 1), (.9, 2.2), (.45, 3))]), "black")


def mirror(car, s, y, z, x, mat):
    car.add("MIRROR", loft([[(s * a, y + d, z + b) for a, b in rounded([(x, -.052), (x + .165, -.048), (x + .165, .052), (x, .056)], .03, 4)] if d < .05 else [(s * (x + .085 + (a - x - .085) * .72), y + d, z + b * .72) for a, b in rounded([(x, -.052), (x + .165, -.048), (x + .165, .052), (x, .056)], .03, 4)] for d in (0, .035, .075)]), mat, bevel=.006, hero=True)
    bm = bmesh.new(); q = [(s * a, y - .002, z + b) for a, b in rounded([(x + .012, -.041), (x + .153, -.038), (x + .153, .042), (x + .012, .045)], .024, 4)]; f = bm.faces.new([bm.verts.new(a) for a in q]); bm.normal_update()
    if f.normal.y > 0: f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces); car.add("MIRROR_GLASS_" + ("L" if s < 0 else "R"), bm, "mirror", kind="mirror", hero=True); car.add("MIRROR_FOOT", box((min(s * (x - .07), s * (x + .03)), y + .015, z - .06), (max(s * (x - .07), s * (x + .03)), y + .06, z - .025)), "black", bevel=.006, hero=True)


def wheel(car, s, spokes, rimmat, style):
    """One wheel per side, the rear ones use the same triangles. Turned profile + spokes + tread blocks."""
    c = "l" if s < 0 else "r"; node = "wheel_f" + c; n = 72; R = WR
    # tyre: from the inner bead over the tread to the outer bead
    def solid(prof, name, mat):
        prof = prof + [prof[0]]; bm = loft([[(s * (WX + x), WY + r * math.cos(2 * math.pi * i / n), WR + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for x, r in prof], caps=False); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); car.add(name, bm, mat, node=node, smoothing=30)
    solid([(-.092, .200), (-.102, .235), (-.103, .27), (-.096, .302), (-.082, .3145), (0, .317), (.082, .3145), (.096, .302), (.103, .27), (.102, .235), (.092, .200), (.07, .194), (-.07, .194)], "TYRE", "tyre")
    bm = bmesh.new()
    for i in range(44):
        a0 = 2 * math.pi * i / 44
        for row, (xa, xb, sh) in enumerate(((-.094, -.052, .5), (-.044, -.004, 0), (.004, .044, .5), (.052, .094, 0))):
            aa, ab = a0 + sh * 2 * math.pi / 44, a0 + (sh + .68) * 2 * math.pi / 44; v = []
            for r in (.309, .3245):
                for x, a in ((xa, aa), (xb, aa + .02), (xb, ab + .02), (xa, ab)): e = .004 if r > .32 else 0; rr = r - (.006 if abs(x) > .09 and r > .32 else 0); v.append(bm.verts.new((s * (WX + x), WY + rr * math.cos(a), WR + rr * math.sin(a))))
            for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([v[k] for k in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    car.add("TREAD", bm, "tyre", node=node)
    solid([(-.092, .204), (-.085, .190), (.066, .184), (.082, .192), (.092, .206), (.098, .206), (.098, .196), (.088, .183), (.072, .174), (-.085, .178), (-.098, .198)], "RIM", rimmat)
    face, hub = .058, .062; bm = bmesh.new()
    for i in range(spokes):
        a = 2 * math.pi * i / spokes; w0, w1 = style["w"]
        def P(r, t, x): return (s * (WX + x), WY + r * math.cos(a) - t * math.sin(a), WR + r * math.sin(a) + t * math.cos(a))
        rr = [.045, .075, .12, .165, .183]; A = [[P(r, t * (w0 + (w1 - w0) * (r - .045) / .138), x + b) for t, b in ((-1, -.03), (-1, -.006), (-.7, 0), (.7, 0), (1, -.006), (1, -.03))] for r, x in zip(rr, style["x"])]; t = loft(A); me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    car.add("SPOKES", bm, rimmat, node=node, smoothing=35); solid([(style["x"][0] - .035, .001), (style["x"][0] + .004, .001), (style["x"][0] + .004, .055), (style["x"][0] - .003, .064), (style["x"][0] - .035, .066)], "CENTRE", rimmat); solid([(style["x"][0], .001), (style["x"][0] + .017, .001), (style["x"][0] + .016, .02), (style["x"][0], .024)], "CAP", "black")
    bm = bmesh.new()
    for i in range(style.get("nuts", 4)):
        a = 2 * math.pi * (i + .5) / style.get("nuts", 4); t = disc(s * (WX + style["x"][0]), s * (WX + style["x"][0] + .012), .0095, WY + .042 * math.cos(a), WR + .042 * math.sin(a), 6); me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    car.add("NUTS", bm, "chrome", node=node)
    for f, wy in (("f", WY), ("r", -WY)):
        nd = "hub_" + f + c; car.add("DISC", disc(s * (WX - .045), s * (WX - .022), .142, wy, WR), "steel", node=nd, bevel=.002); car.add("HUB", disc(s * (WX - .16), s * (WX - .0), .055, wy, WR, 20), "under", node=nd); car.add("CALIPER", prism([(wy + .15 * math.cos(a) * k, WR + .15 * math.sin(a) * k) for k, aa in ((1.02, np.linspace(.5, 1.5, 8)), (.62, np.linspace(1.5, .5, 8))) for a in aa], 0, s * (WX - .065), s * (WX - .008)), "caliper", node=nd, bevel=.004)
        h = -WY if f == "r" else WY; fy = h - .40; car.add("MUDFLAP_" + f + c, box((min(s * .665, s * .895), fy - .006, .085), (max(s * .665, s * .895), fy, .32)), "flap", node="flap_" + f + c, bevel=.0015)
        car.add("STRUT", loft([[(s * (.70 - .09 * t) + .026 * math.cos(a), h + .026 * math.sin(a), .40 + .36 * t) for a in np.linspace(0, 6.283, 12, endpoint=False)] for t in (0, 1)]), "under")


def nuts(car, r, x0, x1, n, size=.011, lock=0.0):
    """Wheel nuts on the hub of finished rims, or one big nut in the middle (lock = its radius)."""
    for s, node in ((-1, "wheel_fl"), (1, "wheel_fr")):
        for i in range(n): a = 2 * math.pi * (i + .5) / n; y, z = WY + r * math.cos(a), WR + r * math.sin(a); car.add("NUTS", disc(s * x0, s * x1, size, y, z, 6), "chrome", node=node, bevel=.0015); car.add("NUTS", disc(s * (x1 - .001), s * (x1 + .005), size * .55, y, z, 10), "steel", node=node)
        if lock: car.add("NUTS", loft([[(s * x, WY + q * math.cos(2 * math.pi * k / 6), WR + q * math.sin(2 * math.pi * k / 6)) for k in range(6)] for x, q in ((x0, lock), (x1, lock), (x1 + .004, lock * .86))]), "chrome", node=node); car.add("NUTS", disc(s * x1, s * (x1 + .010), lock * .45, WY, WR, 16), "steel", node=node)


def exhaust(car, x, y, z, r=.032): car.add("EXHAUST", loft([[(x + q * math.cos(a), y + d, z + q * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)] for q, d in ((r, .22), (r, 0), (r * .86, 0), (r * .84, .10))], caps=False), "steel")


def antenna(c, x, y, z): c.add("ANTENNA", loft([[(x + r * math.cos(a), y - t * .28 + r * math.sin(a), z + t * .34) for a in np.linspace(0, 6.283, 6, endpoint=False)] for t, r in ((0, .010), (.05, .0050), (1, .0030))]), "black")


# ------------------------------------------------------------------------------------------------ more parts
def merged(car, name, boxes, mat, **k):
    bm = bmesh.new()
    for t in boxes: me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    car.add(name, bm, mat, **k)


def popups(c, y, z, x=.55, w=.25, h=.125):
    """Lamps that come up out of the bonnet, open as at night and in the rain. They are a node of their own: by day the game lets them sink under the closed bonnet (src/render/cabin.ts), on which paint.py draws the joint of the lid."""
    old = len(c.parts); c.lids = (x, w / 2 + .014, y - .25, y)
    for s in (-1, 1): c.add("POPUP", loft([[(s * x + a, yy, z + b * k) for a, b in rounded([(-w / 2 - .014, -.05), (w / 2 + .014, -.05), (w / 2 + .014, h + .014), (-w / 2 - .014, h + .014)], .02, 3)] for yy, k in ((y, 1), (y - .13, .97), (y - .25, .15))]), "paint", hero=True, bevel=.004); lamp(c, s * x, y + .004, z + h / 2, w, h, "lens_head", "head", name="HEAD_OUT")
    for ob in c.parts[old:]: ob["node"] = "popup"


def flaps(c):
    for ob in list(c.parts):                                                                             # heavy rubber flaps that hang in a curve, torn at the lower edge
        if ob["name0"].startswith("MUDFLAP"):
            v = [q.co for q in ob.data.vertices]; side = 1 if v[0].x > 0 else -1; y = max(q.y for q in v); node = ob["node"]; name = ob["name0"]; c.parts.remove(ob); bpy.data.objects.remove(ob); rows = []
            for k in range(9):
                f = k / 8; x = .628 + .194 * f; low = .112 + .009 * math.sin(k * 1.1 + side) + .012 * (abs(f - .5) * 2) ** 6; q = [(y - .055 * t * t - .012 * math.sin(f * math.pi) * t, .34 + (low - .34) * t) for t in np.linspace(0, 1, 9)]; rows.append([(side * x, a, b) for a, b in q] + [(side * x, a - .011, b + (.004 if i == 0 else 0)) for i, (a, b) in enumerate(q[::-1])])
            c.add(name, loft(rows), "flap", node=node, smoothing=40)


def press(c):
    for ob in c.parts:                                                                                   # the tread stands a centimetre in the road: the foot of a loaded tyre
        if ob["mat"] == "tyre":
            for v in ob.data.vertices: r = np.hypot(v.co.y - WY, v.co.z - WR); k = 1 + .034 * min(max((r - .27) / .05, 0), 1); v.co.y = WY + (v.co.y - WY) * k; v.co.z = WR + (v.co.z - WR) * k


def night_lamps(c, z=.690, xs=(.125, .335), r=.092):
    """Four long-range lamps on a bar ahead of the grille, as the cars carried them on the stages driven in the dark. A node of its own: the game shows it only there (src/render/cabin.ts)."""
    if any(o["node"] == "popup" for o in c.parts): return
    ray = surface(c, {o["name0"] for o in c.parts if o["node"] == "body"} - {"TOW", "GUARD", "ANTENNA"}); front = lambda x, h: (ray((x, 4, h), (0, -1, 0))[0] or Vector((x, 1.9, h))).y; Y = {x: max(front(s * x, z + d) for s in (-1, 1) for d in (-.08, -.04, 0, .04, .08)) + .125 for x in xs}; Y[xs[0]] = min(Y[xs[0]], Y[xs[1]] + .05); old = len(c.parts); n = 40
    circle = lambda x, y, k: [(x + k * math.cos(math.tau * i / n), y, z + k * math.sin(math.tau * i / n)) for i in range(n)]
    for x in xs:
        for s in (-1, 1):
            y = Y[x]; c.add("POD", loft([circle(s * x, y + a, k) for a, k in ((-.115, .030), (-.108, .052), (-.075, r * .86), (-.030, r * .99), (-.004, r))]), "trim", smoothing=50); c.add("POD_RIM", loft([circle(s * x, y + a, k) for a, k in ((-.006, r - .003), (-.004, r + .005), (.004, r + .005), (.009, r), (.009, r - .007), (-.002, r - .008))], caps=False), "chrome", smoothing=40)
            c.add("POD_LENS", loft([circle(s * x, y + a, k) for a, k in ((.001, r - .004), (.003, r - .010), (.009, r * .6), (.012, r * .25))]), "lens_aux", kind="lamp", light="aux", smoothing=60); c.add("POD_FOOT", box((s * x - .012, y - .075, z - r - .035), (s * x + .012, y - .045, z - r + .012)), "steel")
    w = xs[1] + .07; h = z - r - .035; ys = [Y[xs[1]] - .06, Y[xs[1]] - .06, Y[xs[0]] - .06, Y[xs[0]] - .06, Y[xs[1]] - .06, Y[xs[1]] - .06]; X = [-w, -xs[1], -xs[0], xs[0], xs[1], w]; c.add("POD_BAR", loft([[(x, y + .013 * math.cos(math.tau * i / 12), h + .013 * math.sin(math.tau * i / 12)) for i in range(12)] for x, y in zip(X, ys)]), "trim", smoothing=50)
    for s in (-1, 1): x = s * (xs[1] + xs[0]) / 2; y = (Y[xs[0]] + Y[xs[1]]) / 2 - .06; f = front(x, h - .06); c.add("POD_STAY", loft([[(x + a, y + b, h) for a, b in ((-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004))], [(x + a, f - .03, h - .06 + b) for a, b in ((-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004))]]), "steel")
    for ob in c.parts[old:]: ob["node"] = "popup"
