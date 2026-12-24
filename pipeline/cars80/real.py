"""Cars whose body is a finished model with a free licence instead of a drawn one (drawn.py). Delta: "Lancia Delta HF Integrale Evo 2" by TARANTULA (sketchfab.com/begemot.988888), CC BY 4.0 (CREDITS.md), a road car of 1993, changed here into the Group A car of 1988.
    python pipeline/cars80/real.py "Integrale HF.blend" pipeline/cars80/models/delta.npz          once: takes the parts out of the author's file, in car space (X right, Y forward, Z up)
After that build.py makes the car like every other one. Such a car has its own seats, cage, dashboard and windscreen (`whole` in the pack): the shared cabin is only drawn from the seat."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import bpy, bmesh, numpy as np
import shape as S

LIFT = .05                                                                                               # larger gravel tyres and longer springs: the body stands higher than that of the road car


def extract(src, dst):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False; bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in ("Body", "Detail", "Black", "Glass", "Light Front", "Light glass", "Exhaust", "Heating threads", "Number Plate", "rim F.002"):
        o = bpy.data.objects[n]; me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) * [-1, -1, 1]
        q, w = np.unique(np.round(co, 5), axis=0, return_inverse=True); w = w.ravel(); e = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = w[e.reshape(-1, 2)]; k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(q),) * 2), False)
        li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); li = w[li]; st = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_start", st); key = n.replace(" ", "_").replace(".", "_"); out[key + "_v"] = q.astype(np.float32); out[key + "_i"] = li.astype(np.int32); out[key + "_s"] = st.astype(np.int32); out[key + "_c"] = lab[li[st]].astype(np.int16)
    os.makedirs(os.path.dirname(dst), exist_ok=True); np.savez_compressed(dst, **out)


def extract_glb(src, dst, scale, rise, ahead, leave=""):
    """The same from the files that glb.mjs wrote (nose towards +Z, up +Y). rise, ahead: what is added to the heights and to the places along the car (m), so that the wheels stand at the right height with the middle between the axles at 0. leave: materials that are not wanted."""
    import json
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    b = np.fromfile(src + ".bin", np.float32); V, F = {}, {}
    for p in json.load(open(src + ".json"))["list"]:
        m = p["mat"]
        if m in leave.split(","): continue
        q = b[p["v"][0]:sum(p["v"])].reshape(-1, 3).astype(float) * scale; n = sum(len(a) for a in V.get(m, [])); V.setdefault(m, []).append(np.c_[-q[:, 0], q[:, 2] + ahead, q[:, 1] + rise]); F.setdefault(m, []).append(b[p["i"][0]:sum(p["i"])].astype(int).reshape(-1, 3) + n)
    out = {}
    for m in V:
        q, w = np.unique(np.round(np.concatenate(V[m]), 4), axis=0, return_inverse=True); f = w.ravel()[np.concatenate(F[m])]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; e = np.concatenate([f[:, :2], f[:, 1:]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(q),) * 2), False)
        key = m.replace(" ", "_").replace("BMW_E30_M3_", ""); out.update({key + "_v": q.astype(np.float32), key + "_i": f.ravel().astype(np.int32), key + "_s": (np.arange(len(f)) * 3).astype(np.int32), key + "_c": lab[f[:, 0]].astype(np.int16)})
    os.makedirs(os.path.dirname(dst), exist_ok=True); np.savez_compressed(dst, **out)


class Source:
    """Parts of a model: every loose piece is asked for by its place."""
    def __init__(self, f): self.z = np.load(f)
    def pieces(self, key):
        v, i, s, c = (self.z[f"{key}_{k}"] for k in "visc"); e = np.append(s[1:], len(i)); polys = [i[a:b] for a, b in zip(s, e)]
        for k in np.unique(c):
            p = [polys[j] for j in np.nonzero(c == k)[0]]; u, w = np.unique(np.concatenate(p), return_inverse=True); q = v[u].astype(float); n = np.cumsum([0] + [len(a) for a in p]); yield q, [w[a:b] for a, b in zip(n, n[1:])], q.min(0), q.max(0)


def mesh(v, polys, edit=None):
    bm = bmesh.new(); V = [bm.verts.new(p) for p in (edit(v) if edit else v)]
    for p in polys:
        if len(set(p)) > 2:
            try: bm.faces.new([V[i] for i in p])
            except ValueError: pass                                                                      # the same face twice
    bm.normal_update(); return bm


def delta(narrow=False):
    """narrow = the HF 4WD of 1987 and early 1988: arches that hardly stand out, plain bonnet."""
    c = S.Car(); src = Source(os.path.join(HERE, "models", "delta.npz")); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    def edit(q):
        """From the car of 1993 to the one of 1988."""
        q = q.copy(); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        bonnet = step(.80, .95, y) * step(1.95, 1.75, y) * step(.70, .60, x) * (z > .70); line = np.interp(y, [.80, 1.0, 1.4, 1.75, 1.95], [.885, .872, .832, .785, .755]) - .02 * (x / .66) ** 2; q[:, 2] -= bonnet * np.maximum(z - line, 0) * .55                        # the bulge came with the sixteen valves
        if narrow: q[:, 0] = np.sign(q[:, 0]) * np.where(x > .775, .775 + (x - .775) * .45, x)
        if q[:, 1].max() < -1.4 and q[:, 2].max() < .60: q[:, 1] = np.maximum(y - .035 * step(.50, .75, x) * step(-1.60, -1.80, y), min(y.min(), -1.895))          # rear bumper: fuller at the corners
        if q[:, 1].max() > 1.5: w = step(.35, .70, x) * step(1.40, 1.75, y) * step(.46, .24, z); q[:, 2] += .055 * w            # the front bumper rises to its corners
        q[:, 2] += .026 * step(1.05, .85, np.abs(y)) * step(.42, .24, z) * (x > .45); q[:, 2] -= .040 * step(-1.12, -1.40, y) * step(1.12, 1.27, z)          # sill a little higher, edge of the roof over the tailgate lower (photograph of the RAC Rally)
        q[:, 2] += LIFT; return q
    def mirror(q): q = edit(q); x = np.abs(q[:, 0]); q[:, 0] = np.sign(q[:, 0]) * np.where(x > .69, .69 + (x - .69) * 2.1, x); q[:, 1] -= .095; q[:, 0] = np.sign(q[:, 0]) * (.690 + (np.abs(q[:, 0]) - .690) * .90); q[:, 2] = .905 + (q[:, 2] - .905) * .90; return q                                     # wider than those of the small car the author took
    def put(name, piece, mat, **k): c.add(name, mesh(piece[0], piece[1], k.pop("edit", edit)), mat, **k)
    for p in src.pieces("Body"):
        lo, hi = p[2], p[3]
        if lo[2] > 1.10 and hi[1] < -1.1: continue                                                       # roof wing and its feet: 1991 and later
        if lo[1] > 1.85 and lo[2] > .55: continue                                                         # frame of the night lamps
        side = hi[0] < 0 or lo[0] > 0; small = max(hi - lo) < .2
        if side and .7 < lo[1] < .8 and hi[1] > 1.8:                                                     # front wing: the arch of 1988 is a blister with a sharp upper edge that bows over the wheel; later cars have a broad level shoulder
            bm = mesh(p[0], p[1], lambda q: q)
            top = lambda y: float(np.interp(y, *bow)); ys = np.linspace(.76, 1.90, 39); bow = ([.76, .90, 1.05, 1.23, 1.42, 1.60, 1.75, 1.90], [.632, .669, .692, .706, .701, .668, .640, .616]); bow = (ys, np.convolve(np.pad(np.interp(ys, *bow), 3, mode="edge"), np.ones(7) / 7, "valid")); rise = .034
            def cut(faces, co, no): bmesh.ops.bisect_plane(bm, geom=list({g for f in faces for g in (*f.verts, *f.edges)}) + faces, dist=1e-5, plane_co=co, plane_no=no)
            high = lambda f: max(v.co.z for v in f.verts) > .50
            for y in ys[1:-1]: cut([f for f in bm.faces if high(f)], (0, y, 0), (0, 1, 0))
            for up in (-.012, 0, rise * .25, rise * .5, rise * .75, rise, rise + .012):                                       # lines that follow the bow
                for a, b in zip(ys, ys[1:]): cut([f for f in bm.faces if high(f) and a < f.calc_center_median().y < b], (0, a, top(a) + up), (0, top(a) - top(b), b - a))
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            for v in bm.verts:
                x, y, z = abs(v.co.x), v.co.y, v.co.z; plain = float(np.interp(y, [.80, 1.1, 1.3, 1.5, 1.6, 1.7, 1.8, 1.9], [.732, .731, .728, .721, .711, .697, .678, .657])) + .20 * max(.80 - z, 0); t = min(max((z - top(y)) / rise, 0), 1); w = (1 - (1 - t) ** 1.6) * float(step(.78, 1.02, y))
                if z > .50 and x > .60: v.co.x = math.copysign(min(x, x + (plain - x) * w), v.co.x)
            for v, q in zip(bm.verts, edit(np.array([v.co[:] for v in bm.verts]))): v.co = q
            c.add("BODY", bm, "paint", smoothing=30); continue
        if .85 < lo[1] < .95 and lo[0] < -.6 < .6 < hi[0]:                                               # bonnet: closed where the later car has louvres (see Detail)
            bm = mesh(p[0], p[1]); gone = [e for e in bm.edges if e.is_boundary and all(1.57 < v.co.y < 1.72 and abs(v.co.x) < .62 and v.co.z > .78 and (narrow or abs(v.co.x) > .45) for v in e.verts)]
            lid = bmesh.ops.triangulate(bm, faces=bmesh.ops.holes_fill(bm, edges=gone, sides=0)["faces"])["faces"]; bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in lid if f.normal.z < 0]); bm.normal_update()
            for v, q in zip(bm.verts, edit(np.array([v.co[:] for v in bm.verts]))): v.co = q
            c.add("BODY", bm, "paint", smoothing=30); continue
        if side and small and lo[2] > .8:                                                                  # housing of the door mirror: the author's has too few faces to be round, so a new one stands behind the same glass
            m = 1 if lo[0] > 0 else -1; ring = S.rounded([(.669, .892), (.892, .888), (.902, 1.000), (.669, 1.012)], .026, 7); foot = np.array([.690, .905]); shell = [(y, [foot + (np.array(q) - foot) * k for q in ring]) for y, k in ((.552, .985), (.556, 1), (.580, .990), (.605, .950), (.630, .875), (.653, .760), (.672, .610), (.685, .430), (.691, .230))]; shell = [(y - .045, [foot + (np.array(q) - foot) * .90 for q in r]) for y, r in shell]
            c.add("MIRROR", S.loft([[(m * x, y, z) for x, z in (q if m > 0 else q[::-1])] for y, q in shell]), "black" if narrow else "paint", smoothing=75, hero=True); continue
        put("BODY", p, "paint", smoothing=30)
    for p in src.pieces("Detail"):
        lo, hi = p[2], p[3]; mid = (lo + hi) / 2
        if hi[0] - lo[0] < .3 and lo[2] < .13 and hi[2] > .4: continue                                   # mud flaps: those of the game swing
        if hi[1] > 1.95 and lo[2] > .58: continue                                                        # night lamps
        if lo[2] > 1.15 and hi[1] < -1.1 and hi[0] - lo[0] < .1: continue                                  # feet of the wing
        if lo[1] > 1.5 and hi[1] < 1.72 and lo[2] > .78 and (narrow or hi[0] - lo[0] < .2): continue       # small louvres beside the pins came later, the HF 4WD has none in the middle either
        if hi[0] - lo[0] > .7 and 1.0 < lo[1] < 1.1 and hi[1] < 1.25 and lo[2] > .85:                     # outlet across the bonnet: bars of a millimetre broke up into dashes before the eyes of the driver, one dark panel does not
            bm = bmesh.new(); [bm.verts.new(q) for q in edit(p[0])]; got = bmesh.ops.convex_hull(bm, input=bm.verts[:])["geom_interior"]; bmesh.ops.delete(bm, geom=[g for g in got if isinstance(g, bmesh.types.BMVert)], context="VERTS"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); c.add("VENT", bm, "black", smoothing=30); continue
        if min(abs(lo[0]), abs(hi[0])) > .5 and lo[1] < -1.3 and -.95 < hi[1] < -.88 and lo[2] > .8:                                      # louvred panel behind the rear windows: on the works cars a plain sheet in the colour of the body
            bm = bmesh.new(); [bm.verts.new(q) for q in edit(p[0])]; got = bmesh.ops.convex_hull(bm, input=bm.verts[:])["geom_interior"]; bmesh.ops.delete(bm, geom=[g for g in got if isinstance(g, bmesh.types.BMVert)], context="VERTS"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); c.add("PILLAR", bm, "paint", smoothing=30); continue
        if narrow and hi[0] < -.7 and lo[1] < -1.5 and hi[1] < -1.5 and lo[2] > .7 and hi[2] < .9: continue          # filler of the road car: the works HF 4WD has it high on the right pillar
        if hi[0] - lo[0] > 1.2 and .28 < lo[1] < .33 and hi[1] < .92: put("TRIM", p, "trim", smoothing=30, edit=lambda q: edit(q) * [1.004, 1, 1] + [0, .0020, .0028]); continue     # rubber of the windscreen: the author let it lie in the edge of the sheet, from afar the two showed in turns
        put("WIPER" if lo[2] > .90 and lo[1] > .75 and hi[1] < 1.0 else "TRIM", p, "black" if lo[2] < .9 and hi[1] > 1.0 and hi[2] > .8 else "trim", smoothing=30, edit=mirror if min(abs(lo[0]), abs(hi[0])) > .66 and lo[1] > .55 and hi[2] > .95 else edit)
    for p in src.pieces("Black"):
        lo, hi = p[2], p[3]; mid = (lo + hi) / 2
        if lo[1] > 1.55 and hi[1] < 1.73 and lo[2] > .78 and (narrow or hi[0] - lo[0] < .2): continue       # backing of the louvres that are gone
        if hi[1] < .22 and lo[1] > -.29 and lo[2] > .46 and hi[2] < 1.14 or abs(mid[0]) > .1 and lo[1] > .36 and hi[1] < .63 and lo[2] > .6: continue                    # seats and steering wheel: those of the crew are there
        if len(p[1]) < 3 and hi[1] < -1.1 and lo[2] > 1.27: put("TRIM", p, "paint", smoothing=30, edit=edit); continue     # backing of four slits over the tailgate: dark, from afar they showed as a broken line
        put("INSIDE", p, "under" if lo[2] < .35 else "trim" if hi[2] > 1.2 and len(p[0]) > 60 and lo[1] < -.2 else "black", smoothing=35, edit=mirror if min(abs(lo[0]), abs(hi[0])) > .64 and lo[1] > .55 and hi[2] > .95 else edit)
    n = 0
    for p in src.pieces("Glass"):
        lo, hi = p[2], p[3]; name = "FRONT" if lo[1] > .25 else "REAR" if hi[1] < -1.1 else ("DOOR" if hi[1] > .5 else "BACK") + ("_L" if hi[0] < 0 else "_R"); put("GLASS_" + name, p, "glass", kind="glass"); n += 1
        if name == "FRONT":                                                                              # sun strip: the uppermost part of the screen once more, a touch in front of it
            bm = mesh(p[0], p[1], edit); z = p[3][2] + LIFT - .088; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True); bm.normal_update()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < .15], context="FACES")
            for v in bm.verts: v.co += v.normal * .002
            c.add("STRIP", bm, "strip")
    for p in src.pieces("Light_glass"):
        lo, hi = p[2], p[3]; mid = (lo + hi) / 2; w = hi - lo; s = "L" if mid[0] < 0 else "R"
        if hi[1] < -1.5 and w[0] > .1:                                                                   # tail lamps: indicator on top, brake, tail and reversing lamp
            for a, b, mat, light, nm in ((.77, 2, "lens_amber", "indicator", "IND"), (.665, .77, "lens_red", "brake", "BRAKE"), (0, .665, "lens_red", "rear", "TAIL")):
                bm = mesh(p[0], p[1], edit)
                for z, up in ((a, 1), (b, -1)): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, z + LIFT), plane_no=(0, 0, up), clear_inner=True)
                c.add(f"{nm}_{s}", bm, mat, kind="lamp", light=light)
        elif hi[1] < -1.5: put("REFLEX", p, "lens_red")
        elif mid[1] > 2.0: continue
        elif mid[2] > .6 and w[0] > .1 and mid[1] > 1.8: put("GLASS_HEAD", (lambda q, m, k: (m + (q - m) * k, *p[1:]))(p[0], mid, 1.12 if abs(mid[0]) > .52 else .90), "lamp_glass", kind="glass")
        elif mid[1] > 1.8 and mid[2] < .38: put("FOG", p, "lens_fog", kind="lamp")
        elif mid[1] > 1.8 and mid[2] < .6:
            put("BLANK", p, "black"); put("IND_F", (lambda q: (np.c_[np.sign(q[:, 0]) * (.435 + (np.abs(q[:, 0]) - .596) * 1.65), np.maximum(q[:, 1], 1.93) + .026, q[:, 2]], *p[1:]))(p[0]), "lens_amber", kind="lamp", light="indicator")                       # further in than on the later car
        elif mid[1] < 1.5: continue                                                                      # small round repeaters: see below
    for p in src.pieces("Light_Front"):
        lo, hi = p[2], p[3]
        if hi[1] < .7 and hi[2] > .9: put("MIRROR_GLASS_" + ("L" if hi[0] < 0 else "R"), p, "mirror", kind="mirror", hero=True, edit=mirror)
        elif lo[2] > .55 and lo[1] > 1.8 and hi[1] < 1.95 and hi[2] < .8:                                  # bowls and bulbs of the head lamps, behind the glass
            mid = (lo + hi) / 2; bowl = hi[0] - lo[0] > .1; m = np.array([math.copysign(.59 if abs(mid[0]) > .52 else .45, mid[0]), mid[1], .68]); k = 1.12 if abs(mid[0]) > .52 else .90; put("HEAD" if bowl else "BULB", (m + (p[0] - m) * [k, 1, k], *p[1:]), "reflector" if bowl else "bulb", kind="lamp", light="head")
    for p in src.pieces("Exhaust"): put("EXHAUST", p, "steel")
    for p in src.pieces("Heating_threads"): put("THREADS", p, "trim")
    for p in src.pieces("Number_Plate"):
        if p[3][0] - p[2][0] > .4: put("PLATE", p, "plate")
    c.add("COWL", S.loft([[(-.70, .70, .850), (.70, .70, .850), (.70, .70, .862), (-.70, .70, .862)], [(-.66, .96, .885), (.66, .96, .885), (.66, .96, .897), (-.66, .96, .897)]]), "black", hero=True)                    # closes the way from the bonnet to the screen of the shared cabin; from outside it lies under the dashboard
    for s in (-1, 1):
        at, lean = (.791, .11) if narrow else (.811, .245); bm = S.prism(S.rounded([(.875, .688), (.985, .690), (.985, .724), (.875, .722)], .006, 3), 0, s * (at - .014), s * (at + .010))                                             # flat on the wing, which widens towards the wheel
        for v in bm.verts: v.co.x += s * lean * (v.co.y - .93)
        c.add("REPEATER", bm, "lens_amber", bevel=.003)
    if narrow:                                                                                           # two raised outlets in the bonnet in place of one flush grille, open towards the screen
        for s in (-1, 1): c.add("OUTLET", S.loft([[(s * x, y, z) for x, z in S.rounded([(.05, h - .03), (.38, h - .03), (.375, h), (.055, h)], .010, 3)][::s] for y, h in ((1.19, .930), (1.12, .944), (1.03, .954))]), "paint", bevel=.003, hero=True); c.add("OUTLET_IN", S.loft([[(s * x, y, z) for x, z in [(.072, h - .02), (.358, h - .02), (.358, h), (.072, h)][::s]] for y, h in ((1.125, .9455), (1.026, .9565), (1.022, .945))]), "black", hero=True)
        at = np.array([.6685, -1.4575, 1.050]); up = np.array([-.059, -.028, .098]); up /= np.linalg.norm(up); n = np.cross(np.array([.011, .121, .003]), up); n /= np.linalg.norm(n); side = np.cross(up, n); turn = [i * math.tau / 28 for i in range(28)]          # filler, read off the photograph of the RAC Rally
        c.add("FILLER", S.loft([[tuple(at + n * h + (up * math.sin(a) + side * math.cos(a)) * r) for a in turn] for r, h in ((.047, -.01), (.047, .008), (.041, .013))]), "black", smoothing=40); c.add("FILLER", S.loft([[tuple(at + n * h + (up * math.sin(a) + side * math.cos(a)) * r) for a in turn] for r, h in ((.029, .010), (.028, .020), (.022, .023))]), "chrome", smoothing=40)
    # what a works car has and a road car has not: flap on the roof, pins of the bonnet, sump guard, towing eyes, a wide tail pipe
    top = 1.372; narrow or c.add("VENT", S.loft([[(x, y, z) for x, z in S.rounded([(-.17, top - .05), (.17, top - .05), (.165, h), (-.165, h)], .012, 3)] for y, h in ((.02, top - .015), (.0, top + .020), (-.07, top + .026), (-.14, top + .021), (-.21, top + .006))]), "paint", bevel=.004); narrow or c.add("VENT_MOUTH", S.box((-.145, .008, top - .004), (.145, .022, top + .012)), "black")
    for s in (-1, 1): c.add("PIN", S.disc(.826, .841, .021, s * .50, 1.72, 20, 2), "black", bevel=.002); c.add("PIN", S.disc(.836, .858, .0075, s * .50, 1.72, 14, 2), "chrome", bevel=.002)
    c.add("GUARD", S.loft([[(-.44, y, z), (.44, y, z), (.44, y, z + .008), (-.44, y, z + .008)] for y, z in ((1.05, .215), (1.60, .215), (1.88, .275), (1.915, .315))]), "steel", bevel=.002)
    for x, y, s in ((.36, 1.945, 1), (-.44, -1.79, -1)): c.add("TOW", S.prism([(y + s * (.030 + .026 * math.cos(t) * k), .345 + .026 * math.sin(t) * k) for k, w in ((1, np.linspace(0, 2 * math.pi, 25)), (.58, np.linspace(2 * math.pi, 0, 25))) for t in w], 0, x - .005, x + .005), "red", smoothing=50)
    # grille of 1988: a frame of bright metal with two halves, a thin red line inside, upright bars
    z0, z1, y = .572 + LIFT, .748 + LIFT, 1.905; half = lambda s, d: S.rounded([(s * (.030 + d), z1 - d), (s * (.052 + d), z0 + d), (s * (.352 - d), z0 + d), (s * (.352 - d), z1 - d)][::s], .02, 4); outer = S.rounded([(-.366, z0 - .014), (.366, z0 - .014), (.366, z1 + .014), (-.366, z1 + .014)], .024, 4); slope = lambda bm: [setattr(v.co, "y", v.co.y - .10 * (v.co.z - z0)) for v in bm.verts] and bm
    ob = c.add("GRILLE_FRAME", S.prism(outer, 1, y - .05, y + .012), "chrome"); S.boolean(ob, [S.prism(half(s, 0), 1, y - .1, y + .1) for s in (-1, 1)]); [setattr(v.co, "y", v.co.y - .10 * (v.co.z - z0)) for v in ob.data.vertices]; b = ob.modifiers.new("b", "BEVEL"); b.width = .003; b.segments = 2; b.limit_method = "ANGLE"
    bars = []
    for s in (-1, 1):
        c.add("GRILLE_LINE", slope(S.loft([[(a, y + o, h) for a, h in half(s, d)] for d, o in ((0, -.004), (0, .006), (.005, .006), (.005, -.004))], caps=False)), "red"); c.add("GRILLE_BACK", slope(S.prism(half(s, -.004), 1, y - .040, y - .036)), "black")
        for x in np.arange(.045, .345, .0125): bars.append(S.box((min(s * x, s * (x + .005)), y - .036, z0 + max(0, .052 - x) / .022 * (z1 - z0) if x < .052 else z0), (max(s * x, s * (x + .005)), y - .008, z1)))
    for t in bars: slope(t)
    S.merged(c, "GRILLE_BARS", bars, "trim")
    # wheels: tyre, brake and hub of the game's cars, the rim of the model on both axles
    for s in (-1, 1): S.wheel(c, s, 12, "rim", dict(w=(.010, .016), x=(.034, .046, .064, .078, .080), nuts=5))
    rim = [p for p in src.pieces("rim_F_002")]; every = np.concatenate([p[0] for p in rim]); mid = (every.min(0) + every.max(0)) / 2; k = .207 / (np.ptp(every[:, 2]) / 2); outer = max(abs(every[:, 0]).max(), 0); left = every[:, 0].mean() < 0
    for ob in [o for o in c.parts if o["name0"] in ("RIM", "SPOKES", "CENTRE", "CAP", "NUTS")]: c.parts.remove(ob); bpy.data.objects.remove(ob)
    for s, node in ((-1, "wheel_fl"), (1, "wheel_fr")):
        def on(q): q = q.copy(); x = (np.abs(q[:, 0]) - outer) * k + S.WX + .092; r = (q[:, 1:] - mid[1:]) * k; return np.c_[s * x, r[:, 0] * (1 if (s < 0) == left else -1) + S.WY, r[:, 1] + S.WR]
        for p in rim:
            bm = mesh(p[0], p[1], on)
            if (s < 0) != left: pass                                                                     # turned by x and y: no mirror image, the faces keep their side
            c.add("SPOKES", bm, "rim", node=node, smoothing=35)
    for ob in c.parts:                                                                                   # larger rim: the wall of the tyre starts further out
        if ob["name0"] == "TYRE":
            for v in ob.data.vertices:
                r = math.hypot(v.co.y - S.WY, v.co.z - S.WR)
                if r < .27: f = (.27 - (.27 - r) * .059 / .07) / r; v.co.y = S.WY + (v.co.y - S.WY) * f; v.co.z = S.WR + (v.co.z - S.WR) * f
    S.narrow_wheels(c, .98, .052)
    S.flaps(c); S.press(c)
    S.nuts(c, .049, .796, .814, 4 if narrow else 5); S.fair(c, .74, 1.84, .70, .96, along=15, across=.02, near=.03, gap=.009, fine=.045)                 # the arches of the Evo were pushed in above: that left ripples in the wings
    for ob in c.parts:                                                                                   # stands a little nose down, like the works cars under way: measured against the photograph of the RAC Rally
        if ob["node"] == "body" and ob["name0"] not in ("WELL", "WELLSIDE", "STRUT"):
            for v in ob.data.vertices: v.co.z -= .0140 * v.co.y
    return c, dict(whole=True, narrow=narrow, roof=1.30, far=22000, tyre="MICHELIN")


CARS = dict(delta=delta, hf4wd=lambda: delta(True))
if __name__ == "__main__" and len(sys.argv) > 2: extract(*sys.argv[1:3]) if len(sys.argv) < 6 else extract_glb(*sys.argv[1:3], *map(float, sys.argv[3:6]), *sys.argv[6:])
