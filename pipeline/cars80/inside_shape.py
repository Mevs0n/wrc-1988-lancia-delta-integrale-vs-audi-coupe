"""Inside of a works Lancia Delta HF Integrale (Group A, 1988) from numbers: painted shell, roll cage, the moulded dashboard of the road car with a panel of round instruments, switches, trip meter, doors, floor. Used by inside.py.
Car space as in shape.py. Windscreen, side windows, driver, seats, steering wheel and the axes of the levers stay where the game has them. Sources and guesses: docs/car_inside.md."""
import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import shape as S

HERE = os.path.dirname(os.path.abspath(__file__)); RAIN = os.path.join(HERE, "..", "..", "public", "assets", "rain")
SILL, ROOF = .90, 1.452                                                                                 # lower edge of the side windows, skin of the roof
def wall(z): return .7635 - .249 * max(z - SILL, 0)                                                     # half the width of the cabin at height z

# ---------------------------------------------------------------- small helpers
def tube(path, r, n=16, closed=False, caps=True, squash=1.0):
    """Round bar along a path of points; bends are given as many points."""
    P = [Vector(p) for p in path]; m = len(P); T = [((P[(i + 1) % m] - P[i - 1]) if closed or 0 < i < m - 1 else (P[1] - P[0]) if i == 0 else (P[-1] - P[-2])).normalized() for i in range(m)]; u = T[0].orthogonal().normalized(); rings = []
    for i, (p, t) in enumerate(zip(P, T)):
        if i: u = (T[i - 1].rotation_difference(t) @ u); u = (u - t * u.dot(t)).normalized()
        v = t.cross(u); k = 1 / max(math.cos(min((P[i] - P[i - 1]).angle(P[(i + 1) % m] - P[i]) / 2 if 0 < i < m - 1 else 0, 1)), .5); rings.append([tuple(p + (u * math.cos(a) + v * math.sin(a) * squash) * r * (k ** .5)) for a in (2 * math.pi * j / n for j in range(n))])
    if closed: rings.append(rings[0]); return S.loft(rings, caps=False)
    return S.loft(rings, caps=caps)

def bend(points, r, n=6):
    """Corners of a path made round with radius r."""
    P = [Vector(p) for p in points]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d, e = (a - b).normalized(), (c - b).normalized(); w = d.angle(e) / 2; t = min(r / math.tan(w), .48 * (a - b).length, .48 * (c - b).length); s, f = b + d * t, b + e * t; out += [s * (1 - k) ** 2 + b * 2 * k * (1 - k) + f * k * k for k in np.linspace(0, 1, n)]
    return out + [P[-1]]

def turned(at, axis, profile, n=32, start=None):
    """Turned part: profile = [(radius, height along axis)]."""
    at, w = Vector(at), Vector(axis).normalized(); u = Vector(start).normalized() if start else w.orthogonal().normalized(); v = w.cross(u); bm = S.loft([[tuple(at + (u * math.cos(a) + v * math.sin(a)) * max(r, 1e-5) + w * h) for a in (2 * math.pi * j / n for j in range(n))] for r, h in profile]); return bm

def frame(at, x, n):
    """Matrix of a flat place: x to the right, y up on it, z out of it."""
    n = Vector(n).normalized(); x = Vector(x); x = (x - n * x.dot(n)).normalized(); y = n.cross(x); return Matrix.Translation(at) @ Matrix((x, y, n)).transposed().to_4x4()

def on(M, bm): bm.transform(M); return bm

def plate(w, h, d, r=.006, n=4, hole=None): return S.prism(S.rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, n), 2, 0, d)

def flat(outer, holes, to3d, cuts=()):
    """Sheet with holes: outlines in two dimensions, to3d puts a point into space; cuts = values of the second coordinate where the sheet has a crease."""
    loops = [outer, *holes]; pts = [p for l in loops for p in l]; tri = tessellate_polygon([[Vector((*p, 0)) for p in l] for l in loops]); bm = bmesh.new(); V = [bm.verts.new((*p, 0)) for p in pts]
    for t in tri:
        try: bm.faces.new([V[i] for i in t])
        except ValueError: pass
    for c in cuts: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, c, 0), plane_no=(0, 1, 0))
    for v in bm.verts: v.co = to3d(v.co.x, v.co.y)
    bm.normal_update(); return bm

def face_to(bm, p):
    """Turns the faces of an open sheet so that they look at the point p."""
    bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(Vector(p) - f.calc_center_median()) < 0]); bm.normal_update(); return bm

def ring(loop, out, depth, inward=0.0):
    """Frame around a window: from the edge of the glass outwards by `out`, towards the inside of the car by `depth`."""
    P = [Vector(p) for p in loop]; m = len(P); c = sum(P, Vector()) / m; n = sum(((P[i] - c).cross(P[(i + 1) % m] - c) for i in range(m)), Vector()).normalized(); n = n if n.dot(Vector((0, -.2, 1.1)) - c) > 0 else -n; rows = []
    for i in range(m):
        t = (P[(i + 1) % m] - P[i - 1]).normalized(); o = t.cross(n); o = o if o.dot(P[i] - c) > 0 else -o; rows.append((P[i], o))
    prof = [(-inward, 0), (-inward, depth * .7), (-inward + .004, depth), (out - .004, depth), (out, depth * .6), (out, -.004)]
    return S.loft([[tuple(p + o * a + n * h) for a, h in prof] for p, o in rows] + [[tuple(rows[0][0] + rows[0][1] * a + n * h) for a, h in prof]], close=False, caps=False)

def boundary(v, tri):
    """Border of a pane as one closed path, thinned out."""
    q, w = np.unique(np.round(v, 4), axis=0, return_inverse=True); t = w.ravel()[tri]; e = {}
    for a, b, c in t:
        for i, j in ((a, b), (b, c), (c, a)): e[(i, j)] = 1
    nxt = {i: j for i, j in e if (j, i) not in e}; s = next(iter(nxt)); path = [s]
    while nxt[path[-1]] != s and len(path) < 9999: path.append(nxt[path[-1]])
    P = q[path]; keep = [0]
    for i in range(1, len(P)):
        a, b = P[keep[-1]], P[(i + 1) % len(P)]; d = b - a; l = np.linalg.norm(d); far = np.linalg.norm(np.cross(P[i] - a, d)) / max(l, 1e-9)
        if far > .0006 or np.linalg.norm(P[i] - a) > .12: keep.append(i)
    return P[keep]

def windows(glass):
    """Outlines of windscreen (from the glass of the rain) and side windows."""
    import pack as PK
    meta, arr = PK.read_pack(glass); n = next(x for x in meta["nodes"] if x["name"] == "WS_GLASS"); d = n["draws"][0]; i = arr["ib"][d["first"]:d["first"] + d["count"]].astype(int); b = arr["vb"].reshape(-1, 20).view(np.uint8)[i]; v = np.array(n["lo"]) + b[:, :6].copy().view(np.uint16).reshape(-1, 3) / 65535 * np.array(n["size"]); out = dict(front=boundary(v, np.arange(len(v)).reshape(-1, 3)), glass=v)
    p = json.load(open(os.path.join(RAIN, "panes.json"))); V = np.array(p["vertices"]).reshape(-1, p["stride"]); T = np.array(p["indices"]).reshape(-1, 3)
    for k, name in enumerate(("door_l", "door_r", "back_l", "back_r", "rear")): t = T[V[T[:, 0], 8] == k]; u, w = np.unique(t, return_inverse=True); q = V[u, :3]; from scipy.spatial import ConvexHull; h = ConvexHull(q[:, [1, 2]] if name != "rear" else q[:, [0, 2]]); out[name] = q[h.vertices]
    return out

# ---------------------------------------------------------------- the car
DASH = [(.805, .835), (.780, .862), (.620, .8735), (.500, .8715), (.468, .862), (.452, .842), (.446, .800), (.452, .762), (.468, .742)]     # y, z: top and upper face, seen from the side
LOW = [(.458, .735), (.412, .722), (.396, .712), (.392, .698), (.400, .688), (.440, .676), (.462, .655), (.486, .560), (.520, .500), (.580, .470), (.780, .470)]                   # tray and lower half
# What differs between the cars. face: middle and half size of the panel of the instruments; hood: from where to where it covers the dashboard (None = no hood, a flat plate stands on it); switches: middle of the box;
# dials: place on the panel (or on the pod, with a "pod"), radius; the order is that of src/ui/dial.ts: revs, boost, oil pressure, oil temperature, water, volts, fuel. skin: what the dashboard is made of
CANVAS = [((190, 190), 178), ((515, 128), 116), ((770, 128), 116), ((450, 440), 70), ((605, 440), 70), ((760, 440), 70), ((915, 440), 70)]      # centre and radius in the picture of dial.ts, in pixels of 1024 x 518
STYLES = dict(
    delta=dict(trip=("twin", .300), watches=(.452, .530), lamp=(.640, -1), slots=((.10, .52),), foam=(.42, .82), grab="bar", face=(-.345, .392, .815, .256, .079), hood=(-.612, -.052), switches=(.035, .368, .600), plate="crinkle", skin="vinyl", vents=(.016, .122), tells=(-.050, -.028, .068, .090), dials=[((.020, .000), .0525), ((-.086, .012), .0345), ((.120, .012), .0345), ((-.158, .030), .0255), ((-.158, -.031), .0255), ((.190, .030), .0255), ((.190, -.031), .0255)]),
    coupe=dict(trip=("digital", .345), watches=(.560,), lamp=(.660, 0), slots=((.03, .30), (.36, .60)), foam=(.30, .90), grab="strap", face=(-.350, .392, .815, .272, .079), hood=(-.650, -.050), switches=(.035, .380, .555), plate="plastic", skin="vinyl", vents=(.022, .128), rockers=(.158, .204, .250), tells=(-.036, -.014, .008, .030), pod=(.105, .400, .706), dials=[((-.050, .004), .0530), ((.070, .004), .0530), ((-.066, .000), .0262, "pod"), ((.000, .000), .0262, "pod"), ((-.150, .026), .0262), ((.066, .000), .0262, "pod"), ((-.150, -.034), .0262)]),
    field=dict(trip=("single", .515), watches=(.258, .334), lamp=(.205, 1), slots=((.06, .62),), foam=None, grab="bar", face=(-.350, .402, .806, .262, .074), hood=None, switches=(.045, .392, .772), plate="alu", skin="felt", vents=(), tells=(-.218, -.196, .196, .218), dials=[((.000, .004), .0525), ((-.100, .012), .0345), ((.100, .012), .0345), ((-.168, .030), .0255), ((-.168, -.031), .0255), ((.168, .030), .0255), ((.168, -.031), .0255)]))
def use(name):
    """Sets up what the other two files ask for: frames of the panels, dials."""
    global STYLE, NAME, FACE, SW, POD, DIALS
    NAME, STYLE = name, STYLES[name]; q = STYLE; FACE = frame(q["face"][:3], (1, 0, 0), (0, -.952, .306)); SW = frame(q["switches"], (1, 0, 0), (0, -.90, .436)); POD = frame(q["pod"], (1, 0, 0), (0, -.93, .368)) if "pod" in q else None
    DIALS = [((POD if len(d) > 2 else FACE) @ Matrix.Translation((*d[0], 0)), d[1], *c) for d, c in zip(q["dials"], CANVAS)]                                  # frame, radius, place in the picture
SWITCHES = [(x, y) for y in (.036, -.004) for x in (-.105, -.069, -.033, .003, .039, .075)]


TAPES = dict(delta=((.335, .826), (.235, .828)), coupe=((.645, .826), (.210, .828)), field=((.215, .826), (.420, .828)))
def tape(x, z, turn): return frame((x, .4460 + (z - .800) / 7 - .0008, z), (1, 0, 0), (0, -.990, .141)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def delta(W): use("delta"); return cabin(W)
def coupe(W): use("coupe"); return cabin(W)
def field(W): use("field"); return cabin(W)


def cabin(W):
    q_, skin = STYLE, STYLE["skin"]; c = S.Car(); add = c.add; rng = np.random.default_rng(4)
    def screw(M, x, y, r=.0045, mat="zinc"): add("SCREW", on(M @ Matrix.Translation((x, y, 0)), turned((0, 0, 0), (0, 0, 1), [(r, 0), (r, .0012), (r * .75, .0026), (r * .5, .0028), (r * .42, .0014), (0, .0014)], 12)), mat)
    # ---- windows: rubber and painted frames
    for k in ("front", "door_l", "door_r", "back_l", "back_r", "rear"):
        L = W[k]; add("SEAL_" + k, ring(L, .013, .010, .004), "rubber"); add("FRAME_" + k, ring([Vector(p) for p in L], .050 if k == "front" else .038, .006), "shell", smoothing=50)
    # ---- sides: one sheet with the windows cut out
    for s, a, b in ((-1, "door_l", "back_l"), (1, "door_r", "back_r")):
        yz = lambda L: [(p[1], p[2]) for p in L]; outer = [(.86, .22), (.86, .84), (.79, .872), (.225, 1.452), (-1.32, 1.452), (-1.70, .90), (-1.70, .22)]
        add("SIDE", face_to(flat(outer, [yz(W[a]), yz(W[b])], lambda y, z: (s * (wall(z) + .003), y, z), (SILL, 1.1, 1.3)), (0, -.4, .9)), "shell", smoothing=25)
    # ---- roof: skin with bows, header, frame of the flap, lining of felt left out as in the works cars
    add("ROOF", S.loft([[(x, y, ROOF + .014 * (1 - (x / .64) ** 2)) for x in np.linspace(-.655, .655, 15)] + [(x, y, ROOF + .032) for x in np.linspace(.655, -.655, 15)] for y in np.linspace(.235, -1.36, 9)]), "shell", smoothing=40)
    for y, w in ((-.30, .055), (-.78, .055), (-1.22, .05)): add("BOW", S.loft([[(x, y + a, ROOF + .012 * (1 - (x / .64) ** 2) - h) for a, h in ((-w / 2 - .012, 0), (-w / 2, .012), (w / 2, .012), (w / 2 + .012, 0))] for x in np.linspace(-.63, .63, 13)], close=False, caps=False), "shell", smoothing=30)
    for s in (-1, 1): add("RAIL", S.loft([[(s * (wall(1.415) + .004), y, 1.405), (s * (wall(1.415) - .012), y, 1.410), (s * .612, y, 1.440), (s * .600, y, 1.462)] for y in np.linspace(.17, -1.33, 9)], close=False, caps=False), "shell", smoothing=60)
    add("HEADER", S.loft([[(x, .206 - .012 * abs(x / .62) ** 3, 1.434), (x, .190, 1.426), (x, .120, 1.436), (x, .108, 1.462)] for x in np.linspace(-.61, .61, 9)], close=False, caps=False), "shell", smoothing=40)
    for s in (-1, 1):                                                                                     # sun visors, folded up
        M = frame((s * .335, .155, 1.421), (1, 0, 0), (0, .10, -1)); add("VISOR", on(M, plate(.44, .125, .013, .028, 6)), "vinyl", bevel=.004, seg=3); add("VISOR_ROD", tube([(s * .10, .222, 1.423), (s * .58, .222, 1.423)], .0045, 8), "zinc")
    # flap in the roof: frame, dark opening, two scoops with a slider
    Mv = frame((0, -.105, ROOF + .010), (1, 0, 0), (0, 0, -1)); add("VENT_BOX", on(Mv, plate(.40, .235, .012, .022, 5)), "crinkle", bevel=.002)
    for s in (-1, 1): add("VENT_HOLE", on(Mv @ Matrix.Translation((s * .095, .01, .0125)), plate(.150, .135, .001, .012)), "void"); add("VENT_FLAP", on(Mv @ Matrix.Translation((s * .095, -.045, .013)) @ Matrix.Rotation(math.radians(-28), 4, "X"), plate(.146, .085, .0022, .010)), "plastic", bevel=.0006, seg=1); add("VENT_KNOB", on(Mv @ Matrix.Translation((s * .095, -.082, .012)), turned((0, 0, 0), (0, 0, 1), [(.004, 0), (.004, .016), (.009, .018), (.009, .026), (.007, .028), (0, .028)], 16)), "plastic")
    for x in (-.185, 0, .185):
        for y in (-.103, .103): screw(Mv @ Matrix.Translation((0, 0, .012)), x, y)
    # ---- roll cage: 40 mm tube, painted like the shell, foam where heads and arms can hit it
    R = .020; hoop = -.52; legs = {}
    for s in (-1, 1):
        front = bend([(s * .655, .520, .245), (s * .668, .560, .620), (s * .672, .650, .860), (s * .586, .165, 1.398), (s * .578, .02, 1.408), (s * .575, hoop, 1.408)], .10, 9); add("CAGE", tube(front, R, 36), "cage", smoothing=60); legs[s] = front
        add("CAGE", tube(bend([(s * .575, hoop, 1.405), (s * .562, -1.12, 1.365), (s * .600, -1.33, .642)], .12, 7), R, 32), "cage", smoothing=60); add("FOOT", S.box((s * .600 - .045, -1.385, .638), (s * .600 + .045, -1.275, .646)), "cage", bevel=.002)
        bar = [(s * .664, .535, .515), (s * .690, .10, .500), (s * .690, -.30, .495), (s * .668, hoop + .01, .470)]; add("CAGE", tube(bend(bar, .15), R, 32), "cage", smoothing=60); add("FOAM", tube(bend([(s * .6895, .06, .4995), (s * .690, -.12, .498), (s * .690, -.34, .494)], .1), .034, 20), "foam", smoothing=50)
        add("FOAM", tube([(s * .5765, -.05, 1.4065), (s * .5755, -.25, 1.4068), (s * .575, -.46, 1.407)], .036, 20), "foam", smoothing=50)
        add("FOOT", S.box((s * .655 - .055, .46, .236), (s * .655 + .055, .58, .245)), "cage", bevel=.002)
        a, b = Vector((s * .672, .650, .860)), Vector((s * .586, .165, 1.398))
        if q_["foam"]:
            f0, f1 = q_["foam"]; add("FOAM", tube([tuple(a.lerp(b, t)) for t in np.linspace(f0, f1, 5)], .031, 32), "foam", smoothing=60)
            for t in np.linspace(f0 + .02, f1 - .03, 3): add("TIE", tube([tuple(a.lerp(b, t)), tuple(a.lerp(b, t + .012))], .0322, 32), "tie", smoothing=60)
        add("BOOT", tube([(s * .6735, .655, .838), (s * .6715, .647, .866), (s * .667, .620, .894)], .031, 32), "rubber", smoothing=60, bevel=.003)                 # collar where the bar goes through the dashboard
        add("CORNER", S.loft([[(s * x, y, z) for y, z in ((.655, .848), (.560, .848), (.572, .892), (.610, .910), (.655, .900))] for x in (.690, .745)]), "vinyl", bevel=.006, seg=3)      # closes the corner between door, pillar and dashboard
        for y in (-.09, -.26, -.42): add("TIE", tube([(s * .576, y, 1.4067), (s * .576, y - .008, 1.4067)], .0372, 20), "tie", smoothing=50)
    add("CAGE", tube([(-.586, .165, 1.398), (.586, .165, 1.398)], R, 32), "cage", smoothing=60); add("CAGE", tube(bend([(-.645, hoop, .25), (-.660, hoop, .90), (-.575, hoop, 1.408), (.575, hoop, 1.408), (.660, hoop, .90), (.645, hoop, .25)], .09, 8), R, 32), "cage", smoothing=60); add("CAGE", tube([(-.655, hoop, .80), (.655, hoop, .80)], .016, 16), "cage", smoothing=60)
    for s in (-1, 1):                                                                                     # sleeves of the joints
        for p, q in (((s * .5825, .10, 1.4035), (s * .580, .045, 1.4065)), ((s * .5755, -.475, 1.408), (s * .575, -.508, 1.408)), ((s * .540, .165, 1.398), (s * .572, .165, 1.398))): add("SLEEVE", tube([p, q], .0245, 20), "cage", smoothing=50, bevel=.002)
    # ---- dashboard: moulded, grained; a shelf in front of the co-driver; hood over the instruments
    xs = [-.712, -.700, -.60, -.30, 0, .30, .60, .700, .712]; shrink = lambda P, x: [(y + (.03 if abs(x) > .705 else 0), z - (.006 if abs(x) > .705 else 0)) for y, z in P]
    add("DASH", S.loft([[(x, y, z) for y, z in shrink(DASH + LOW, x)] for x in xs]), skin, smoothing=28, bevel=.003, seg=3)
    hx = q_["hood"]; prof = [(.500, .8745), (.450, .902), (.392, .916), (.350, .914), (.338, .908), (.338, .901), (.352, .898), (.402, .894), (.424, .742), (.392, .732), (.380, .722), (.470, .700), (.500, .72)]     # hood: roof, lip, throat, sill
    if hx: add("HOOD", S.loft([[(x, y, z - e) for y, z in prof] for x, e in ((hx[0] + .006, 0), (hx[1] - .006, 0))], caps=False), "vinyl", smoothing=30)          # its open ends stand in the cheeks, which are a little larger all round
    for x in hx or (): d = .022 if x < -.3 else -.022; add("CHEEK", S.prism(S.rounded([(.500, .695), (.372, .718), (.334, .897), (.335, .9165), (.392, .9205), (.452, .9065), (.505, .876)], .008, 3), 0, *sorted((x, x + d))), "vinyl", bevel=.004, seg=3, smoothing=40)
    fw, fh = q_["face"][3:]; add("PANEL", on(FACE @ Matrix.Translation((0, 0, -.004)), plate(fw * 2, fh * 2, .004, .006)), q_["plate"], bevel=.0014, seg=2)
    if not hx:                                                                                            # plate on two legs in front of a covered dashboard, folded edges
        add("PANEL_BACK", on(FACE @ Matrix.Translation((0, 0, -.040)), plate(fw * 2 - .004, fh * 2 - .004, .036, .008)), "crinkle", bevel=.002); add("PANEL_LIP", on(FACE @ Matrix.Translation((0, fh + .001, .010)), plate(fw * 2, .003, .034, .001, 1)), "crinkle", bevel=.0008, seg=1)
    for x in q_.get("rockers", ()):                                                                         # broad keys beside the instruments, as in the Audi from 1985
        for k in range(3): M = FACE @ Matrix.Translation((x - (.010 if x > .24 else 0), .040 - k * .034, 0)); add("ROCKER_FRAME", on(M, plate(.041, .029, .0022, .003)), "crinkle", bevel=.0006, seg=1); add("ROCKER", on(M @ Matrix.Translation((0, 0, .002)) @ Matrix.Rotation(math.radians(6 if (k + int(x * 100)) % 2 else -6), 4, "X"), plate(.036, .024, .0052, .002)), "plastic", bevel=.0012)
    if POD: add("POD", on(POD @ Matrix.Translation((0, 0, -.060)), plate(.218, .068, .0595, .010)), "plastic", bevel=.003, seg=3)
    for M, r, _, _ in DIALS:
        add("BEZEL", on(M, turned((0, 0, 0), (0, 0, 1), [(r + .0045, 0), (r + .0045, .0050), (r + .0030, .0078), (r + .0008, .0080), (r - .0004, .0066), (r - .0004, .0010)], 56 if r > .05 else 40)), "bezel", smoothing=40)
        add("DIAL", on(M @ Matrix.Translation((0, 0, .0016)), S.disc(0, .0002, r - .0002, 0, 0, 56, 2)), "dial", kind="screen")
        add("DIAL_GLASS", on(M @ Matrix.Translation((0, 0, .0060)), S.disc(0, .0002, r - .0002, 0, 0, 40, 2)), "dialglass", kind="glass")
    for x in (-fw + .010, fw - .010):
        for y in (-fh + .011, fh - .011): screw(FACE, x, y, .0042, "blackscrew")
    for i, x in enumerate(q_["tells"]): add(f"TELL_{i}", on(FACE @ Matrix.Translation((x, -.066 if hx else -.060, 0)), turned((0, 0, 0), (0, 0, 1), [(.0062, 0), (.0062, .0022), (.0046, .0026), (.0044, .0040), (.0028, .0056), (0, .0060)], 20)), ("lamp_red", "lamp_amber", "lamp_green", "lamp_red")[i])
    # column, stalks, light switch
    F = Vector((0, .891007, -.45399)); hub = Vector((-.365, .150, .868)); add("COLUMN", tube([tuple(hub + F * t) for t in (.030, .30)], .017, 20), "steel"); add("SHROUD", S.loft([[tuple(hub + F * t + Vector((a * w, 0, 0)) + Vector((0, .454, .891)) * (b * h)) for a, b in S.rounded([(-1, -1), (1, -1), (1, .8), (-1, .8)], .35, 4)] for t, w, h in ((.085, .034, .034), (.10, .044, .042), (.255, .048, .048))]), "plastic", smoothing=40, bevel=.003)
    for s, dz in ((-1, .012), (1, .012)): p = hub + F * .13 + Vector((s * .040, .005, dz)); add("STALK", tube([tuple(p), tuple(p + Vector((s * .045, -.012, .012))), tuple(p + Vector((s * .105, -.026, .020)))], .0048, 10, squash=1.3), "plastic"); add("STALK", tube([tuple(p + Vector((s * .098, -.0245, .019))), tuple(p + Vector((s * .128, -.032, .023)))], .0072, 12), "plastic", bevel=.002)
    # slots of the heater under the windscreen, joint of the dashboard, vents in the middle
    for u0, u1 in q_["slots"]:
        for s in (-1, 1): x0, x1 = min(s * u0, s * u1), max(s * u0, s * u1); add("SLOT", S.box((x0, .700, .8655), (x1, .722, .8695)), "void"); [add("SLOT_BAR", S.box((x, .699, .866), (x + .0035, .723, .8712)), "plastic") for x in np.arange(x0, x1, .020 if NAME != "coupe" else .011)]
    for x0 in q_["vents"]:
        M = frame((x0, .449, .806), (1, 0, 0), (0, -.995, -.06)); add("NOZZLE", on(M, plate(.094, .058, .007, .007)), "plastic", bevel=.002); add("NOZZLE_HOLE", on(M @ Matrix.Translation((0, 0, .0072)), plate(.082, .046, .0006, .004)), "void")
        for k in range(5): add("BLADE", on(M @ Matrix.Translation((0, -.0175 + k * .00875, .009)) @ Matrix.Rotation(math.radians(24), 4, "X"), plate(.081, .0085, .0012, .0005, 1)), "plastic")
        add("NOZZLE_TAB", on(M @ Matrix.Translation((.004, 0, .010)), plate(.010, .012, .006, .002)), "plastic", bevel=.001)
    # ---- centre: box of switches and fuses in black wrinkle paint
    add("CONSOLE", on(SW @ Matrix.Translation((0, -.012, -.150 if hx else -.061)), plate(.262, .186, .149 if hx else .060, .010)), "crinkle", bevel=.002, smoothing=30); add("CONSOLE_FACE", on(SW @ Matrix.Translation((0, -.012, -.001)), plate(.256, .178, .0032, .007)), "swpanel", bevel=.0006, seg=1); T = Matrix.Translation((0, 0, .0022))
    for i, (x, y) in enumerate(SWITCHES):
        M = SW @ T @ Matrix.Translation((x, y, 0)); up = i in (0, 1, 3, 6, 7, 10); add("NUT", on(M, turned((0, 0, 0), (0, 0, 1), [(.0082, 0), (.0082, .0010), (.0064, .0012), (.0064, .0042), (.0044, .0050), (.0044, .0072), (.0030, .0078)], 6 if i % 2 else 18)), "zinc", smoothing=25); add("TOGGLE", on(M @ Matrix.Rotation(math.radians(-20 if up else 20), 4, "X"), turned((0, 0, .004), (0, 0, 1), [(.0017, 0), (.0024, .010), (.0031, .0185), (.0029, .0205), (.0016, .0218), (0, .0222)], 14)), "chrome", smoothing=60)
        if i in (2, 5, 9): add("TELL_S", on(M @ Matrix.Translation((.0135, .0105, 0)), turned((0, 0, 0), (0, 0, 1), [(.0034, 0), (.0034, .0016), (.0022, .0030), (0, .0036)], 14)), ("lamp_green", "lamp_amber", "lamp_red")[(2, 5, 9).index(i)])
    M = SW @ T @ Matrix.Translation((.106, .045, 0)); add("MASTER_BASE", on(M @ Matrix.Translation((.002, -.004, 0)), turned((0, 0, 0), (0, 0, 1), [(.0150, 0), (.0150, .005), (.0125, .0065), (.0060, .0070)], 28)), "plastic"); add("MASTER", on(M @ Matrix.Translation((.002, -.004, .007)) @ Matrix.Rotation(.5, 4, "Z"), S.loft([[(a * k, b * q, h) for a, b in S.rounded([(-1, -.28), (1, -.28), (1, .28), (-1, .28)], .15, 3)] for k, q, h in ((.0135, .013, 0), (.0135, .013, .012), (.0115, .009, .016))])), "redplastic", bevel=.001); add("START", on(SW @ T @ Matrix.Translation((.106, .000, 0)), turned((0, 0, 0), (0, 0, 1), [(.0125, 0), (.0125, .0040), (.0100, .0055), (.0090, .0055), (.0090, .0095), (.0075, .0110), (0, .0112)], 28)), "blackgloss", smoothing=40)
    for row, y in enumerate((-.046, -.082)):                                                               # fuses: strip of bakelite, clear covers, coloured bodies
        add("FUSE_STRIP", on(SW @ T @ Matrix.Translation((-.012, y, 0)), plate(.196, .026, .005, .003)), "plastic", bevel=.001)
        for k in range(10):
            M = SW @ T @ Matrix.Translation((-.012 - .0855 + k * .019, y, .005)); add("FUSE", on(M, plate(.0068, .0185, .0072, .0015, 2)), ("fuse_red", "fuse_blue", "fuse_yellow", "fuse_white", "fuse_red", "fuse_green", "fuse_blue", "fuse_red", "fuse_yellow", "fuse_red", "fuse_white", "fuse_blue")[(k * 5 + row * 7) % 12], bevel=.0008, seg=1)
            for q in (-.0108, .0108): add("CLIP", on(M @ Matrix.Translation((0, q, -.0005)), plate(.0052, .0026, .0062, .0004, 1)), "brass")
    for x in (-.119, .119):
        for y in (.068, -.093): screw(SW @ T, x, y, .0042, "blackscrew")
    for k in range(7): x = -.09 + k * .012; add("WIRE", tube(bend([(x, .500, .655), (x + .01, .470, .52), (.02 + k * .006, .52, .40), (.05 + k * .004, .66, .32)], .06, 5), .0024 + .0008 * (k % 3), 7), ("wire_red", "wire_black", "wire_blue", "wire_black", "wire_yellow", "wire_black", "wire_green")[k])
    # ---- co-driver: trip meter, two stop watches, lamp on a bendy neck, grab handle, pocket for the papers
    kind, tx = q_["trip"]; M = frame((tx, .418, .772), (1, 0, 0), (0, -.93, .368))
    if kind == "twin":
        add("HALDA", on(M @ Matrix.Translation((0, 0, -.052)), plate(.196, .074, .062, .007)), "crinkle", bevel=.002); add("HALDA_FACE", on(M @ Matrix.Translation((0, 0, .0102)), plate(.184, .062, .0018, .004)), "haldaface", bevel=.0004, seg=1)
        for s in (-1, 1): add("HALDA_KNOB", on(M @ Matrix.Translation((s * .082, -.018, .0118)), turned((0, 0, 0), (0, 0, 1), [(.0085, 0), (.0085, .009), (.0070, .0105), (0, .0105)], 20)), "plastic", smoothing=30); add("HALDA_FEET", on(M @ Matrix.Translation((s * .070, -.045, -.030)), plate(.014, .030, .026, .002)), "alu"); add("HALDA_WINDOW", on(M @ Matrix.Translation((s * .042, .008, .0121)), plate(.070, .0245, .0014, .004)), "haldadigits", bevel=.0004, seg=1)
    elif kind == "digital":                                                                               # flat electronic box: two rows of red digits, a row of keys
        add("TRIP", on(M @ Matrix.Translation((0, .004, -.040)), plate(.170, .098, .050, .004)), "plastic", bevel=.0015); add("TRIP_FACE", on(M @ Matrix.Translation((0, .004, .0102)), plate(.160, .088, .0016, .003)), "alu", bevel=.0004, seg=1)
        for y in (.029, .001): add("TRIP_WINDOW", on(M @ Matrix.Translation((-.012, y, .0112)), plate(.112, .0215, .0012, .002)), "haldadigits", bevel=.0004, seg=1)
        for k in range(5): add("TRIP_KEY", on(M @ Matrix.Translation((-.056 + k * .028, -.0265, .0112)), plate(.017, .0105, .0045, .002)), "redplastic" if k == 4 else "blackgloss", bevel=.0008)
        add("TRIP_KNOB", on(M @ Matrix.Translation((.062, .015, .0112)), turned((0, 0, 0), (0, 0, 1), [(.0095, 0), (.0095, .010), (.0080, .0118), (0, .0118)], 24)), "plastic", smoothing=30)
        for s in (-1, 1): add("TRIP_EAR", on(M @ Matrix.Translation((s * .0895, .004, -.034)), plate(.012, .060, .003, .003)), "zinc"); screw(M @ Matrix.Translation((s * .0905, .004, -.031)), 0, .020); screw(M @ Matrix.Translation((s * .0905, .004, -.031)), 0, -.020)
    else:                                                                                                 # one window under a round dial, on a bent plate of aluminium with the watches
        add("BRACKET", on(frame(((tx + q_["watches"][0]) / 2, .436, .776), (1, 0, 0), (0, -.93, .368)), plate(tx - q_["watches"][0] + .190, .104, .003, .010)), "alu", bevel=.0014, seg=2)
        add("HALDA", on(M @ Matrix.Translation((0, 0, -.010)), plate(.118, .086, .034, .010)), "blackgloss", bevel=.003, seg=3); add("HALDA_FACE", on(M @ Matrix.Translation((0, 0, .0242)), plate(.106, .074, .0016, .006)), "haldaface", bevel=.0004, seg=1); add("HALDA_WINDOW", on(M @ Matrix.Translation((0, .014, .0252)), plate(.074, .0245, .0014, .003)), "haldadigits", bevel=.0004, seg=1)
        for s in (-1, 1): add("HALDA_KNOB", on(M @ Matrix.Translation((s * .034, -.018, .0252)), turned((0, 0, 0), (0, 0, 1), [(.0105, 0), (.0105, .011), (.0088, .0128), (0, .0128)], 24)), "plastic", smoothing=30)
    for i, x in enumerate(q_["watches"]):
        M = frame((x, .432, .776), (1, 0, 0), (0, -.93, .368)); add("WATCH_PLATE", on(M @ Matrix.Translation((0, 0, -.012)), plate(.074, .078, .010, .010)), "crinkle", bevel=.001); add("WATCH", on(M, turned((0, 0, -.004), (0, 0, 1), [(.0290, 0), (.0310, .003), (.0310, .012), (.0290, .0145), (.0268, .0150), (.0262, .0125), (.0262, .0060)], 44)), "chrome", smoothing=35); add("WATCH_FACE", on(M @ Matrix.Translation((0, 0, .0075)), S.disc(0, .0005, .0264, 0, 0, 44, 2)), "watchface"); add("WATCH_CROWN", on(M @ Matrix.Translation((0, .031, .003)), turned((0, 0, 0), (0, 1, 0), [(.0032, 0), (.0032, .006), (.0058, .007), (.0058, .012), (.0045, .0132), (0, .0132)], 16)), "chrome")
    lx, side = q_["lamp"]; neck = [(lx, .470, .868), (lx, .462, .905), (lx + side * .012, .440, .950), (lx + side * .040, .400, .985), (lx + side * .080, .362, .992), (lx + side * .112, .340, .975)]
    if side: a, b, c_ = neck[-1], (lx + side * .122, .332, .964), (lx + side * .134, .324, .948); add("NECK", tube(bend(neck, .05, 6), .0046, 12), "blackgloss", smoothing=60); add("LAMP_HEAD", tube([a, b, c_], .0135, 24), "blackgloss", smoothing=60, bevel=.002); add("LAMP_FOOT", turned((lx, .470, .858), (0, 0, 1), [(.018, 0), (.018, .010), (.012, .014), (.006, .016)], 24), "blackgloss", smoothing=60)
    else: add("LAMP_BOX", on(frame((.505, .470, .874), (1, 0, 0), (0, -.25, 1)), plate(.150, .034, .022, .008)), "plastic", bevel=.003, seg=3); add("LAMP_LENS", on(frame((.505, .4525, .884), (1, 0, 0), (0, -1, .1)), plate(.128, .012, .0015, .004)), "watchface")       # a strip lamp instead of the neck
    if NAME == "coupe": add("CARD", on(frame((.335, .470, .8735), (1, .06, 0), (0, -.02, 1)), plate(.148, .105, .0016, .003)), "paper"); [add("CARD_CLIP", on(frame((.335 + d, .515, .8752), (1, .06, 0), (0, -.02, 1)), plate(.022, .014, .004, .002)), "zinc", bevel=.0008) for d in (-.045, .045)]       # time card under two clips
    for (x, z), turn in zip(TAPES[NAME], (.8, -.7)): add("TAPE", on(tape(x, z, turn), plate(.056 if NAME != "field" else .052, .0098, .0010, .0008, 1)), "tape", bevel=.0003, seg=1)         # embossed strips on the front of the dashboard
    if q_["grab"] == "bar": add("GRAB", tube(bend([(.40, .452, .640), (.40, .405, .632), (.62, .405, .632), (.62, .452, .640)], .03, 6), .0095, 14), "plastic", smoothing=50)
    else: add("GRAB", S.loft([[(x, .444 - o - t, .642 + w) for t, w in ((0, -.013), (.0034, -.013), (.0034, .013), (0, .013))] for x, o in zip(np.linspace(.40, .60, 15), .004 + .026 * np.sin(np.linspace(0, math.pi, 15)))]), "strap", smoothing=40)
    add("GLOVE", on(frame((.40, .478, .592), (1, 0, 0), (0, -.965, .26)), plate(.40, .105, .006, .012, 5)), skin, bevel=.003, seg=3)
    # ---- tunnel, floor, pedals, foot plates
    add("FLOOR", S.loft([[(x, y, .238) for x in (-.655, .655)] + [(x, y, .200) for x in (.655, -.655)] for y in (.66, -1.62)]), "floor"); add("TOE", S.loft([[(-.66, y, z), (.66, y, z), (.66, y + .02, z - .02), (-.66, y + .02, z - .02)] for y, z in ((.640, .238), (.835, .825))]), "floor")
    for x0, x1 in ((-.54, -.19), (.19, .54)):
        for y in np.arange(-1.2, .3, .16): add("RIB", S.box((x0, y, .237), (x1, y + .05, .2425)), "floor", bevel=.0024)
    tun = lambda y, w, h: [(x, y, z) for x, z in [(-w - .045, .236)] + [(w * a, .236 + h * b) for a, b in ((-1, .35), (-.94, .74), (-.72, .95), (-.35, 1), (.35, 1), (.72, .95), (.94, .74), (1, .35))] + [(w + .045, .236)]]
    add("TUNNEL", S.loft([tun(.80, .150, .26), tun(.45, .140, .205), tun(.30, .110, .185), tun(-.2, .105, .180), tun(-1.0, .105, .165), tun(-1.62, .10, .16)], close=False, caps=False), "shell", smoothing=40)
    for s in (-1, 1): add("SILL", S.loft([[(s * .760, y, .236), (s * .760, y, .372), (s * .672, y, .366), (s * .650, y, .345), (s * .645, y, .236)] for y in (.80, -1.62)]), "shell", bevel=.006, seg=3)
    M = frame((-.375, .475, .285), (1, 0, 0), (0, -.52, .854)); add("HEEL", on(M, plate(.36, .27, .003, .012)), "chequer", bevel=.0008, seg=1); [screw(M @ Matrix.Translation((0, 0, .003)), x, y, .006) for x in (-.165, .165) for y in (-.12, .12)]
    M = frame((.370, .560, .345), (1, 0, 0), (0, -.80, .60)); add("FOOTREST", on(M, plate(.40, .26, .004, .012)), "chequer", bevel=.0008, seg=1); [screw(M @ Matrix.Translation((0, 0, .004)), x, y, .006) for x in (-.18, .18) for y in (-.115, .115)]
    for x, w, z, n in ((-.300, .046, .385, "GAS"), (-.385, .060, .440, "BRAKE"), (-.470, .058, .440, "CLUTCH")):
        y = .655; M = frame((x, y, z), (1, 0, 0), (0, -.90, .43)); h = .070 if n != "GAS" else .120; add(n, on(M, plate(w, h, .004, .006)), "alu", bevel=.0008, seg=1); [add("HOLE", on(M @ Matrix.Translation((a * w * .27, b * h * .30, .0041)), S.disc(0, .0003, .0052, 0, 0, 14, 2)), "void") for a in (-1, 0, 1) for b in (-1, 0, 1)]; add(n + "_ARM", tube([(x, y + .006, z), (x, .70, z + .05), (x, .720, .66)], .008, 10), "steel")
    # ---- doors: bare panel in paint, trim of black felt, pocket, pull, handle, crank
    for s in (-1, 1):
        x = s * .7415; D = lambda y, z, off=0: frame((s * (.7415 - off), y, z), (0, s * -1, 0), (-s, 0, 0)); yy = (-.400, .690)
        add("DOOR", S.prism(S.rounded([(yy[0], .372), (yy[1], .372), (yy[1] + .02, .862), (yy[0] - .010, .872)], .04, 6), 0, *sorted((x, s * .772))), "shell", bevel=.005, seg=3); add("DOOR_TOP", S.loft([[(s * (.7625 - a), y, z) for a, z in [(0, .899)] + [(.004 + .026 * math.sin(t), .873 + .026 * math.cos(t)) for t in np.linspace(0, math.pi * .92, 15)] + [(0, .846)]] for y in (-.405, .10, .60, .705)]), "shell", smoothing=60)
        add("TRIM", S.prism(S.rounded([(-.365, .400), (.500, .400), (.500, .690), (.440, .822), (-.365, .822)], .035, 6), 0, *sorted((x, s * .7355))), "felt", bevel=.003, seg=2)
        for y, z in ((-.335, .43), (-.335, .79), (.05, .80), (.40, .80), (.465, .60), (.465, .43), (.05, .42)): screw(D(y, z, .006), 0, 0, .006)
        ob = add("POCKET", S.loft([[(s * a, y, z) for a, z in ((.7355, .415), (.688, .420), (.680, .440), (.676, .560), (.683, .560), (.688, .444), (.7355, .436))] for y in (-.300, .330)]), "vinyl", smoothing=40, bevel=.002); [add("POCKET_END", S.box((min(s * .7355, s * .680), y, .418), (max(s * .7355, s * .680), y + .005, .556)), "vinyl") for y in (-.302, .327)]
        add("PULL", S.loft([[(s * (.7355 - o - t), y, .700 + w) for t, w in ((0, -.014), (.0032, -.014), (.0032, .014), (0, .014))] for y, o in zip(np.linspace(-.16, .06, 13), .004 + .030 * np.sin(np.linspace(0, math.pi, 13)))]), "strap", smoothing=40)
        for y in (-.17, .07): add("PULL_END", on(D(y, .700, .010), plate(.030, .040, .003, .004)), "zinc", bevel=.0008, seg=1); screw(D(y, .700, .013), 0, 0, .0055)
        M = D(.300, .735, .006); add("HANDLE_CUP", on(M, plate(.105, .050, .005, .012, 5)), "plastic", bevel=.002); add("HANDLE", on(M @ Matrix.Translation((0, .004, .006)), S.loft([[(a, b, h) for a, b in S.rounded([(-w, -.009), (w, -.009), (w, .009), (-w, .009)], .004, 3)] for w, h in ((.040, 0), (.040, .008), (.036, .011))])), "chrome", bevel=.001)
        M = D(.165, .600, .006); add("CRANK_BOSS", on(M, turned((0, 0, 0), (0, 0, 1), [(.022, 0), (.021, .006), (.013, .012), (.013, .024), (0, .024)], 28)), "plastic", smoothing=40); add("CRANK", on(M @ Matrix.Rotation(.6 * s, 4, "Z") @ Matrix.Translation((0, 0, .018)), S.prism(S.rounded([(-.010, -.012), (.010, -.012), (.007, .098), (-.007, .098)], .006, 4), 2, 0, .007)), "plastic", bevel=.002); add("CRANK_KNOB", on(M @ Matrix.Rotation(.6 * s, 4, "Z") @ Matrix.Translation((0, .090, .025)), turned((0, 0, 0), (0, 0, 1), [(.005, 0), (.005, .004), (.0095, .006), (.0105, .018), (.0085, .026), (0, .027)], 18)), "plastic", smoothing=50)
        add("LOCK", turned((s * .744, -.300, .885), (0, 0, 1), [(.0035, 0), (.0035, .022), (.0060, .024), (.0060, .036), (.0035, .040), (0, .040)], 14), "plastic")
    # ---- mirror, intercom under the roof with its curly cables, extinguisher, box in the back
    add("MIRROR_ARM", tube(bend([(0, .188, 1.428), (0, .215, 1.395), (0, .195, 1.378)], .02), .005, 10), "plastic"); M = frame((0, .180, 1.366), (1, 0, 0), (0, -.985, -.17)); add("MIRROR_BODY", on(M @ Matrix.Translation((0, 0, -.022)), S.loft([[(a * k, b * q, h) for a, b in S.rounded([(-1, -1), (1, -1), (1, 1), (-1, 1)], .30, 5)] for k, q, h in ((.080, .012, 0), (.110, .025, .010), (.114, .028, .024))])), "plastic", smoothing=50); add("MIRROR_GLASS", on(M @ Matrix.Translation((0, 0, .0032)), S.loft([[(a * .110, b * .0245, h) for a, b in S.rounded([(-1, -1), (1, -1), (1, 1), (-1, 1)], .26, 5)] for h in (0, .0006)])), "mirror", kind="mirror")
    M = frame((0, -.62, ROOF + .002), (1, 0, 0), (0, 0, -1)); add("INTERCOM", on(M, plate(.115, .085, .034, .006)), "plastic", bevel=.002); [add("INTERCOM_KNOB", on(M @ Matrix.Translation((a, -.0425, .017)), turned((0, 0, 0), (0, -1, 0), [(.008, 0), (.008, .010), (.006, .012), (0, .012)], 16)), "zinc") for a in (-.03, .03)]
    B = (.235, .470); y = .150; add("BOTTLE", turned((.215, .335, .300), (1, 0, 0), [(.020, 0), (.048, .012), (.052, .028), (.052, .275), (.046, .296), (.018, .312), (.018, .330)], 32), "redpaint", smoothing=40); [add("BOTTLE_BAND", turned((x, .335, .300), (1, 0, 0), [(.0535, 0), (.0545, .002), (.0545, .018), (.0535, .020)], 32), "zinc") for x in (.275, .435)]
    add("REAR_WALL", S.box((-.75, -1.66, .238), (.75, -1.62, .93)), "felt"); add("REAR_SHELF", S.box((-.70, -1.62, .895), (.70, -1.36, .905)), "felt"); [add("REAR_PILLAR", S.loft([[(s * (x + .012), y, z), (s * (wall(z) + .004), y + .03, z), (s * (wall(z) + .004), y - .02, z), (s * (x + .012), y - .02, z)] for x, y, z in ((.590, -1.612, .925), (.586, -1.585, .985), (.551, -1.472, 1.150), (.517, -1.363, 1.320), (.500, -1.310, 1.450))]), "shell", smoothing=40) for s in (-1, 1)]; [add("ARCH", S.loft([[(s * .74, y, .24), (s * .74, y, h), (s * .52, y, h), (s * .50, y, .24)] for y, h in ((-.90, .25), (-1.00, .52), (-1.20, .64), (-1.42, .64), (-1.60, .50))]), "shell", bevel=.01, smoothing=50) for s in (-1, 1)]
    # ---- the levers: axes and places as in reach.ts
    ax = Vector((0, -.089, .280)).normalized(); foot = Vector((0, .155, .418)); up = lambda t: tuple(foot + ax * t)
    add("BOOT", turned(foot, ax, [(.064, .004), (.062, .020), (.051, .027), (.047, .038), (.039, .043), (.035, .055), (.027, .060), (.023, .074), (.015, .081), (.012, .094)], 32), "rubber", node="shifter", smoothing=50); add("LEVER", tube([up(.06), up(.17), up(.284)], .0062, 14), "chrome", node="shifter"); add("KNOB", turned(up(.262), ax, [(.0085, 0), (.0110, .006), (.0195, .020), (.0225, .034), (.0215, .048), (.0150, .060), (.0070, .0640), (0, .0645)], 32), "blackgloss", node="shifter", smoothing=70)
    add("SHIFT_PLATE", S.box((-.075, .085, .4175), (.075, .235, .4215)), "alu", bevel=.0015); hb = Vector((-.076, .135, .442)); h = Vector((-.082, .056, .664)); d = (h - hb).normalized(); p = lambda t: tuple(hb + d * t)
    add("HB_BRACKET", S.box((-.102, .100, .410), (-.052, .170, .458)), "alu", bevel=.003); add("HB_LEVER", tube([p(-.015), p(.10), p(.17)], .0090, 12, squash=.55), "alu", node="handbrake"); add("HB_GRIP", tube([p(.125), p(.18), p(.245)], .0135, 18), "rubber", node="handbrake", bevel=.003); add("HB_CYL", tube([(-.079, .172, .440), (-.079, .230, .450)], .011, 16), "zinc")
    return c
PIVOTS = dict(shifter=(0, .155, .432), handbrake=(-.076, .135, .442))
