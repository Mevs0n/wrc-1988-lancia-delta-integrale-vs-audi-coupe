"""Colours of the 1980s cars: livery drawn as flat pictures (side, top) and laid on by position, panel gaps, dirt. Sponsors only as plain lettering and only on the bodies of real.py; stripes and number plates are drawn here."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
import emblems, names

PX = 1000; YL, YR = -2.4, 2.4; ZH = 1.7; XW = 1.0
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"; HEAVY = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; PLATE = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"; ITAL = "/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf"
MAT = dict(  # sRGB colour, clear coat, roughness, metal
    paint=((.93, .93, .91), 1, .35, 0), trim=((.10, .10, .105), .15, .55, 0), rubber=((.055,) * 3, 0, .6, 0), black=((.05,) * 3, 0, .55, 0), under=((.09, .085, .08), 0, .9, 0), chrome=((.90, .90, .90), .3, .14, 1), steel=((.50, .49, .47), 0, .38, 1), caliper=((.55, .10, .06), .3, .5, 0), tyre=((.085, .083, .08), 0, .85, 0), rim=((.90, .90, .87), .8, .38, 0), tyre_real=((.200, .194, .185), 0, .72, 0), rim_real=((.80, .79, .765), .6, .34, 0), under_real=((.150, .140, .125), 0, .9, 0), paint_real=((.835, .828, .795), 1, .35, 0),
    bulb=((.90, .88, .80), .2, .2, 0), reflector=((.86, .87, .88), 0, .16, 1), lamp_glass=((.80, .84, .86), .10, .05, 0), emblem=((.8, .8, .8), .6, .22, 1), strip=((.07, .12, .34), .6, .3, 0),
    glass=((.40, .36, .30), .05, .05, 0), mirror=((.8,) * 3, 1, .03, 1), lens_head=((.74, .77, .78), 1, .06, 0), lens_aux=((.80, .80, .74), 1, .06, 0), lens_fog=((.70, .70, .70), 1, .1, 0), smoke=((.050, .050, .055), 1, .08, 0), lens_amber=((.86, .38, .04), 1, .08, 0), lens_red=((.62, .03, .03), 1, .08, 0), lens_white=((.78, .78, .76), 1, .08, 0), cage=((.30, .30, .30), .4, .4, 0), red=((.80, .06, .05), .5, .4, 0), flap=((.075, .073, .07), .1, .6, 0), plate=((.92, .92, .88), .3, .4, 0))
GLOW = dict(head=(1, .93, .78), aux=(1, .93, .78), indicator=(1, .42, .02), rear=(.62, .012, .006), brake=(1, .012, .006), reverse=(1, .95, .85))


SOFT = .0016 * PX          # lines are as soft as a texel is wide (2 mm), or their edges come out as steps


class Picture:
    """Side view in metres (forward to the right) or top view (forward up)."""
    def __init__(self, w, h, ox, oy): self.im = Image.new("RGBA", (int(w * PX), int(h * PX)), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im); self.ox, self.oy, self.h = ox, oy, h; self.line = Image.new("L", self.im.size, 0); self.l = ImageDraw.Draw(self.line)
    def p(self, a): return ((a[0] - self.ox) * PX, (self.h - (a[1] - self.oy)) * PX)
    def poly(self, pts, c): self.d.polygon([self.p(a) for a in pts], fill=c)
    def band(self, path, c, w):
        """Stripe with the lower edge along path = [(x, y, offset scale)]."""
        self.poly([a for a in path] + [(x, y + w) for x, y in path[::-1]], c)
    def text(self, s, at, h, c, font=BOLD, mirror=False, turn=False):
        f = ImageFont.truetype(font, int(h * PX * 1.38)); b = self.d.textbbox((0, 0), s, font=f); x, y = self.p(at); t = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0)); ImageDraw.Draw(t).text((4 - b[0], 4 - b[1]), s, font=f, fill=c); t = t.transpose(Image.FLIP_LEFT_RIGHT) if mirror else t; t = t.rotate(180) if turn else t; self.im.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))
    def lay(self, im, at, w, h):
        """A finished picture (0 to 1) with its middle at a place, w by h metres."""
        x, y = self.p(at); q = Image.fromarray((im * 255).astype(np.uint8)).resize((int(w * PX), int(h * PX)), Image.LANCZOS); self.im.paste(q, (int(x - q.width / 2), int(y - q.height / 2)))
    def gap(self, pts, w=.005): self.l.line([self.p(a) for a in pts], fill=255, width=max(2, int(w * PX)), joint="curve")
    def read(self, x, y):
        q = [((self.h - (y - self.oy)) * PX).ravel(), ((x - self.ox) * PX).ravel()]; a = np.asarray(self.im, np.float32) / 255; m = nd.gaussian_filter(a[..., 3], SOFT); a = np.dstack([nd.gaussian_filter(a[..., k] * a[..., 3], SOFT) / np.maximum(m, 1e-4) for k in range(3)] + [m]); g = np.asarray(self.line.filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255; c = np.stack([nd.map_coordinates(a[..., k], q, order=1) for k in range(4)], 1); return c, nd.map_coordinates(g, q, order=1)


def numbers(car):
    """Where the game writes the start number: [side, forward or right, up or forward, height of the digits], and the number outside the championship."""
    y, z = dict(delta=(.20, .565), hf4wd=(.20, .565), quattro=(.12, .575)).get(car, (.16, .575)); return dict(usual=dict(delta="2", hf4wd="2", quattro="5").get(car) or FIELD[car]["n"], places=[["right", y, z - .045, .25], ["left", y, z - .045, .25], ["roof", 0, dict(quattro=-.35, m3=-.71).get(car, -.45), .36]])


def number(s, x, z, n, name, mirror):
    """Plate on the door: white, with a coloured head. The game writes the number (NUMBERS)."""
    w, h = .46, .42; s.d.rounded_rectangle([*s.p((x - w / 2, z + h / 2)), *s.p((x + w / 2, z - h / 2))], 22, fill=(250, 250, 248, 255), outline=(20, 20, 24, 255), width=6); s.d.rectangle([*s.p((x - w / 2 + .012, z + h / 2 - .012)), *s.p((x + w / 2 - .012, z + h / 2 - .085))], fill=(22, 34, 84, 255)); s.text(name, (x, z + h / 2 - .049), .040, (255, 255, 255, 255), HEAVY, mirror)


BLUE = (24, 62, 156, 255)
W, K, RED, NAVY, SKY, GREEN, YEL, GREY, ORANGE = (245, 245, 242, 255), (22, 22, 26, 255), (204, 24, 32, 255), (20, 38, 108, 255), (74, 150, 214, 255), (0, 112, 62, 255), (246, 196, 20, 255), (132, 136, 142, 255), (232, 96, 24, 255)
# colours of the rest of the field, free after the works cars of 1988. Sponsors stand only where a source names them: Bastos and Motul on the BMW (Motor Sport, June 1988), Panach' on the green and white Sierra of Auriol (Corsica 1988). path: how the bands run over the side (low = along the sill and up at the back, slant = leaning bands, belt = level); bands: colour, from, to (m)
FIELD = dict(
    coupe=dict(n="25", path="slant", bands=[(GREY, -.86, -.98), (RED, -1.02, -1.22), (K, -1.26, -2.6)], tail=K, name=("quattro", (-1.84, .835), .072, W, ITAL), low=("AUDI", (-.235, .485), .045, K), hood=[("AUDI", 1.45, .13, K)], roof=[(K, .66, .74)]),
    sierra=dict(full=True, n="6", path="low", bands=[(GREEN, -.40, .02), (YEL, .035, .055), (GREEN, .070, .115)], name=("COSWORTH", (-.25, .350), .026, W, ITAL), low=("PANACH'", (-.25, .420), .045, W), ads=[("FORD", (-1.88, .742), .036, W)], hood=[("PANACH'", 1.42, .078, GREEN)], roof=[(GREEN, .30, .42), (YEL, .44, .46)]),
    xr4x4=dict(full=True, n="3", path="low", bands=[(NAVY, -.40, .02), (SKY, .035, .085), (NAVY, .10, .115)], name=("4x4", (-1.90, .72), .070, W, ITAL), low=("FORD", (-.52, .400), .046, W), roof=[(NAVY, .30, .42), (SKY, .44, .49)]),
    m3=dict(full=True, n="10", path="low", bands=[(RED, -.40, .03), (K, .045, .060)], name=("BASTOS", (-.52, .485), .095, W, HEAVY), low=("MOTUL", (-.52, .385), .042, W), ads=[("M3", (-1.90, .760), .085, W), ("MOTUL", (.82, .790), .040, K)], hood=[("BASTOS", 1.45, .083, RED)], roof=[(RED, .30, .44), (K, .455, .47)]),
    mazda=dict(full=True, n="5", path="low", bands=[(NAVY, -.40, -.05), (RED, -.035, .02), (ORANGE, .032, .062)], name=("323 4WD", (-.27, .355), .036, W, ITAL), low=("MAZDA", (-.27, .425), .050, W), roof=[(NAVY, .40, .50), (RED, .52, .56)]),
    celica=dict(n="7", path="slant", bands=[(GREEN, 1.02, .82), (RED, .78, .58), (GREEN, -.98, -1.20), (RED, -1.24, -1.46)], name=("GT-FOUR", (-.27, .665), .046, K, ITAL), low=("TOYOTA", (-.27, .385), .050, K), roof=[(GREEN, .28, .38), (RED, .40, .50)]),
    supra=dict(full=True, n="2", path="low", bands=[(RED, -.40, -.10), (ORANGE, -.085, -.02), (YEL, -.005, .04)], name=("SUPRA", (-1.88, .752), .036, W, ITAL), low=("TOYOTA", (-.27, .400), .050, W), roof=[(RED, .34, .44), (ORANGE, .46, .51), (YEL, .53, .56)]),
    golf=dict(n="14", path="belt", bands=[(NAVY, .44, .52), (SKY, .53, .58), (YEL, .59, .615)], name=("GTI 16V", (-.25, .665), .040, NAVY, ITAL), low=("VOLKSWAGEN", (-.25, .385), .026, NAVY), roof=[(NAVY, .42, .50), (SKY, .51, .55)]),
    kadett=dict(n="11", path="slant", bands=[(YEL, -.30, -.72), (K, -.76, -.86), (GREY, -.90, -1.00)], name=("GSI 16V", (-.27, .345), .034, K, ITAL), low=("OPEL", (-.24, .415), .050, K), roof=[(YEL, .30, .46), (K, .48, .52)]),
    renault=dict(full=True, n="9", paint=(.93, .74, .06), path="low", bands=[(K, -.40, -.02), (W, .0, .045)], name=("TURBO", (-.27, .355), .044, W, ITAL), low=("RENAULT", (-.27, .430), .040, W), roof=[(K, .36, .50), (W, .52, .56)]),
    nissan=dict(full=True, n="8", path="slant", bands=[(BLUE, 1.62, .92), (RED, .86, .50), (BLUE, -.62, -1.34), (RED, -1.40, -2.9)], tail=RED, name=("200SX", (-1.88, .742), .036, W, ITAL), low=("NISSAN", (-.27, .400), .050, NAVY), hood=[("NISSAN", 1.42, .12, NAVY)], roof=[(BLUE, .54, .70)]),
    subaru=dict(n="17", path="belt", bands=[(NAVY, .40, .53), (RED, .545, .575), (YEL, .585, .605)], name=("4WD", (-1.90, .72), .065, NAVY, ITAL), low=("SUBARU", (-.12, .335), .034, NAVY), roof=[(NAVY, .36, .50), (RED, .52, .55)]))


def field(car, plate=True):
    """The same four pictures as livery(), from the lines of FIELD. plate=False: the doors without the plate, for the paint under the sheet that carries it."""
    q = FIELD[car]; out = []; four = car in ("subaru", "xr4x4")
    for mirror in (False, True):
        s = Picture(YR - YL, ZH, YL, 0)
        for c, a, b in q["bands"]:
            if q["path"] == "slant": s.poly([(a + .2, .2), (b + .2, .2), (b - .775, 1.5), (a - .775, 1.5)], c)
            elif q["path"] == "belt": s.poly([(-1.25, a), (1.25, a), (1.25, b), (-1.25, b)], c)          # ends in the wheel openings, the bumpers follow
            else: path = [(2.3, .500), (.9, .515), (-.4, .560), (-1.2, .70), (-1.7, .88), (-2.4, 1.22)]; lo, hi = [(x, .05 if q.get("full") and a < -.3 else z + a) for x, z in path], [(x, z + b) for x, z in path]; s.poly(lo + hi[::-1], c)
        if plate: number(s, .16, .575, q["n"], "RALLYE 1988", mirror)
        for t, at, h, c, *f in (q["name"], q["low"], *q.get("ads", [])): s.text(t, at, h, c, f[0] if f else HEAVY, mirror)
        e = -.205 if four else -.46; s.gap([(.60, .90), (.62, .80), (.60, .29), (e + .02, .29), (e, .90)]); s.gap([(.72, .885), (.70, .28)], .004); s.gap([(e, .90), (e, 1.425)], .006); s.gap([(.60, .90), (.085, 1.425), (e, 1.425)], .004)
        if four: s.gap([(-.215, .90), (-.215, .29), (-.72, .29), (-.80, .42), (-.88, .70), (-.97, .80), (-.99, .90)])
        out.append(s)
    t = Picture(2 * XW, YR - YL, -XW, YL); y = 1.95 if car in ("coupe", "sierra", "celica", "supra", "nissan", "subaru", "xr4x4", "m3") else 1.86
    for s in (-1, 1):
        t.gap([(s * .70, .78), (s * .685, y)], .005)
        for c, a, b in q["roof"]: t.poly([(s * a, .2), (s * b, .2), (s * b, -1.6), (s * a, -1.6)], c); t.poly([(s * a, 2.4), (s * b, 2.4), (s * b, .19), (s * a, .19)], c)          # one stripe from the nose to the tail, only the windscreen between
    t.gap([(-.70, .785), (.70, .785)], .005); 
    for w, y_, h, c in q.get("hood", []): t.text(w, (0, y_), h, c, HEAVY, turn=True)
    if q.get("tail"): t.poly([(-1, -1.55), (1, -1.55), (1, -2.4), (-1, -2.4)], q["tail"])
    r = Picture(2 * XW, ZH, -XW, 0)
    if q.get("full"):                                                                                     # the colour of the sides goes on round the nose and the tail
        f = Picture(2 * XW, ZH, -XW, 0); c, _, b = q["bands"][0]; r.poly([(-1, .05), (1, .05), (1, 1.115 + b), (-1, 1.115 + b)], c); f.poly([(-1, .05), (1, .05), (1, .500 + b), (-1, .500 + b)], c)
        if q["path"] == "slant": f = Picture(2 * XW, ZH, -XW, 0); r = Picture(2 * XW, ZH, -XW, 0); r.poly([(-1, .05), (1, .05), (1, 1.2), (-1, 1.2)], q["tail"])          # bands that lean over the side do not reach the nose
        for c, a, b in q["bands"][1:] if q["path"] != "slant" else (): f.poly([(-1, .500 + a), (1, .500 + a), (1, .500 + b), (-1, .500 + b)], c)
    return (out[0], out[1], t, r, f) if q.get("full") else (out[0], out[1], t, r)


def livery(car):
    """→ right side, left side, top, back. On the left side the picture is read mirrored, so its letters are drawn mirrored."""
    if car in FIELD: return field(car)
    out = []
    for mirror in (False, True):
        s = Picture(YR - YL, ZH, YL, 0)
        brown, grey, red = (28, 26, 28, 255), (128, 132, 138, 255), (206, 22, 30, 255)
        for c, a, b in ((grey, -.78, -.92), (red, -.96, -1.16), (brown, -1.20, -2.45)): k = .75; s.poly([(a + .2, .2), (b + .2 if c != brown else b, .2), (b + .2 - k * 1.3 if c != brown else b, 1.5), (a + .2 - k * 1.3, 1.5)], c)
        number(s, .12, .575, "5", "RALLYE 1988", mirror); s.text("quattro", (-1.84, .835), .080, (245, 245, 245, 255), ITAL, mirror); s.text("AUDI SPORT", (.10, .312), .034, (20, 20, 24, 255), HEAVY, mirror)
        s.gap([(.60, .90), (.62, .80), (.60, .29), (-.44, .29), (-.46, .90)]); s.gap([(.72, .885), (.70, .28)], .004); s.gap([(-.46, .90), (-.46, 1.425)], .006); s.gap([(.60, .90), (.085, 1.425), (-.46, 1.425)], .004)
        out.append(s)
    t = Picture(2 * XW, YR - YL, -XW, YL)
    for s in (-1, 1): t.gap([(s * .70, .78), (s * .685, 1.90)], .005)
    t.gap([(-.70, .785), (.70, .785)], .005)
    t.poly([(-1, -1.02), (1, -1.02), (1, -2.4), (-1, -2.4)], brown); t.poly([(-1, -.84), (1, -.84), (1, -.98), (-1, -.98)], red); t.poly([(-1, -.74), (1, -.74), (1, -.80), (-1, -.80)], grey)
    for a, b, c in ((-.06, .06, red), (-.10, -.075, brown), (.075, .10, grey)): t.poly([(a, 2.2), (b, 2.2), (b, .75), (a, .75)], c)
    r = Picture(2 * XW, ZH, -XW, 0)                                                                          # back, read from behind: x to the right
    
    return out[0], out[1], t, r

def tail_names(car):
    """The names of emblems.tail_words() as a picture of the tail."""
    r = Picture(2 * XW, ZH, -XW, 0)
    for s, _, a, b, h, m, font in emblems.tail_words(car):
        c = dict(chrome=(214, 216, 218, 255), trim=(24, 24, 26, 255), red=(196, 24, 22, 255))[m]
        if s not in names.NAMES: r.text(s, (a, b), h, c, font); continue
        lines, w = names.strokes(s); up = (lambda v: v) if s.islower() else (lambda v: min(1, max(0, v)))
        for p, e, closed in lines:
            edge = [[(a + (u[0] + d[0] * k - w / 2) * h, b + (up(u[1] + d[1] * k) - .5) * h) for u, d in zip(p, e)] for k in (1, -1)]
            for i in range(len(p) - (not closed)): j = (i + 1) % len(p); r.poly([edge[0][i], edge[0][j], edge[1][j], edge[1][i]], c)
    return r


def ribbon(s, path, bands):
    """Bands beside a curve: path = points (forward or right, up), rounded by a spline; bands = colour, from, to (m) to the right of the way, or two pairs when they get wider or narrower on the way."""
    from scipy.interpolate import PchipInterpolator as Curve
    p = np.array(path, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.linspace(0, t[-1], 160); q = np.c_[Curve(t, p[:, 0])(u), Curve(t, p[:, 1])(u)]; d = np.gradient(q, axis=0); n = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1, keepdims=True); f = (u / t[-1])[:, None]
    for c, a, b in bands: a, b = (np.array([v, v] if np.isscalar(v) else v, float) for v in (a, b)); lo, hi = q + n * (a[0] + (a[1] - a[0]) * f), q + n * (b[0] + (b[1] - b[0]) * f); s.poly([tuple(x) for x in lo] + [tuple(x) for x in hi[::-1]], c)


def martini(car):
    """Works Lancia of 1988 on the body of real.py: white, with the Martini bands as an arrow on the rear pillar and as a fan over the front wings, after a photograph of the works car (RAC Rally, November 1987). Names of the sponsors in plain lettering, no emblems. → right, left, top, back, front."""
    navy, sky, red, ink, out = (16, 24, 62, 255), (62, 142, 196, 255), (200, 30, 36, 255), (18, 18, 22, 255), []
    lines = lambda a, b: [(c, a + (b - a) * u, a + (b - a) * v) for c, u, v in ((navy, 0, .16), (sky, .16, .40), (navy, .40, .58), (sky, .58, .82), (navy, .82, 1))]; bands = [*lines(0, .36), (red, .36, .74), *lines(.74, 1)]
    def between(s, keys, m=None):                                                                       # bands between four ways of equally many points: outer edge, both edges of the red one, other edge
        a, b, c, d = (np.array(q, float) for q in keys); a, b, c, d = (q * [m, 1] if m else q for q in (a, b, c, d))
        for p, q, group in ((a, b, lines(0, 1)), (b, c, [(red, 0, 1)]), (c, d, lines(0, 1))):
            for k, u, v in group: s.poly([tuple(e) for e in p + (q - p) * u] + [tuple(e) for e in (p + (q - p) * v)[::-1]], k)
    def bend(p):                                                                                          # three points → a way with a rounded corner
        a, b, c = (np.array(q, float) for q in p); l = b + (a - b) * .13; r = b + (c - b) * .13; t = np.linspace(0, 1, 12)[:, None]; return np.concatenate([[a], (1 - t) ** 2 * l + 2 * t * (1 - t) * b + t * t * r, [c]])
    for mirror in (False, True):
        s = Picture(YR - YL, ZH, YL, 0); t = lambda w, y, z, h, c=ink, f=HEAVY: s.text(w, (y, z), h, c, f, mirror)
        # places read off the photograph with the camera worked out from the lamps, handles and window corners of the model
        between(s, [bend(q) for q in ([(-.70, 1.50), (-1.445, .930), (-.25, .34)], [(-.84, 1.50), (-1.525, .905), (-.64, .30)], [(-.88, 1.50), (-1.645, .895), (-.87, .30)], [(-.93, 1.50), (-1.745, .905), (-1.12, .30)])])
        between(s, ([(1.15, .95), (1.213, .885), (1.298, .772), (1.375, .612)], [(1.33, .95), (1.396, .875), (1.486, .799), (1.650, .612)], [(1.50, .95), (1.597, .851), (1.701, .769), (1.825, .612)], [(1.75, .95), (1.860, .805), (1.980, .720), (2.100, .612)]))        # down the wing as far as the bumper
        number(s, .20, .565, "2", "RALLYE 1988", mirror); s.poly([(-.975, .762), (-.285, .762), (-.285, .618), (-.975, .618)], ink); t("MARTINI", -.63, .690, .086, W)
        t("MAGNETI MARELLI", 1.660, .545, .0165); t("WEBER", 1.660, .505, .024, red); t("CARELLO", 1.660, .465, .021)
        for k, w in enumerate(("MICHELIN", "FIAT", "SPARCO", "BREMBO", "GARRETT", "SPEEDLINE")): t(w, .66, .770 - .040 * k - .034 * (k > 3), .021)
        out.append(s)
    t = Picture(2 * XW, YR - YL, -XW, YL)
    for m in (-1, 1):                                                                                    # the same bands on the bonnet: together at the foot of the screen, apart towards the lamps
        between(t, ([(.44, .90), (.53, 1.005), (.619, 1.10), (.706, 1.213), (.80, 1.33)], [(.41, .90), (.499, 1.062), (.60, 1.20), (.683, 1.396), (.80, 1.55)], [(.32, .90), (.469, 1.094), (.55, 1.31), (.645, 1.597), (.80, 1.80)], [(.30, .90), (.39, 1.12), (.49, 1.38), (.60, 1.72), (.80, 2.15)]), m)
        t.text("MICHELIN", (m * .24, 1.835), .042, ink, HEAVY, turn=True)
    t.text("MARTINI", (0, 1.50), .105, ink, HEAVY, turn=True); t.text("LANCIA", (0, 1.26), .070, navy, HEAVY, turn=True); t.text("MARTINI RACING", (0, .02), .080, navy, HEAVY, turn=True)
    r = Picture(2 * XW, ZH, -XW, 0)
    for c, u, v in bands: r.poly([(-1, 1.000 - .125 * u), (1, 1.000 - .125 * u), (1, 1.000 - .125 * v), (-1, 1.000 - .125 * v)], c)
    f_ = plate_picture(car, True, .465, .122); r.lay(f_, (0, .822), .465, .122); r.text("MARTINI RACING", (0, .520), .050, W, HEAVY); r.text("LANCIA", (-.41, .672), .034, navy, HEAVY); r.text("HF 4WD" if car == "hf4wd" else "integrale", (.41, .672), .032, red, ITAL); r.text("MICHELIN", (-.52, .520), .034, W, HEAVY); r.text("FIAT", (.52, .520), .036, W, HEAVY)
    f = Picture(2 * XW, ZH, -XW, 0)                                                                       # front, read from ahead: x to the left
    for m in (-1, 1): f.text("GARRETT", (m * .55, .5915), .0135, red, HEAVY, True)
    f.text("MARTINI RACING", (0, 1.277), .036, W, HEAVY, True); return *out, t, r, f


PLATES = dict(          # land and number. The two of the Lancias are of the right kind, "TO 34758H" is on a car of 1988; the others are made up after the rules of their land in 1988
    delta=("it", "TO 34758H"), hf4wd=("it", "TO 57236H"), coupe=("de", "IN", "NV 61"), quattro=("de", "IN", "NR 83"), m3=("de", "M", "DR 361"), celica=("de", "K", "AT 61"), supra=("de", "K", "AT 63"), golf=("de", "WOB", "VW 16"), kadett=("de", "GG", "KS 61"),
    sierra=("fr", "614 FRD 92"), renault=("fr", "372 EKR 92"), xr4x4=("gb", "E61 KEV"), mazda=("be", "DHR.361"), nissan=("ke", "KXB 361"), subaru=("ke", "KXC 417"))
DIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "D-DIN-Bold.otf")


def plate_picture(car, back, w, h):
    """One number plate, 2 pixels to the millimetre and more: pressed rim, pressed letters, on German ones the seals between town and letters."""
    land, *t = PLATES[car]; K = 2400; W, H = int(w * K), int(h * K); yellow = back and land in ("fr", "gb", "ke"); ground = (226, 178, 34) if yellow else (232, 232, 226); ink = (150, 24, 30) if land == "be" else (18, 18, 20); im = Image.new("RGB", (W, H), ground); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    if land not in ("gb", "ke"): d.rounded_rectangle([.004 * K, .004 * K, W - .004 * K, H - .004 * K], .008 * K, outline=255, width=int(.0032 * K))
    f = ImageFont.truetype(DIN, int((.64 if land == "it" else .70) * H / .70)); box = lambda s: f.getbbox(s); gap = int(.42 * H) if land == "de" else 0; words = [Image.new("L", (box(s)[2] - box(s)[0], int(.02 * H) + box("H")[3] - box("H")[1]), 0) for s in t]
    for q, s in zip(words, t): ImageDraw.Draw(q).text((-box(s)[0], -box("H")[1]), s, font=f, fill=255)
    room = .90 * W; full = sum(q.width for q in words) + gap * (len(words) - 1); k = min(1, room / full); x = (W - full * k) / 2; seal = None
    for i, q in enumerate(words):
        if i: seal = x + gap * k / 2; x += gap * k
        q = q.resize((max(1, int(q.width * k)), q.height), Image.LANCZOS); m.paste(255, (int(x), (H - q.height) // 2), q); x += q.width
    if seal: d.rectangle([seal - .10 * H, H / 2 - .035 * H, seal + .10 * H, H / 2 + .035 * H], fill=255)
    a = np.asarray(m, np.float32) / 255; out = np.asarray(im, np.float32) / 255; soft = nd.gaussian_filter(a, .0009 * K); slope = np.roll(soft, 3, 0) - np.roll(soft, -3, 0); out = out * (1 + .30 * np.clip(slope, -1, 1))[..., None]; out = out * (1 - a[..., None]) + np.array(ink) / 255 * a[..., None]
    if seal:
        p = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(p); r = .15 * H
        for y, c in ((.25, (196, 200, 204)), (.75, (222, 128, 40) if back else (60, 120, 190))): d.ellipse([seal - r, y * H - r, seal + r, y * H + r], fill=c); d.ellipse([seal - r * .5, y * H - r * .5, seal + r * .5, y * H + r * .5], fill=tuple(int(q * .8) for q in c))
        out = np.asarray(p, np.float32) / 255
    return np.clip(out, 0, 1)


def plates(pos, mat, car, base):
    """Number plate, wherever the car carries it."""
    for m, k in ((1, (mat == "plate") & (pos[:, 1] < 0)), (-1, (mat == "plate") & (pos[:, 1] > 0))):       # behind, and the one stuck on the front bumper
        if not k.any(): continue
        lo, hi = pos[k].min(0), pos[k].max(0); im = plate_picture(car, m > 0, hi[0] - lo[0], hi[2] - lo[2]); H, W = im.shape[:2]; u = (pos[k][:, 0] - lo[0]) / (hi[0] - lo[0]); u = u if m > 0 else 1 - u
        base[k] = im[np.clip((1 - (pos[k][:, 2] - lo[2]) / (hi[2] - lo[2])) * H, 0, H - 1).astype(int), np.clip(u * W, 0, W - 1).astype(int)]


def noise(p, step, seed):
    n = 64; g = nd.gaussian_filter(np.random.default_rng(seed).random((n, n, n)).astype(np.float32), .8, mode="wrap"); g = (g - g.mean()) / g.std(); return nd.map_coordinates(g, (p / step).T % n, order=1, mode="grid-wrap")


def dirty(base, orm, emit, cav, pos, nrm, mat, obj, node, body, side, inner, par):
    """How a car looks after some stages: joints between the panels, road film on the tail, fans of mud behind the wheels, wiped arcs on the glass, chalk white letters on the tyres."""
    from scipy.spatial import cKDTree
    x, y, z = pos.T; hub = np.char.startswith(node.astype(str), "wheel") | np.char.startswith(node.astype(str), "hub")
    # joints: where another panel is only millimetres away the light does not get in and dirt stays
    P = np.nonzero(body & (mat == "paint") & ~inner)[0]; near = np.full(len(pos), .02, np.float32); ids = [o for o in np.unique(obj[P]) if (obj[P] == o).sum() > 4000 and o not in par.get("sheets", ())]; cell = lambda q: q[np.unique(np.floor(pos[q] / .0014).astype(np.int64) @ np.array([1, 8192, 8192 * 8192]), return_index=True)[1]]
    thin = {o: cell(P[obj[P] == o]) for o in ids}
    for o in ids if len(ids) > 1 else ():
        other = np.concatenate([thin[k] for k in ids if k != o]); q = P[obj[P] == o]; lo, hi = pos[other].min(0) - .02, pos[other].max(0) + .02; q = q[((pos[q] > lo) & (pos[q] < hi)).all(1)]; d, _ = cKDTree(pos[other]).query(pos[q], distance_upper_bound=.02, workers=-1); near[q] = np.minimum(d, .02)
    if par.get("lids"): a, w, y0, y1 = par["lids"]; k = body & (nrm[:, 2] > .5) & (y > .8); d = np.maximum(np.abs(np.abs(x[k]) - a) - w, np.maximum(y0 - y[k], y[k] - y1)); own = on_hood(par, x[k], y[k]); near[k] = np.minimum(near[k], np.where(own, np.abs(d) + .0030, 1))            # lids of the lamps that come up
    if par.get("joints") is not None:                                                                    # beside the joints of a drawn car the sheet is darker for 3 mm: a joint is narrower than a pixel at some distances and fell into dots
        J = par["joints"]; d, i = cKDTree(J[:, :3]).query(pos[P], distance_upper_bound=.02, workers=-1); near[P] = np.minimum(near[P], np.minimum(d, .02) + .0045)
        k = d < .0165; w = P[k]; w = w[np.abs((nrm[w] * J[i[k], 3:]).sum(1)) < .55]; base[w] = .05          # walls of the joints: black whichever way they look, a white one tore the line of the gap
    if par.get("needles") is not None: near[par["needles"]] = .02          # a triangle narrower than a texel takes one colour from end to end: the dirt of the joint at its tip would run out over the sheet as a spike
    joint = np.clip((.0074 - near) / .0046, 0, 1); seam = np.clip((.018 - near) / .012, 0, 1); deep = joint * (.50 + .38 * np.clip(noise(pos, .11, 8) * .5 + .5, 0, 1)); base *= (1 - deep)[:, None]; cav *= 1 - .85 * deep; orm[:, 0] *= 1 - joint
    # letters of the tyre maker
    t = par.get("tyre"); k = np.nonzero((mat == "tyre") & (np.abs(nrm[:, 0]) > .55) & (nrm[:, 0] * x > 0))[0]
    if t and len(k):
        s = Picture(2.0, .1, -1, -.05); w = .74
        for a in (-.5, .5): s.text(t, (a, 0), .034, (205, 203, 196, 255), HEAVY)
        dy, dz = (y[k] - 1.23) * -np.sign(x[k]), z[k] - .325; r = np.hypot(dy, dz); c, _ = s.read(np.arctan2(-dy, dz) / np.pi, r - .258); base[k] = base[k] * (1 - .8 * c[:, 3:]) + c[:, :3] * .8 * c[:, 3:]
    # ---- mud
    cloud = noise(pos, .16, 1) * .5 + noise(pos, .045, 2) * .35 + noise(pos, .013, 3) * .30; fine = noise(pos, .0042, 4); mid = noise(pos, .0095, 7)
    run = noise(pos * [1, 1, .10], .011, 5); drag = noise(pos * [1, .16, 1], .014, 6)                                                    # drawn out downwards, and backwards along the side
    d = np.clip((.60 - z + .05 * cloud + .05 * drag) / .40, 0, 1) ** 1.6 * (.80 + .22 * cloud)                                        # low down everywhere
    for wy, reach, high in ((1.23, 1.15, .40), (-1.23, .62, .42)):                                         # fans behind the wheels
        b = (wy - .30 - y) / reach; f = (b > 0) & (b < 1.4) & (np.abs(x) > .55); e = .40 + high * .62 * np.clip(b, 0, 1) ** .7 + .10 * np.exp(-np.maximum(b, 0) * 7); q = np.clip((e - z) / .085 + .55 * cloud + .75 * drag, 0, 1) * np.clip(.25 + (e - z) * 2.6 + .25 * drag, 0, 1) * np.clip(b * 9, 0, 1) * np.clip((1.4 - b) * 2, 0, 1); d = np.maximum(d, f * q * .90 * np.clip((nrm[:, 1] + .75) / .5, 0, 1))
    low = np.clip((1.02 - z) / .72, 0, 1); back = np.clip((-1.52 - y) / .22, 0, 1) * (nrm[:, 1] < .2); drip = np.clip((run - 1.15) / .5, 0, 1) * np.clip(low * 1.6, 0, 1); splash = np.maximum(fine, mid * .98) > 3.25 - 1.55 * low      # the tail: a thin film that thickens downwards, threads that have run, sharp splashes
    tail = back * np.clip(.05 + .62 * low ** 1.7 * (1 + .25 * cloud) + .22 * drip + np.where(splash, .14 + .30 * low, 0), 0, .92); tail *= 1 - (0 if par.get("whole") else .65) * ((z > .572) & (z < .64) & (y < -1.6)); d = np.maximum(d, tail)
    speck = np.where(np.maximum(fine, mid * .97) > 3.25 - 1.35 * np.clip((.80 - z) / .50, 0, 1), .62, 0) * (z < .95); d = np.maximum(d, speck); d = np.maximum(d, .020 + .02 * np.clip(cloud, 0, 1)); d = np.maximum(d, seam * .30 * np.clip(1.1 - z * .6, 0, 1) * body)
    d = np.clip(d + d * (1 - d) * np.clip(.42 * fine + .42 * mid, -1, 1.2), 0, .95)                          # dried spray is made of spots, not of clouds
    k = body & ~hub & (y > -1.52); e = np.clip((d - .16) / .26, 0, 1); d = np.where(k, d * (1 - .75 * (1 - e * e * (3 - 2 * e))) + .22 * e * (1 - d), d)          # on the lacquer mud ends at an edge: thick or hardly any
    deep = np.clip((.80 - np.abs(x)) / .09, 0, 1); d = np.where(hub, np.clip(.34 + .30 * cloud + .10 * mid + .62 * deep, 0, .92), d); d = np.where(mat == "tyre", np.clip(.22 + .30 * cloud + .22 * mid + .45 * np.clip((np.abs(np.hypot(np.abs(y) - 1.23, z - .325) - .292)) / .034, 0, 1) ** 2, 0, .88), d); d = np.where(mat == "flap", np.clip(.05 + .06 * cloud + (.50 + .25 * cloud + .10 * mid) * np.clip((.235 + .03 * cloud - z) / .13, 0, 1), 0, .72), d); lens = np.char.startswith(mat.astype(str), "lens"); d = np.where(lens, d * .45, d)
    none = np.isin(mat, ("glass", "lamp_glass", "mirror", "reflector", "bulb", "strip")) | inner; d = np.where(none, 0, np.clip(d, 0, .94))[:, None]
    tone = np.where(hub[:, None], (.290, .245, .195), (.340, .283, .218)) * (1 + .10 * cloud + .10 * mid)[:, None]; base = base * (1 - d) + tone * d; orm[:, 0] *= 1 - d[:, 0]; orm[:, 1] = orm[:, 1] * (1 - d[:, 0]) + .88 * d[:, 0]; orm[:, 2] *= 1 - d[:, 0]
    # panes: film of dust, wiped arcs on the screen and at the back
    k = mat == "glass"; film = .035 + .02 * cloud[k]; gx, gy, gz = x[k], y[k], z[k]; h = np.hypot(gy - .86, gz - .93); front = (gy > .25) & (np.abs(gx) < .66); arcs = np.zeros(len(gx), bool)
    for px in (-.30, .24): r = np.hypot(gx - px, h + .02); arcs |= (r > .13) & (r < .53) & (gx - px < .20 + .2 * h)
    film = np.where(front, np.where(arcs, .006 + .006 * (np.abs(((np.hypot(gx + .30, h) * 90) % 1) - .5) < .06), film * 1.5), film)
    rear = gy < -1.1; h2 = np.hypot(gy + 1.62, gz - 1.05); r = np.hypot(gx - .06, h2 + .02); wiped = (r > .10) & (r < .47) & (gx < .30); film = np.where(rear, np.where(wiped, .004, np.clip(.055 + .03 * cloud[k], .012, .13)), film); orm[k, 0] = np.clip(film, .008, .4); base[k] = np.where((rear | front)[:, None], (.40, .37, .33), base[k])
    k = mat == "lamp_glass"
    if k.any(): rib = .5 + .5 * np.cos(x[k] / .0085 * 2 * np.pi); orm[k, 0] = np.clip(.05 + .11 * rib ** 3 + .05 * np.clip(cloud[k], 0, 1), 0, .35)
    k = mat == "reflector"
    if k.any(): emit[k] = np.maximum(emit[k], .02)
    return base, orm, emit, cav


def on_hood(par, x, y):
    """Inside of the joint round the bonnet of a drawn car; everywhere on the others."""
    p = par.get("hood"); r = np.zeros(len(x), bool)
    if not p: return ~r
    for (a, b), (c, d) in zip(p, p[1:] + p[:1]):
        k = (b > y) != (d > y)
        if b != d: r ^= k & (np.abs(x) < (c - a) * (y - b) / (d - b) + a)
    return r


def near_arch(p, y, z):
    """How far outside of the nearer wheel opening (m), roughly."""
    r, k = p.get("arch", .385), p.get("archPow", 2.0); dy = np.abs(np.abs(y) - 1.23); dz = np.maximum(z - .325, 0); return ((dy ** k + dz ** k) ** (1 / k) - r)


def paint(car, par, pos, nrm, mat, obj, node, lights):
    """→ base (sRGB), orm, emit, cavity for every texel."""
    n = len(pos); base, orm, emit, cav = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.ones(n, np.float32)
    for m in np.unique(mat): k = mat == m; c, a, b, d = MAT.get(f"{m}_real", MAT[str(m)]); base[k] = c; orm[k] = (a, b, d)
    emblems.paint(par, pos, obj, base, orm); q = FIELD.get(car)
    if q and "paint" in q: base[mat == "paint"] = q["paint"]
    whole = par.get("whole"); works = car in ("delta", "hf4wd"); R, L, T, B, *F = (martini if works else livery)(car); x, y, z = pos.T; ax, ay, az = np.abs(nrm).T; P = mat == "paint"; body = node == "body"
    side = P & body & (ax >= az * .55) & (ax >= ay * .55) & (np.abs(x) > .55); side |= bool(whole) & P & body & (np.abs(x) > .70) & (z < .84) & (np.abs(y) > .8) & (az < .97) & (ay < .75); side |= bool(whole) & P & body & (np.abs(x) > (.635 if car in ("sierra", "xr4x4", "renault", "mazda") else .60)) & (y < -.8) & (z > .80) & (z < 1.02) & (ay < .75); side &= ~np.isin(obj, par.get("spoilers", ())); door = bool(whole) & P & body & (np.abs(x) > .66) & (y > .35) & (y < 1.02) & (z < .98) & (az < .96); side |= door & ~((np.abs(x) < .72) & (y < .80) & (z > .90)); side |= bool(whole) & bool(par.get("hood")) & P & body & ((y > .80) | (y > .66) & (z < .985)) & (y < 1.86) & (np.abs(x) > .50) & (z > .60) & (az > .3) & ~on_hood(par, x, y) & (nrm[:, 1] < .75) & ~np.isin(obj, par.get("spoilers", ())); front = bool(par.get("hood")) & (y > .95); top = P & body & ~side & (z > np.where(front, .55, .70 if whole else 0)) & (~front | on_hood(par, x, y)) & (bool(whole) | (y < .55) | (np.abs(x) < .655)) & ~(works & (y < -1.60) & (z < 1.02)) & (nrm[:, 2] > ay * .8); back = body & ~side & ~top & ((nrm[:, 1] < -.3) | works & (y < -1.60) & (nrm[:, 2] > .3)) & ((P) | (mat == "plate"))
    if whole and q and q.get("full"): lid = P & body & ~side & (y < -1.2) & (z < 1.10) & ~np.isin(obj, par.get("spoilers", ())); top &= ~lid; back |= lid          # the colour of the tail goes up to the glass; a border drawn by the slope of the sheet was ragged and ran through the names
    if whole: k = ~np.isin(obj, par.get("spoilers", ())); back &= k & (y < -1); top &= k          # edges of the slots in the nose look back too, they are not the tail
    if F: k = body & (P & ~side & ~top & (nrm[:, 1] > .3) | (mat == "strip")); c, _ = F[0].read(x[k], z[k]); base[k] = base[k] * (1 - c[:, 3:]) + c[:, :3] * c[:, 3:]; side &= mat != "strip"
    if works: k = P & body & ((y > 1.772) & (z > .484) & (z < .582) | (y < -1.47) & (z < .578)); base[k] = np.where(y[k] > 0, .045, .115)[:, None]; orm[k] = (.1, .5, 0); k = P & body & (z < .350) & (np.abs(y) < .95) & (np.abs(x) > .5); base[k] = .075; orm[k] = (.1, .6, 0)          # bumpers of 1988: in front one black strip with the indicators in it that ends round the corner, at the back dark below a white edge
    if whole and par.get("narrow"): k = P & body & (z > .955) & (z < 1.345) & (y > .19) & (y < .80) & (np.abs(x) > .48 + .20 * np.maximum(z - 1.10, 0)); base[k] = .05; orm[k] = (.1, .5, 0)          # black pillars beside the windscreen
    if car == "quattro" or q and q.get("tail"): base[P & body & ~side & ~top & (nrm[:, 1] < -.1) & (y < -1.2) & (z < 1.10) & ~np.isin(obj, par.get("spoilers", ()))] = np.array((q or {}).get("tail", (28, 26, 28))[:3]) / 255
    if whole: k = P & body & ~side & ~top & (np.abs(y) < 1.2) & (np.abs(x) > .60) & (z < (.99 if q and q.get("full") else .87)) & (nrm[:, 2] < .5); base[k] = .05; back &= ~k          # flanks of the door joints: dark, not in the colour of the tail
    g = np.zeros(n, np.float32); sheet = np.isin(obj, par.get("sheets", ())); r, l = field(car, False)[:2] if q and sheet.any() else (R, L); own = side & (sheet | (r is R))
    for k, pic, u, w in ((own & (x > 0), R, y, z), (own & (x <= 0), L, y, z), (side & ~own & (x > 0), r, y, z), (side & ~own & (x <= 0), l, y, z), (top & ~(bool(whole) & (y < -.3) & (z < 1.10)), T, x, y), (back, B, x, z)):
        if whole: k = k & ~np.isin(obj, par.get("mirrors", ()))                      # mirrors stay white
        c, l = pic.read(u[k], w[k]); c[:, 3] *= 1 if not whole else 1 - np.clip((z[k] - .99) / .0044 + .5, 0, 1) * ((y[k] > -.3) & side[k])          # the pillar is white too, its foot ends in a line as soft as the others: cut hard it had teeth
        l = l * (works or not whole); base[k] = base[k] * (1 - c[:, 3:]) + c[:, :3] * c[:, 3:]; g[k] = l
    if emblems.tail_words(car):          # whether the sheet there counts as back or, being a slope, as top
        k = P & body & (y < -1.2) & (nrm[:, 1] < .3) & (z > .86) & (z < 1.02) & (np.abs(x) < .72) & ~np.isin(obj, par.get("spoilers", ())); c, _ = tail_names(car).read(x[k], z[k]); base[k] = base[k] * (1 - c[:, 3:]) + c[:, :3] * c[:, 3:]
    k = (mat == "plate") & (y > 0) if works else mat == "plate"; base[k] = MAT["plate"][0]; plates(pos, np.where(k, mat, ""), car, base)
    if q and q.get("full"):
        k = P & body & (np.isin(obj, par.get("mirrors", ())) if whole else (np.abs(x) > .68) & (y > .2) & (y < .75) & (z > .88)) & ("paint" not in q); base[k] = MAT["paint_real"][0]                     # mirrors stay white
        k = P & body & ~side & ~top & (nrm[:, 2] > .3) & (np.where(y > 0, .53, .62) > z); base[k] = np.array(q["bands"][0][0][:3]) / 255        # upper face of the bumpers
    gap = g > .02; base[gap] *= (1 - .85 * g[gap])[:, None]; cav[gap] = 1 - .8 * g[gap]; orm[gap, 0] *= 1 - g[gap]
    # inside of pillars and roof
    inner = (mat == "paint") & ~np.isin(obj, [*par.get("spoilers", ()), *(par.get("mirrors", ()) if whole else ())]) & (z > .88) & (np.abs(x) < .78) & (y < .8) & (((nrm[:, 0] * x < 0) & (ax > .35)) | (nrm[:, 2] < -.3)); base[inner] = .16; orm[inner] = (0, .75, 0)
    if not whole and par.get("post"):                                                                       # frames of the doors: black between the panes
        k = (mat == "paint") & (z > .895) & (z < 1.425) & (np.abs(y - par["post"]) < .062) & (np.abs(x) > .60); base[k] = .06; orm[k] = (0, .55, 0)
    if par.get("flareMat") == "trim": k = P & body & (near_arch(par, y, z) < par["flareF"]["lip"] + .012) & (np.abs(x) > .70) & (z < .80); base[k] = .07; orm[k] = (0, .6, 0)
    # lenses: ribs and a bright reflector. tilt = red and green of the normal map; on the lenses it holds instead the place between the middle (.5) and the rim (a square lens is pressed into a disc), from which shade_lamp in car.wgsl draws the bowl behind the glass
    tilt = np.full((len(pos), 2), 128 / 255, np.float32)
    for i, l in enumerate(lights):
        k = obj == i
        if not k.any() or not str(mat[k][0]).startswith(("lens", "reflector", "bulb")): continue
        c = (pos[k].min(0) + pos[k].max(0)) / 2; h = np.maximum(np.ptp(pos[k], 0) / 2, 1e-3); q = (pos[k] - c) / h; r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2); rib = .5 + .5 * np.cos(pos[k][:, 0] / .011 * 2 * np.pi); hr = str(mat[k][0]) in ("lens_head", "lens_aux", "lens_fog")
        if str(mat[k][0]).startswith("lens") and i in par.get("lamps", ()): w = q[:, [0, 2]]; w = w * (np.abs(w).max(1) / np.maximum(r, 1e-6))[:, None] if (r > 1.12).any() else w; tilt[k] = .5 + .49 * np.clip(w, -1, 1); base[k] = (.90, .91, .92) if hr or str(mat[k][0]) == "lens_white" else MAT[str(mat[k][0])][0]
        elif str(mat[k][0]) != "reflector": base[k] *= ((.62 + .30 * rib + .18 * np.exp(-(r / .3) ** 2) - .28 * np.clip(r - .55, 0, 1)) if hr else (.70 + .30 * rib))[:, None]
        if str(mat[k][0]) == "reflector" and i in par.get("lamps", ()): m = np.maximum(np.abs(q[:, 0]), np.abs(q[:, 2])); w = q[:, [0, 2]] * ((m / np.maximum(r, 1e-6))[:, None] if (r > 1.12).any() else 1); tilt[k] = .5 + .49 * np.clip(w, -1, 1)
        if str(mat[k][0]) == "reflector":                                                               # bowl: bright in the middle, rings and flutes, dim towards the rim
            a = np.arctan2(q[:, 2], q[:, 0]); emit[k] = np.array(GLOW["head"]) * ((.05 + .70 * np.exp(-(r / .34) ** 2) + (.17 + .22 * np.exp(-(r / .75) ** 2) if whole else 0) + .14 * np.exp(-((r - .72) / .10) ** 2)) * (.72 + .28 * np.cos(a * 26)) * np.clip((1.02 - r) / .10, 0, 1))[:, None]; continue
        if str(mat[k][0]) == "bulb": emit[k] = np.array(GLOW["head"]) * (.06 + .94 * np.exp(-(r / .30) ** 2))[:, None]; base[k] = MAT["bulb"][0]; continue
        if l and whole and not hr:                                                                       # ribbed cover, dim reflector behind it, a small bright bulb
            row = .5 + .5 * np.cos(pos[k][:, 2] / .011 * 2 * np.pi); emit[k] = np.array(GLOW[l]) * ((.030 + .10 * np.exp(-(r / .75) ** 2) + .55 * np.exp(-(r / .24) ** 2)) * (.35 + .65 * rib) * (.75 + .25 * row))[:, None]
        elif l: emit[k] = np.array(GLOW[l]) * ((.30 + .70 * np.exp(-(r / .45) ** 2)) * (.75 + .25 * rib))[:, None]
    emit = np.where(emit <= .0031308, emit * 12.92, 1.055 * np.maximum(emit, 1e-9) ** (1 / 2.4) - .055)
    return *dirty(base, orm, emit, cav, pos, nrm, mat, obj, node, body, side, inner, par), tilt
