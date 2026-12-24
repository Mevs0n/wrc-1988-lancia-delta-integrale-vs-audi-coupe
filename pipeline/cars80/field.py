"""Bodies of the rivals from finished models with a free licence, made into the rally cars of 1988 (the Lancias: real.py). Both models are road cars, CC BY 4.0 (CREDITS.md):
    models/quattro.npz   "1980 Audi Ur Quattro" by Robert Doman (sketchfab.com/RDoman): the quattro of 1983 and, without the blisters over the wheels, with one wide lamp a side and black bumpers, the Coupe Quattro of 1988
    models/m3.npz        "[FREE] BMW M3 E30" by Martin Trafas (sketchfab.com/Bexxie)
Parts out of the author's file, once: node pipeline/cars80/glb.mjs model.glb x, then
    python pipeline/cars80/real.py x pipeline/cars80/models/quattro.npz .953204 .8102 -.0548 Rubber,RedPaint,SilverPaint,BlackPaint,Chair,AudiLogo
    python pipeline/cars80/real.py x pipeline/cars80/models/m3.npz 1 .0145 -.055 BMW_E30_M3_TIRE,Brake_Disc,Brembo_Calipers
Everything stands as in the game: wheels at y = +-1.23; the game moves the axles out to the real wheelbase (src/render/forms.ts), so what is ahead of the doors is moved in here by as much."""
import os, math
import bpy, bmesh, numpy as np
from mathutils import Vector
import shape as S, emblems
from real import Source, mesh, LIFT, HERE

step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def moved(s): return lambda q: np.c_[q[:, 0], q[:, 1] - s * np.sign(q[:, 1]) * np.clip((np.abs(q[:, 1]) - .40) / .32, 0, 1), q[:, 2] + LIFT]
def cut(bm, axis, a, b):
    """Only what lies between a and b along an axis."""
    for v, s in ((a, 1), (b, -1)): no = [0, 0, 0]; no[axis] = s; co = [0, 0, 0]; co[axis] = v; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_inner=True)
    return bm
def without(bm, test):
    bm.normal_update(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f.calc_center_median())], context="FACES"); return bm
def tube(pts, r=.019, n=12):
    """Round bar along points, bent with a radius."""
    p = [Vector(q) for q in pts]; way = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = (a - b), (c - b); d = min(.09, u.length * .45, v.length * .45); u, v = b + u.normalized() * d, b + v.normalized() * d; way += [u * (1 - t) ** 2 + b * 2 * t * (1 - t) + v * t * t for t in (0, .25, .5, .75, 1)]
    way.append(p[-1]); rings = []; side = None
    for i, q in enumerate(way):
        d = (way[min(i + 1, len(way) - 1)] - way[max(i - 1, 0)]).normalized(); side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized(); up = d.cross(side); rings.append([tuple(q + (side * math.cos(a) + up * math.sin(a)) * r) for a in np.linspace(0, math.tau, n, endpoint=False)])
    return S.loft(rings)


def lamp_box(c, outline, depth=.075, bulbs=((0, 0),), glass=True):
    """Head lamp: bowl and bulb behind a clear pane. outline = points (x, y, z) round the pane."""
    q = np.array(outline, float); m = q.mean(0); back = lambda k, d: [tuple(m + (p - m) * [k, 1, k] - [0, d, 0]) for p in q]
    bm = S.loft([back(1, .004), back(.97, .012), back(.90, depth * .45), back(.72, depth * .8), back(.40, depth)], caps=False); bm.verts.ensure_lookup_table(); bm.faces.new(bm.verts[-len(q):]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    c.add("HEAD", bm, "reflector", kind="lamp", light="head", smoothing=50)
    for x, z in bulbs: c.add("BULB", S.loft([[(m[0] + x + r * math.cos(a), m[1] + y, m[2] + z + r * math.sin(a)) for a in np.linspace(0, math.tau, 14, endpoint=False)] for y, r in ((-depth + .004, .011), (-depth * .55, .011), (-depth * .45, .007))]), "bulb", kind="lamp", light="head")
    if glass:
        bm = S.loft([back(1, 0), back(.80, -.003), back(.40, -.006)], caps=False); bm.verts.ensure_lookup_table(); bm.faces.new(bm.verts[-len(q):]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
        if sum(f.normal.y * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        c.add("GLASS_HEAD", bm, "lamp_glass", kind="glass", smoothing=60)


def door_plate(c, y, z, w=.46, h=.42, skin=("BODY", "MOULDING")):
    """Sheet for the start number, laid over both doors: one piece, so that the game can write on it, whatever joints and mouldings the door has."""
    ray = S.surface(c, skin); n, m = 14, 14
    for s in (-1, 1):
        g = np.array([[(ray((s * 1.4, y - w / 2 + w * i / n, z - h / 2 + h * k / m), (-s, 0, 0))[0] or Vector((s * .78, 0, 0))).x * s for i in range(n + 1)] for k in range(m + 1)]); from scipy import ndimage as nd
        g = nd.gaussian_filter(nd.maximum_filter(g, (3, 1)), (1.6, 1.2), mode="nearest") + .0045; bm = bmesh.new(); V = [[bm.verts.new((s * g[k, i], y - w / 2 + w * i / n, z - h / 2 + h * k / m)) for i in range(n + 1)] for k in range(m + 1)]
        for k in range(m):
            for i in range(n):
                if (k in (0, m - 1)) and (i in (0, n - 1)): q = [V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]]; q.pop({(0, 0): 0, (0, n - 1): 1, (m - 1, n - 1): 2, (m - 1, 0): 3}[(k, i)])
                else: q = [V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]]
                bm.faces.new(q if s > 0 else q[::-1])
        c.add("DOORPLATE", bm, "paint", smoothing=60)


def arches(c, bumper="paint", skin=("BODY", "MOULDING"), wide=.024):
    """Rolled edge round the openings of the wings: a smooth curve just inside the edge of the model, whose corners it hides."""
    ray = S.surface(c, skin); P = []
    for ob in c.parts:
        if ob["name0"] == "BODY": v = np.array([q.co for q in ob.data.vertices]); e = np.array([k.vertices for k in ob.data.edges]); a, b = v[e[:, 0]], v[e[:, 1]]; P += [a + (b - a) * t for t in np.linspace(0, 1, 8)]
    P = np.concatenate(P)
    for s in (-1, 1):
        for y0 in (S.WY, -S.WY):
            q = P[(P[:, 0] * s > .70) & (np.abs(P[:, 1] - y0) < .5) & (P[:, 2] > .34)]; r = np.hypot(q[:, 1] - y0, q[:, 2] - S.WR); th = np.arctan2(q[:, 2] - S.WR, q[:, 1] - y0); T = np.linspace(.06, math.pi - .06, 64); low = np.array([r[np.abs(th - t) < .035].min() if (np.abs(th - t) < .035).any() else np.nan for t in T]); ok = ~np.isnan(low) & (low < .45)
            F = lambda t: np.stack([np.ones_like(t), np.cos(t), np.sin(t), np.cos(2 * t), np.sin(2 * t), np.cos(4 * t)], 1); k = np.linalg.lstsq(F(T[ok]), low[ok], rcond=None)[0]; a, b = T[ok][0], T[ok][-1]; t = np.linspace(a, b, 56); R = F(t) @ k - max(0, float((F(T[ok]) @ k - low[ok]).max())) * .7
            from scipy import ndimage as nd
            side = []
            for i, w in enumerate(t):
                x = [ray((s * 1.4, y0 + (R[i] + d) * math.cos(w), S.WR + (R[i] + d) * math.sin(w)), (-s, 0, 0))[0] for d in (.010, wide * .6, wide)]; side.append([abs(p.x) if p and abs(p.x) > .66 else np.nan for p in x])
            side = np.array(side); near = np.fmax(side[:, 0], side[:, 1]); far = side[:, 2]; near, far = (np.interp(t, t[~np.isnan(m)], m[~np.isnan(m)]) for m in (near, far)); near, far = nd.gaussian_filter1d(np.maximum(near, nd.maximum_filter1d(near, 3)), 1.2, mode="nearest"), nd.gaussian_filter1d(far, 1.2, mode="nearest")
            ring = [[(s * x, y0 + (R[i] + d) * math.cos(w), S.WR + (R[i] + d) * math.sin(w)) for d, x in ((.002, near[i] - .055), (0, near[i] - .004), (.0015, near[i] + .003), (.006, near[i] + .0065), (wide * .6, near[i] + .005), (wide, far[i] - .003), (wide - .002, near[i] - .055))] for i, w in enumerate(t)]
            cutat = [i for i, w in enumerate(t) if S.WR + R[i] * math.sin(w) < .635 and math.cos(w) * y0 > 0]; m = np.zeros(len(t), bool); m[cutat] = True                 # beside the bumpers it has their colour
            for flag in (False, True):
                i = np.nonzero(m == flag)[0]
                if len(i) > 1: i = np.r_[i[0] - 1, i] if flag and i[0] > 0 else i; i = np.r_[i, i[-1] + 1] if flag and i[-1] < len(t) - 1 else i; c.add("LIP", S.loft([ring[j] for j in i]), bumper if flag else "paint", smoothing=50)


def wiper(c, pivots, length=.44, lean=.0, glass="GLASS_FRONT"):
    """Two wipers at rest: arm and blade lie on the screen."""
    ray = S.surface(c, (glass,)); at = lambda x, z: ray((x, 3, z), (0, -1, 0))
    for x0, z0, x1, z1 in pivots:
        pts = []
        for t in np.linspace(0, 1, 9):
            p, n = at(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t)
            if p: pts.append(p + (n if n.y > 0 else -n) * .010)
        if len(pts) < 3: continue
        c.add("WIPER", tube(pts, .0045, 6), "trim"); a = pts[len(pts) // 2] + Vector((0, .012, .008)); b = Vector((x0 + (.5 * (x1 - x0) - .22 * np.sign(x1 - x0)) * .2, pts[0].y + .05, pts[0].z - .035)); c.add("WIPER", tube([b, (a + b) / 2 + Vector((0, .008, .012)), a], .0055, 6), "trim")


def cage(c, roof, belt, y0=-.44, y1=.18, foot=.70, rear=(-1.28, .86), back=True):
    """Roll cage: hoop behind the seats, bars along the roof and down the pillars, stays to the rear. roof, belt = half width and height there."""
    (xr, zr), (xb, zb) = roof, belt; b = []
    b.append(tube([(-xb, y0, .36), (-xb, y0, zb), (-xr, y0, zr), (xr, y0, zr), (xb, y0, zb), (xb, y0, .36)])); b.append(tube([(-xr, y1, zr - .01), (xr, y1, zr - .01)])); b.append(tube([(-xb, y0, .52), (xr, y0, zr - .04)], .017))
    for s in (-1, 1):
        b.append(tube([(s * xr, y0, zr), (s * xr, y1, zr - .01), (s * (xb + .02), foot, zb + .02), (s * (xb + .02), foot + .04, .40)])); b.append(tube([(s * (xb + .01), y0, .74), (s * (xb + .02), foot, .50)], .017)); b.append(tube([(s * (xb + .01), y0, .50), (s * (xb + .02), foot, .76)], .017))
        if back: b.append(tube([(s * xr, y0, zr - .02), (s * (xb - .10), rear[0], rear[1])]))
    S.merged(c, "INSIDE", b, "cage", smoothing=50)


def dashboard(c, x, y0, y1, z, low=.62):
    """Plain rally dashboard: a black shelf under the screen with a fascia and a switch panel in the middle."""
    prof = [(y0 + .03, low), (y0, z - .10), (y0 + .015, z - .03), (y0 + .06, z), (y1, z - .015), (y1, low)]; c.add("INSIDE", S.loft([[(s, a, b) for a, b in S.rounded(prof, .02, 4)] for s in (-x, -x + .02, x - .02, x)]), "black", smoothing=40); c.add("INSIDE", S.box((-.10, y0 - .035, low - .12), (.10, y0 + .05, z - .035)), "trim", bevel=.006)
    c.add("INSIDE", S.loft([[(a, y, b) for a, b in S.rounded([(-.48, z - .02), (-.20, z - .02), (-.22, h), (-.46, h)], .02, 4)] for y, h in ((y0 + .012, z + .035), (y0 + .12, z + .045), (y0 + .20, z + .004))]), "black", smoothing=40)


def rally(c, pins, guard=(1.05, 1.60, 1.88, 1.915), tow=((.36, 1.945, 1), (-.44, -1.79, -1)), vent=None, z_tow=.345):
    """What a works car has and a road car has not."""
    ray = S.surface(c, ("BODY",))
    for x, y in pins:
        for s in (-1, 1):
            p, n = ray((s * x, y, 2), (0, 0, -1))
            if p: z = p.z; c.add("PIN", S.disc(z - .004, z + .004, .021, s * x, y, 20, 2), "black", bevel=.002); c.add("PIN", S.disc(z + .002, z + .022, .0075, s * x, y, 14, 2), "chrome", bevel=.002)
    y = guard; c.add("GUARD", S.loft([[(-.44, a, z), (.44, a, z), (.44, a, z + .008), (-.44, a, z + .008)] for a, z in ((y[0], .215), (y[1], .215), (y[2], .275), (y[3], .315))]), "steel", bevel=.002)
    tow = [(*q, z_tow)[:4] for q in tow]
    for x, a, s, h in tow: c.add("TOW", S.box((x - .004, min(a + s * .012, a - s * .14), h - .014), (x + .004, max(a + s * .012, a - s * .14), h + .014)), "red")                             # strap that carries the ring
    for x, a, s, h in tow: c.add("TOW", S.prism([(a + s * (.030 + .026 * math.cos(t) * k), h + .026 * math.sin(t) * k) for k, w in ((1, np.linspace(0, 2 * math.pi, 25)), (.58, np.linspace(2 * math.pi, 0, 25))) for t in w], 0, x - .005, x + .005), "red", smoothing=50)
    if vent:
        y0, wide = vent; zs = [ray((0, y0 - d, 2), (0, 0, -1))[0].z for d in (0, .02, .09, .16, .23)]
        c.add("VENT", S.loft([[(x, y0 - d, z) for x, z in S.rounded([(-wide, t - .03), (wide, t - .03), (wide - .005, t + h), (-wide + .005, t + h)], .012, 3)] for d, h, t in zip((0, .02, .09, .16, .23), (.004, .030, .037, .028, .004), zs)]), "paint", bevel=.004); c.add("VENT_MOUTH", S.box((-wide + .025, y0 - .012, zs[0] + .004), (wide - .025, y0 + .002, zs[0] + .024)), "black")


def wheels(c, rim, mat="rim", radius=.207):
    """Tyres, brakes and flaps of the game's cars with the rims of the model. rim = pieces of the front wheels."""
    for s in (-1, 1): S.wheel(c, s, 12, "rim", dict(w=(.010, .016), x=(.034, .046, .064, .078, .080), nuts=5))
    for ob in [o for o in c.parts if o["name0"] in ("RIM", "SPOKES", "CENTRE", "CAP", "NUTS")]: c.parts.remove(ob); bpy.data.objects.remove(ob)
    for s, node in ((-1, "wheel_fl"), (1, "wheel_fr")):
        own = [p for p in rim if p[0][:, 0].mean() * s > 0]; every = np.concatenate([p[0] for p in own]); mid = (every.min(0) + every.max(0)) / 2; k = radius / (np.ptp(every[:, 2]) / 2); outer = np.abs(every[:, 0]).max()
        for p in own: c.add("SPOKES", mesh(p[0], p[1], lambda q: np.c_[s * ((np.abs(q[:, 0]) - outer) * k + S.WX + .092), (q[:, 1] - mid[1]) * k + S.WY, (q[:, 2] - mid[2]) * k + S.WR]), mat, node=node, smoothing=35)
    for ob in c.parts:                                                                                   # larger rim: the wall of the tyre starts further out
        if ob["name0"] == "TYRE":
            for v in ob.data.vertices:
                r = math.hypot(v.co.y - S.WY, v.co.z - S.WR)
                if r < .27: f = (.27 - (.27 - r) * .059 / .07) / r; v.co.y = S.WY + (v.co.y - S.WY) * f; v.co.z = S.WR + (v.co.z - S.WR) * f
    S.narrow_wheels(c, .98, .052)
    S.flaps(c); S.press(c)


def panes(c, src, key, edit):
    for p in src.pieces(key): lo, hi = p[2], p[3]; c.add("GLASS_" + ("FRONT" if lo[0] < 0 < hi[0] and hi[1] > .5 else "REAR" if lo[0] < 0 < hi[0] else ("DOOR" if hi[1] > .4 else "BACK") + ("_L" if hi[0] < 0 else "_R")), mesh(p[0], p[1], edit), "glass", kind="glass")


def audi(coupe=False):
    """quattro of 1983 (works car of Group B) or Coupe Quattro of 1988 (Group A: the same shell with slim arches)."""
    c = S.Car(); src = Source(os.path.join(HERE, "models", "quattro.npz")); base = moved(.0535); bump = "trim" if coupe else "paint"
    def edit(q):
        q = base(q)
        if coupe:
            x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; plain = .795 - .10 * np.maximum(z - .72, 0) - .055 * step(1.62, 2.02, y) - .03 * step(-1.75, -2.1, y); k = step(.40, .62, np.abs(y)) * (z > .22) * (z < .97) * (x > .70); q[:, 0] = np.sign(q[:, 0]) * np.where(x > plain, plain + (x - plain) * (1 - .72 * k), x)
        return q
    def put(name, p, mat, bm=None, **k): return c.add(name, bm or mesh(p[0], p[1], edit), mat, **k)
    for i, p in enumerate(src.pieces("Metal")): put("SPOILER_R" if i == 7 else "BODY", p, "trim" if i == 7 else bump if i in (2, 3, 6) else "paint", smoothing=60 if i == 7 else 32, bevel=.012 if i == 7 else 0, seg=3)
    # the lamps sit in the grille: room for bowls behind the panes
    HOLES = [(.383, .702)] if coupe else [(.383, .517), (.56, .702)]; z0, z1 = .632 + LIFT, .725 + LIFT
    for i, p in enumerate(src.pieces("Plastic")):
        if i in (0, 72): continue                                                                        # mirrors: round housings below
        if i == 9:
            bm = without(mesh(p[0], p[1], edit), lambda m: any(a - .001 < abs(m.x) < b + .001 for a, b in HOLES) and z0 - .001 < m.z < z1 + .001); put("GRILLE", p, "black", bm, smoothing=35)
        else: put("MOULDING" if i in (6, 73) else "TRIM", p, "lens_red" if 21 <= i <= 33 or 48 <= i <= 60 else "black" if i == 20 else "trim", smoothing=35)
    pane = {}
    for i, p in enumerate(src.pieces("lambert4")):
        lo, hi = p[2], p[3]
        if hi[2] < .56 and lo[1] > 2.05: put("FOG", p, "lens_fog", kind="lamp")
        elif hi[1] < -2 and lo[2] > .7: put("TAIL_W", p, "lens_white", kind="lamp")                      # strip of clear glass between the amber and the red lamp
        elif lo[2] > .6 and len(p[1]) >= 60: q = edit(p[0]); pane[round(float(q[:, 0].mean()), 2)] = (q.min(0), q.max(0))
    for s in (-1, 1):
        own = sorted([v for k, v in pane.items() if k * s > 0], key=lambda v: abs(v[0][0] + v[1][0])); inner, outer = own
        xs = [(min(abs(inner[0][0]), abs(inner[1][0])), max(abs(outer[0][0]), abs(outer[1][0])))] if coupe else [(min(abs(a[0]), abs(b[0])), max(abs(a[0]), abs(b[0]))) for a, b in own]
        ya, yb = inner[1][1] - .002, outer[1][1] - .002; line = lambda x: float(np.interp(x, [.44, .64], [ya, yb]))
        for a, b in xs:
            q = [(s * x, line(x) if coupe else (ya if b < .54 else yb), z) for x, z in S.rounded([(a, z0), (b, z0), (b, z1), (a, z1)], .008, 3)]; lamp_box(c, q, .085, ((-.075, 0), (.075, 0)) if coupe else ((0, 0),))
    for i, p in enumerate(src.pieces("Under")):
        if i == 0: put("INSIDE", p, "under", without(mesh(p[0], p[1], edit), lambda m: m.y > 1.88 and m.z > .5))
    for i, p in enumerate(src.pieces("Orange")): put(f"IND_{i}", p, "lens_amber", kind="lamp", light="indicator" if i in (1, 2, 4, 5) else None)
    for p in src.pieces("lambert1"): put("REPEATER", p, "lens_amber", kind="lamp")
    for i, p in enumerate(src.pieces("material")): put("TAIL" if i in (0, 3) else "REFLEX", p, "lens_red", kind="lamp" if i in (0, 3) else "opaque", light="rear" if i in (0, 3) else None)
    for p in src.pieces("lambert5"):
        for a, b, mat, light in ((-.62, -.44, "lens_red", "brake"), (-.44, -.27, "lens_white", "reverse"), (-.27, .27, "trim", None), (.27, .44, "lens_white", "reverse"), (.44, .62, "lens_red", "brake")): put("TAIL_IN", p, mat, cut(mesh(p[0], p[1], edit), 0, a, b), kind="lamp" if light else "opaque", light=light)
    for p in src.pieces("Exhaust"): put("EXHAUST", p, "steel")
    for i, p in enumerate(src.pieces("Inside_Metal")):
        if len(p[1]) > 60 and i != 10: put("INSIDE", p, "black" if i != 2 else "under")
    panes(c, src, "Glass", edit)
    for i in range(4): x = (i - 1.5) * .052; n = 36; c.add("RING", S.loft([[(x + r * math.cos(math.tau * k / n), y, .720 + r * math.sin(math.tau * k / n)) for k in range(n)] for r, y in ((.036, 2.050), (.036, 2.060), (.029, 2.060), (.029, 2.050))], caps=False), "chrome")
    for s in (-1, 1): S.mirror(c, s, .500, 1.018, .765, "trim")
    S.fair(c, -1.98, 1.93, .655 if coupe else .835, .955)
    S.fair(c, .84, 1.98, -.60, .60, along=30, across=.004, near=.006, top=True)
    arches(c, bump)
    c.add("PLATE", S.box((-.255, -2.127, .728), (.255, -2.118, .812)), "plate", bevel=.002)
    dashboard(c, .655, .42, .74, .955); cage(c, (.475, 1.285), (.625, .93)); c.add("INSIDE", S.box((-.62, -1.95, .885), (.62, -1.22, .895)), "black")
    wiper(c, ((-.10, .985, -.52, 1.000), (.42, .985, -.02, 1.000))); rally(c, ((.50, 1.80),), vent=None if not coupe else (.02, .15), tow=((.40, 2.03, 1), (-.40, -2.12, -1)), z_tow=.395); S.antenna(c, .0, -.80, 1.375); door_plate(c, *((.16, .620)))
    wheels(c, [p for p in src.pieces("Rims") if p[2][1] > 0]); S.nuts(c, .064, .804, .820, 5); return c, dict(whole=True, roof=1.30, far=22000)


def m3():
    """BMW M3 of Prodrive, Group A 1988: the body of the road car as it is, without its seats."""
    c = S.Car(); src = Source(os.path.join(HERE, "models", "m3.npz")); edit = moved(.0655)
    def put(name, p, mat, bm=None, **k): return c.add(name, bm or mesh(p[0], p[1], edit), mat, **k)
    for i, p in enumerate(src.pieces("PAINT")): put("BODY" if i == 1 else "MIRROR" if i in (0, 14) else "SPOILER_R" if i == 2 else "SMALL", p, "paint", smoothing=32, hero=i in (0, 14))
    for i, p in enumerate(src.pieces("PLASTIC")): put("WIPER" if 12 <= i <= 53 and p[2][2] > .78 and i not in (5, 6, 7, 53, 55, 56) else "GRILLE" if i == 4 else "TRIM", p, "black" if i == 4 else "trim", smoothing=35)
    for i, p in enumerate(src.pieces("CHROME")): put("EXHAUST" if i in (2, 4) else "KIDNEY", p, "steel" if i in (2, 4) else "chrome", smoothing=40)
    for i, p in enumerate(src.pieces("EMBLEMS")):                                                        # roundels, and the M3 with its three stripes in the grille and on the tail
        if i in (0, 5): put("LETTERS", p, "chrome"); continue
        q = edit(p[0]); view = "back" if i in (2, 4) else "top" if i == 3 else "front"; R, U, _ = (np.array(v, float) for v in emblems.VIEW[view]); a, b = q @ R, q @ U; emblems.badge(c, put("ROUNDEL", p, "emblem"), "bmw" if i in (2, 3) else "stripes", view, (a.min() + a.max()) / 2, (b.min() + b.max()) / 2, np.ptp(a), np.ptp(b))
    for i, p in enumerate(src.pieces("BLACKOUT")): i in (6, 9, 10, 18, 22) or put("INSIDE", p, "under" if i == 0 else "black")
    for p in src.pieces("HEADLIGHT_REFLECTOR"): len(p[1]) > 200 and put("HEAD", p, "reflector", kind="lamp", light="head", smoothing=50)
    for p in src.pieces("LENS"):
        lo, hi = p[2], p[3]
        if hi[1] < 0:                                                                                    # tail lamp: indicator above the outer half, brake beside it, tail below with the reversing lamp inside
            m = .669 + LIFT; s = 1 if lo[0] > 0 else -1
            for a, b, z0, z1, mat, light in ((.555, .80, m, 2, "lens_amber", "indicator"), (.28, .555, m, 2, "lens_red", "brake"), (.42, .80, 0, m, "lens_red", "rear"), (.28, .42, 0, m, "lens_white", "reverse")): put("TAIL", p, mat, cut(cut(mesh(p[0], p[1], edit), 0, *sorted((s * a, s * b))), 2, z0, z1), kind="lamp", light=light)
        elif hi[2] < .5: put("IND_F", p, "lens_amber", kind="lamp", light="indicator")
        else: put("GLASS_HEAD", p, "lamp_glass", kind="glass"); q = edit(p[0]); m = (q.min(0) + q.max(0)) / 2; c.add("BULB", S.loft([[(m[0] + r * math.cos(a), q[:, 1].min() + y, m[2] + r * math.sin(a)) for a in np.linspace(0, math.tau, 14, endpoint=False)] for y, r in ((-.004, .010), (.006, .010), (.010, .006))]), "bulb", kind="lamp", light="head")
    for p in src.pieces("SIDE_MIRROR"): put("MIRROR_GLASS_" + ("L" if p[3][0] < 0 else "R"), p, "mirror", kind="mirror", hero=True)
    panes(c, src, "WINDOWS", edit)
    c.add("INSIDE", S.loft([[(x, y, z) for x, z in ((-.70, .90), (-.70, .37), (.70, .37), (.70, .90), (.69, .90), (.69, .38), (-.69, .38), (-.69, .90))] for y in (-1.25, .80)]), "under"); c.add("INSIDE", S.box((-.64, -1.24, .38), (.64, -1.22, .92)), "black"); c.add("INSIDE", S.box((-.62, -1.72, .905), (.62, -1.22, .915)), "black")
    y = S.surface(c, ("BODY",))((.15, -3, .715), (0, 1, 0))[0].y; c.add("PLATE", S.box((-.255, y - .010, .668), (.255, y - .002, .768)), "plate", bevel=.002)
    dashboard(c, .635, .42, .70, .945); cage(c, (.475, 1.300), (.615, .92)); rally(c, ((.50, 1.62),), vent=(.02, .15), tow=((.36, 1.965, 1), (-.40, -2.17, -1)), z_tow=.36); S.antenna(c, .0, -.80, 1.392); door_plate(c, .06, .600, skin=("BODY", "TRIM"))
    wheels(c, [p for p in src.pieces("RIM") if p[2][1] > 0 and len(p[1]) > 1000]); S.nuts(c, 0, .794, .826, 0, lock=.036); return c, dict(whole=True, roof=1.32, far=22000)


CARS = dict(m3=m3, quattro=audi, coupe=lambda: audi(True))
