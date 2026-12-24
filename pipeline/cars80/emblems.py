"""Badges of the makers as they stood on the cars of 1988: small raised parts on the nose, in the grille and on the tail. `car` below says what sits where; a round, oval or shield-shaped badge carries a picture (picture()), a name is made of raised letters.
Places are as the eye sees them: across to the right of the one who looks, and up (front, back) or away from him (top: the bonnet, seen from ahead)."""
import math, os
import bpy, bmesh, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import shape as S, names
from real import HERE, LIFT

VIEW = dict(front=((-1, 0, 0), (0, 0, 1), (0, 1, 0)), back=((1, 0, 0), (0, 0, 1), (0, -1, 0)), top=((-1, 0, 0), (0, -1, 0), (0, 0, 1)))             # right, up, towards the eye
HEAVY = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; ITAL = "/usr/share/fonts/opentype/inter/Inter-ExtraBoldItalic.otf"; WIDE = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"; DIN = os.path.join(HERE, "fonts", "D-DIN-Bold.otf"); SCRIPT = os.path.join(HERE, "fonts", "Playball-Regular.ttf")
SLIM = "/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf"
SILVER, BLACK = (206, 209, 212), (16, 16, 18)
z_ = lambda z: z + LIFT

# (kind of badge, view, across, up, width, height) or (word, view, across, up, height, material, font)
CARS = dict(
    hf4wd=[("lancia", "front", 0, .755, .046, .056), ("HF", "front", .222, .652, .022, "red", ITAL, .005), ("4WD", "front", .290, .652, .022, "chrome", ITAL, .005)],
    delta=[("lancia", "front", 0, .755, .046, .056), ("HF", "front", .206, .652, .022, "red", ITAL, .005), ("integrale", "front", .282, .652, .0175, "chrome", SLIM, .006)],
    quattro=[("Audi", "back", -.44, .985, .040, "chrome", HEAVY), ("quattro", "back", .42, .985, .040, "chrome", ITAL)],
    coupe=[("Audi", "back", -.44, .985, .040, "chrome", HEAVY), ("quattro", "back", .42, .985, .040, "chrome", ITAL)],
    m3=[],
    sierra=[("ford", "front", 0, z_(.608), .104, .042), ("ford", "back", -.50, .930, .104, .042), ("RS COSWORTH", "back", .44, .930, .026, "chrome", ITAL)],
    xr4x4=[("ford", "front", 0, z_(.655), .100, .040), ("ford", "back", -.44, .930, .104, .042), ("XR4x4", "back", .43, .930, .034, "chrome", ITAL)],
    mazda=[("mazda", "front", .19, z_(.656), .034, "chrome", DIN), ("mazda", "back", -.42, .930, .040, "chrome", DIN), ("323 4WD", "back", .42, .930, .034, "chrome", DIN)],
    celica=[("GT-FOUR", "front", .30, z_(.598), .022, "chrome", ITAL), ("TOYOTA", "back", -.36, .924, .026, "trim", WIDE), ("CELICA", "back", .30, .924, .026, "trim", WIDE), ("GT-FOUR", "back", .47, .924, .022, "red", ITAL)],
    supra=[("TOYOTA", "front", .32, z_(.557), .018, "chrome", WIDE), ("TOYOTA", "back", -.40, .928, .026, "chrome", WIDE), ("SUPRA", "back", .33, .928, .026, "chrome", WIDE), ("TURBO", "back", .48, .928, .022, "chrome", ITAL)],
    golf=[("vw", "front", 0, z_(.704), .100, .100), ("GTI", "front", -.250, z_(.704), .032, "chrome", HEAVY), ("16V", "front", -.165, z_(.704), .032, "chrome", HEAVY), ("vw", "back", 0, .915, .074, .074), ("Golf", "back", -.42, .938, .040, "trim", HEAVY), ("GTI", "back", .37, .938, .034, "red", HEAVY), ("16V", "back", .47, .938, .034, "trim", HEAVY)],
    kadett=[("opel", "front", 0, z_(.718), .056, .056), ("OPEL", "back", -.44, .942, .030, "trim", DIN), ("KADETT", "back", .33, .942, .028, "trim", DIN), ("GSi 16V", "back", .49, .942, .028, "red", DIN)],
    renault=[("renault", "front", 0, z_(.690), .046, .060), ("RENAULT", "back", -.40, .918, .030, "chrome", DIN), ("11 TURBO", "back", .42, .918, .030, "chrome", DIN)],
    nissan=[("NISSAN", "front", .40, z_(.655), .018, "chrome", WIDE), ("NISSAN", "back", -.36, .921, .026, "chrome", WIDE), ("200SX", "back", .38, .921, .026, "chrome", WIDE)],
    subaru=[("SUBARU", "front", 0, z_(.660), .034, "chrome", HEAVY), ("SUBARU", "back", -.42, .918, .030, "trim", HEAVY), ("RX", "back", .36, .918, .034, "red", HEAVY), ("4WD", "back", .45, .918, .030, "trim", HEAVY)])


def outline(kind, n=48):
    """Edge of a badge, from -1 to 1."""
    t = [math.tau * i / n for i in range(n)]
    if kind == "lancia": return S.rounded([(-.94, .98), (.94, .98), (.94, -.05), (.62, -.62), (0, -1), (-.62, -.62), (-.94, -.05)][::-1], .22, 5)
    if kind == "renault": return S.rounded([(0, 1.0), (-1, 0), (0, -1.0), (1, 0)], .07, 5)
    return [(math.cos(a), math.sin(a)) for a in t]


def picture(kind, w, h):
    """The face of a badge → colour and share of bare metal (0 to 1), 640 pixels across, drawn larger."""
    W, K = 1280, 1280 / w; H = int(h * K); im = Image.new("RGB", (W, H), SILVER); m = Image.new("L", (W, H), 255); d, e = ImageDraw.Draw(im), ImageDraw.Draw(m); P = lambda x, y: (W / 2 + x * W / 2, H / 2 - y * H / 2)
    def shape(draw, k, c, cy=None): draw.polygon([P(x * k, y * (cy or k)) for x, y in outline(kind, 160)], fill=c)
    def fill(k, c, metal=0, cy=None): shape(d, k, c, cy); shape(e, k, 255 * metal, cy)
    def bar(pts, w, c=SILVER, metal=255):
        for q, col in ((d, c), (e, metal)): q.line([P(*p) for p in pts], fill=col, width=int(w * W / 2), joint="curve")
    def word(s, font, size, at, c, metal, squeeze=1.0):
        f = ImageFont.truetype(font, int(size * W)); b = f.getbbox(s); t = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8), 0); ImageDraw.Draw(t).text((4 - b[0], 4 - b[1]), s, font=f, fill=255); t = t.resize((int(t.width * squeeze), t.height)); x, y = P(*at); o = (int(x - t.width / 2), int(y - t.height / 2)); im.paste(Image.new("RGB", t.size, c), o, t); m.paste(255 if metal else 0, (*o, o[0] + t.width, o[1] + t.height), t)
    if kind == "bmw":
        fill(.96, BLACK); r = .61; fill(r + .035, SILVER, 1); box = [*P(-r, r), *P(r, -r)]
        for a, c in ((180, (22, 104, 178)), (270, (240, 240, 238)), (0, (22, 104, 178)), (90, (240, 240, 238))): d.pieslice(box, a, a + 90, fill=c); e.pieslice(box, a, a + 90, fill=0)
        bar([(-r, 0), (r, 0)], .025); bar([(0, -r), (0, r)], .025); f = ImageFont.truetype(HEAVY, int(.185 * W))
        for s, a in (("B", 42), ("M", 0), ("W", -42)):                                                      # letters stand on the ring
            b = f.getbbox(s); q = 260; t = Image.new("L", (q, q), 0); ImageDraw.Draw(t).text((q / 2 - (b[0] + b[2]) / 2, q / 2 - (b[1] + b[3]) / 2), s, font=f, fill=255); t = t.rotate(a, resample=Image.BICUBIC); x, y = P(-.80 * math.sin(math.radians(a)), .80 * math.cos(math.radians(a))); o = (int(x - q / 2), int(y - q / 2)); im.paste(Image.new("RGB", t.size, (236, 238, 240)), o, t); m.paste(255, (*o, o[0] + q, o[1] + q), t)
    elif kind == "ford":
        fill(.975, (14, 40, 108), 0, .94); fill(.93, SILVER, 1, .84); fill(.905, (14, 40, 108), 0, .78); word("Ford", SCRIPT, .285, (0, .02), (236, 238, 240), True, 1.22)
    elif kind == "vw":
        fill(.96, BLACK); fill(.93, SILVER, 1); fill(.80, BLACK); bar([(-.40, .80), (0, .02), (.40, .80)], .135); bar([(-.76, .42), (-.36, -.70), (0, -.02), (.36, -.70), (.76, .42)], .135); bar([(-.13, .03), (.13, .03)], .05, BLACK, 0)
        for q, c in ((d, SILVER), (e, 255)): q.ellipse([*P(-.93, .93), *P(.93, -.93)], outline=c, width=int(.065 * W))
    elif kind == "opel":
        fill(.97, BLACK); fill(.94, SILVER, 1); fill(.76, BLACK)
        for q, c in ((d, SILVER), (e, 255)): q.polygon([P(*p) for p in ((-.95, .27), (.34, .27), (.06, -.03), (.95, -.27), (-.34, -.27), (-.06, .03))], fill=c)
    elif kind == "renault":                                                                             # lozenge of 1972: one line that runs round three and a half times, half a step further in at the top and at the bottom, so that nothing closes
        fill(1, BLACK); step = .150; sides = [(1, 1), (1, -1), (-1, -1), (-1, 1)]; k = [.90 - step * .5 * (q // 2) for q in range(14)]; meet = lambda a, u, b, v: tuple(np.linalg.solve(np.array([a, b], float), [u, v]))      # a side is the line x * sx + y * sy = k
        bar([meet(sides[3], k[0], sides[0], k[0]), *(meet(sides[(q - 1) % 4], k[q - 1], sides[q % 4], k[q]) for q in range(1, 14)), meet(sides[1], k[-1], sides[2], k[-1])], .082)
    elif kind == "lancia":
        fill(.95, (18, 44, 120)); c = (0, .06)
        for r, w_ in ((.66, .11),):
            for q, col in ((d, SILVER), (e, 255)): q.ellipse([*P(c[0] - r, c[1] + r * W / H), *P(c[0] + r, c[1] - r * W / H)], outline=col, width=int(w_ * W / 2))
        for a in (90, 210, 330): bar([c, (c[0] + .62 * math.cos(math.radians(a)), c[1] + .62 * math.sin(math.radians(a)) * W / H)], .085)
        bar([(-.80, .62), (-.80, -.20)], .050); bar([(-.80, .74), (-.80, .60)], .11)                # the lance that carries the flag
        for q, col, metal in ((d, SILVER, 0), (e, 255, 1)): q.rectangle([*P(-.82, .29), *P(.80, -.17)], fill=col)
        for q, col in ((d, (18, 44, 120)), (e, 0)): q.rectangle([*P(-.76, .25), *P(.76, -.13)], fill=col)
        word("LANCIA", WIDE, .175, (0, .06), (236, 238, 240), True, .98)
    elif kind == "stripes":                                                                             # M of the M3: three leaning stripes in colour, then the letter
        for i, c in enumerate(((70, 140, 205), (32, 34, 96), (196, 30, 44))): a, l, w_ = -1.02 + i * .27, .30, .27; q = [P(a - (l if i == 0 else 0), -1), P(a + w_, -1), P(a + w_ + l, 1), P(a + l, 1)]; d.polygon(q, fill=c); e.polygon(q, fill=0)
    size = (640, max(8, H // 2)); return np.asarray(im.resize(size, Image.LANCZOS), np.float32) / 255, np.asarray(m.resize(size, Image.LANCZOS), np.float32) / 255


class Ground:
    """What the badge sits on: height towards the eye over a place, from the parts that are there already."""
    def __init__(self, c, view):
        self.R, self.U, self.E = (np.array(a, float) for a in VIEW[view]); self.ray = S.surface(c, {o["name0"] for o in c.parts if o["node"] == "body" and o["kind"] != "glass"} - {"SPOILER_R", "PIN", "WIPER", "TOW", "GLASS", "MIRROR", "ROUNDEL", "RING", "BADGE", "PLATE", "ANTENNA", "JOINT"})
    def height(self, a, b): p, _ = self.ray(tuple(self.R * a + self.U * b + self.E * 4), tuple(-self.E)); return float(np.array(p) @ self.E) if p else None
    def sheet(self, a, b, w, h):
        """Smooth height over a badge: a plane that follows the skin and lies on what stands out furthest."""
        A, B = (q.ravel() for q in np.meshgrid(np.linspace(-.5, .5, 13) * w + a, np.linspace(-.5, .5, 7) * h + b)); H = np.array([self.height(x, y) or np.nan for x, y in zip(A, B)]); k = np.isfinite(H) & (H > np.nanmax(H) - max(.05, .35 * w)); F = lambda x, y: np.stack([np.ones_like(x), x - a, y - b, (x - a) ** 2], 1); u = np.ones(k.sum(), bool)
        for _ in range(6): s = np.linalg.lstsq(F(A[k][u], B[k][u]), H[k][u], rcond=None)[0]; r = H[k] - F(A[k], B[k]) @ s; u = r > -.0015 if (r > -.0015).sum() > 8 else r > np.median(r) - .003     # ribs: only their faces count
        up = float(np.clip((H[k] - F(A[k], B[k]) @ s).max(), 0, .003))
        return lambda x, y: up + F(np.asarray(x, float), np.asarray(y, float)) @ s
    def at(self, a, b, e): return np.outer(a, self.R) + np.outer(b, self.U) + np.outer(e, self.E)


def badge(c, ob, kind, view, a, b, w, h): ob["badge"] = f"{kind}|{view}|{a}|{b}|{w}|{h}"


def disc(c, g, kind, view, a, b, w, h, thick=.0045):
    """Badge with a face that bulges a little and a rounded edge."""
    f = g.sheet(a, b, w, h); q = np.array(outline(kind)); rings = []
    for k, e in ((1, -.012), (1, thick * .55), (.985, thick * .86), (.95, thick), (.62, thick * 1.18), (.30, thick * 1.30)): x, y = a + q[:, 0] * w / 2 * k, b + q[:, 1] * h / 2 * k; rings.append([tuple(p) for p in g.at(x, y, f(x, y) + e)])
    bm = S.loft(rings); bm.verts.ensure_lookup_table(); bm.normal_update(); face = max(bm.faces, key=lambda t: t.calc_center_median().dot(S.Vector(g.E)) if len(t.verts) > 4 else -9)
    if face.normal.dot(S.Vector(g.E)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    badge(c, c.add("EMBLEM", bm, "emblem", smoothing=50), kind, view, a, b, w, h)


def drawn(c, g, text, view, a, b, size, mat, thick):
    """Raised letters in the hand of the maker (names.py): strokes with a chamfered edge. Flat, so that strokes that cross lie in one plane."""
    lines, W = names.strokes(text); f = g.sheet(a, b, W * size, size); bm = bmesh.new(); small = text.islower(); edge = min(.0006, .25 * names.NAMES[text][1] * size / 2) / (names.NAMES[text][1] * size / 2)
    for q, side, closed in lines:
        part = bmesh.new(); ring = []
        for p, e in zip(q, side):
            row = []
            for k, h in ((1, -.004), (1, thick * .75), (1 - edge, thick), (edge - 1, thick), (-1, thick * .75), (-1, -.004)): x, y = a + (p[0] + e[0] * k - W / 2) * size, b + (p[1] + e[1] * k - .5) * size; row.append(part.verts.new(g.at([x], [y], [h])[0]))
            ring.append(row)
        n = len(ring)
        for i in range(n if closed else n - 1):
            for u in range(5): part.faces.new((ring[i][u], ring[i][u + 1], ring[(i + 1) % n][u + 1], ring[(i + 1) % n][u]))
        if not closed: part.faces.new(ring[0]); part.faces.new(ring[-1][::-1])
        if not small:                                                      # capitals end on two straight lines
            for z, d in ((b - size / 2, -1), (b + size / 2, 1)):
                bmesh.ops.bisect_plane(part, geom=part.verts[:] + part.edges[:] + part.faces[:], dist=1e-6, plane_co=tuple(g.U * z), plane_no=tuple(g.U * d), clear_outer=True); hole = [e for e in part.edges if e.is_boundary and all(abs(float(np.array(v.co) @ g.U) - z) < 1e-5 for v in e.verts)]
                if hole: bmesh.ops.holes_fill(part, edges=hole)
        for v in part.verts: x, y = np.array(v.co) @ g.R, np.array(v.co) @ g.U; v.co = v.co + S.Vector(g.E) * float(f([x], [y])[0])
        bmesh.ops.recalc_face_normals(part, faces=part.faces); part.normal_update(); me = bpy.data.meshes.new("w"); part.to_mesh(me); part.free(); bm.from_mesh(me)
    bm.normal_update()
    if sum(q.normal.dot(S.Vector(g.E)) * q.calc_area() for q in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    c.add("LETTERS", bm, mat, smoothing=30)


def word(c, g, text, view, a, b, size, mat, font, thick=.003):
    """Raised letters, size = height of a capital."""
    if text in names.NAMES: return drawn(c, g, text, view, a, b, size, mat, thick)
    t = bpy.data.curves.new("w", "FONT"); t.body = text; t.font = bpy.data.fonts.load(font, check_existing=True); t.align_x = "CENTER"; t.resolution_u = 6; t.size = 1; t.extrude = .5; o = bpy.data.objects.new("w", t); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); cap = v[:, 1].max(); k = size / cap; x, y = a + (v[:, 0] - (v[:, 0].min() + v[:, 0].max()) / 2) * k, b + (v[:, 1] - cap / 2) * k; w = np.ptp(x); f = g.sheet(a, b, w, size); p = g.at(x, y, f(x, y) + np.where(v[:, 2] > 0, thick, -.010)); me.vertices.foreach_set("co", p.ravel()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(g_ < -.005 for g_ in [float(np.array(u.co) @ g.E - f([np.array(u.co) @ g.R], [np.array(u.co) @ g.U])[0]) for u in q.verts])], context="FACES"); bm.normal_update()
    if sum(q.normal.dot(S.Vector(g.E)) * q.calc_area() for q in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    c.add("LETTERS", bm, mat, smoothing=30)


PLATE_Z = dict(celica=.480, delta=.548, hf4wd=.548, quattro=.480, coupe=.480, m3=.465, golf=.478, renault=.500, subaru=.520, xr4x4=.520)              # middle of the front number plate, on the bumper


def front_plate(c, g, z, w=.44, h=.093):
    """Number plate flat on the front bumper."""
    far = max(g.height(x, y) or -9 for x in np.linspace(-w / 2, w / 2, 25) for y in np.linspace(z - h / 2, z + h / 2, 9)); q = np.array(S.rounded([(-w / 2, z - h / 2), (w / 2, z - h / 2), (w / 2, z + h / 2), (-w / 2, z + h / 2)], .006, 2)); c.add("PLATE_F", S.loft([[tuple(p) for p in g.at(q[:, 0], q[:, 1], np.full(len(q), far + e))] for e in (-.010, .003)]), "plate")


def tail_words(name):
    """Names on the tail of the drawn cars: painted, not raised. The player follows the car at 5 m, there a raised letter is six pixels high and falls into dots; a texture gets smaller smoothly."""
    return [] if name in ("delta", "hf4wd", "quattro", "coupe", "m3") else [q for q in CARS[name] if q[1] == "back" and len(q) == 7]


def put(c, name):
    ground = {}
    for q in CARS[name]:
        g = ground.get(q[1]) or ground.setdefault(q[1], Ground(c, q[1]))
        if q in tail_words(name): continue
        if len(q) == 6: disc(c, g, *q)
        else: word(c, g, *q)
    front_plate(c, ground.get("front") or Ground(c, "front"), PLATE_Z.get(name, .510), *((.325, .100) if name in ("delta", "hf4wd") else ()))


def paint(par, pos, obj, base, orm):
    """Lays the pictures onto their badges."""
    for i, s in par.get("badges", {}).items():
        k = np.nonzero(obj == i)[0]; kind, view, *n = s.split("|"); a, b, w, h = map(float, n); R, U, _ = (np.array(v, float) for v in VIEW[view]); im, metal = picture(kind, w, h); H, W = metal.shape
        x = np.clip(((pos[k] @ R - a) / w + .5) * W, 0, W - 1).astype(int); y = np.clip((.5 - (pos[k] @ U - b) / h) * H, 0, H - 1).astype(int); m = metal[y, x]; base[k] = im[y, x]; orm[k] = np.c_[1 - .6 * m, .26 - .06 * m, m]
