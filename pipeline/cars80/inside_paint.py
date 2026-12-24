"""Colours, roughness, bumps and lettering of the inside made by inside_shape.py. Everything is laid on by position: grain, wrinkle paint, cloth and dust from small tiles on the side the surface looks to, lettering from flat pictures on the frame of its panel."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.spatial import cKDTree

F = "/usr/share/fonts/truetype/"; SANS = next(p for p in (F + "liberation/LiberationSansNarrow-Bold.ttf", F + "liberation/LiberationSans-Bold.ttf", F + "dejavu/DejaVuSansCondensed-Bold.ttf", F + "dejavu/DejaVuSans-Bold.ttf") if os.path.exists(p))
DIGIT = next(p for p in (F + "dejavu/DejaVuSansMono-Bold.ttf", F + "liberation/LiberationMono-Bold.ttf", SANS) if os.path.exists(p))
# sRGB colour, clear coat, roughness, metal, bump tile, size of the tile (m), height of the bump (m)
MAT = dict(shell=((.600, .607, .605), .30, .42, 0, "peel", .10, 6e-6), cage=((.615, .622, .620), .45, .36, 0, "peel", .10, 6e-6), vinyl=((.168, .167, .164), 0, .56, 0, "grain", .16, 22e-5), crinkle=((.155, .155, .157), 0, .52, 0, "wrinkle", .085, 11e-5), swpanel=((.140, .140, .142), 0, .44, 0, "peel", .10, 6e-6),
    foam=((.125, .125, .127), 0, .82, 0, "knit", .05, 14e-5), tie=((.055, .055, .055), 0, .45, 0, None, 1, 0), felt=((.180, .181, .184), 0, .93, 0, "felt", .11, 22e-5), rubber=((.110, .109, .107), 0, .68, 0, "peel", .10, 5e-6), plastic=((.155, .154, .152), 0, .46, 0, "peel", .06, 1.2e-5), blackgloss=((.045, .045, .046), .8, .30, 0, None, 1, 0),
    alu=((.66, .66, .65), 0, .40, .55, "brush", .10, 1.6e-5), chequer=((.66, .66, .65), 0, .40, 1, "chequer", .100, 11e-4), zinc=((.66, .64, .58), 0, .34, 1, None, 1, 0), chrome=((.83, .83, .83), 0, .16, 1, None, 1, 0), steel=((.33, .33, .33), 0, .45, 1, None, 1, 0), blackscrew=((.09, .09, .09), 0, .38, .3, None, 1, 0), brass=((.70, .58, .34), 0, .35, 1, None, 1, 0),
    bezel=((.105, .105, .108), .35, .30, 0, None, 1, 0), dial=((.03,) * 3, 0, .6, 0, None, 1, 0), dialglass=((1, 1, 1), 0, .05, 0, None, 1, 0), void=((.022, .022, .022), 0, .95, 0, None, 1, 0), floor=((.43, .435, .43), .08, .62, 0, "peel", .14, 5e-5), mirror=((.86, .87, .88), 0, .035, 1, None, 1, 0), strap=((.54, .055, .050), 0, .74, 0, "web", .024, 16e-5),
    redplastic=((.66, .055, .045), .3, .36, 0, None, 1, 0), redpaint=((.60, .045, .040), .8, .28, 0, "peel", .08, 6e-6), haldaface=((.085, .085, .087), .1, .42, 0, "peel", .10, 6e-6), haldadigits=((.04, .04, .04), .7, .3, 0, None, 1, 0), watchface=((.76, .75, .70), .75, .35, 0, None, 1, 0), paper=((.600, .585, .530), 0, .85, 0, "peel", .08, 1.5e-5), tape=((.105, .105, .120), .25, .38, 0, None, 1, 0),
    lamp_red=((.50, .035, .025), 1, .16, 0, None, 1, 0), lamp_amber=((.70, .30, .03), 1, .16, 0, None, 1, 0), lamp_green=((.05, .36, .12), 1, .16, 0, None, 1, 0), fuse_red=((.48, .105, .085), .5, .3, 0, None, 1, 0), fuse_blue=((.14, .21, .42), .5, .3, 0, None, 1, 0), fuse_yellow=((.62, .50, .16), .5, .3, 0, None, 1, 0), fuse_white=((.62, .62, .58), .5, .3, 0, None, 1, 0), fuse_green=((.13, .33, .17), .5, .3, 0, None, 1, 0),
    wire_red=((.52, .06, .05), .2, .45, 0, None, 1, 0), wire_black=((.06, .06, .06), .2, .5, 0, None, 1, 0), wire_blue=((.08, .16, .46), .2, .45, 0, None, 1, 0), wire_yellow=((.72, .56, .10), .2, .45, 0, None, 1, 0), wire_green=((.08, .32, .14), .2, .45, 0, None, 1, 0))
DUSTY = dict(shell=.55, cage=.35, vinyl=.42, crinkle=.20, swpanel=.12, foam=.45, felt=.28, rubber=.5, plastic=.25, floor=1.6, alu=.10, chequer=1.3, steel=.8, strap=.3); DUST = np.array([.52, .45, .355])


# ---------------------------------------------------------------- tiles: height 0..1, gradient per unit of the tile
def noise(n, lo, hi, seed, stretch=1.0):
    """Tileable noise with details between `lo` and `hi` waves per tile, mean 0, spread 1."""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((n, n))); y, x = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n, indexing="ij"); q = np.hypot(x * stretch, y); f *= np.exp(-(q / hi) ** 4) * (1 - np.exp(-(q / lo) ** 4)); a = np.fft.irfft2(f, (n, n)); return ((a - a.mean()) / a.std()).astype(np.float32)

def tiles(n=1024):
    r = np.random.default_rng(1); T = {}; g = (np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1).reshape(-1, 2) + .5) / n
    k = 58; p = (np.stack(np.meshgrid(np.arange(k), np.arange(k), indexing="ij"), -1).reshape(-1, 2) + .5 + r.uniform(-.42, .42, (k * k, 2))) / k; d = cKDTree(p, boxsize=1).query(g + .010 * np.stack([noise(n, 2, 14, 2).ravel(), noise(n, 2, 14, 3).ravel()], 1) % 1 % 1, 2)[0]; e = ((d[:, 1] - d[:, 0]) * k).reshape(n, n); T["grain"] = np.clip(e / .34, 0, 1) ** .7 * (.85 + .15 * noise(n, 2, 20, 4)) + .03 * noise(n, 60, 160, 5)
    T["wrinkle"] = 1 - np.abs(noise(n, 14, 46, 6)) * .8 + .12 * noise(n, 60, 160, 7); T["peel"] = .5 + .5 * noise(n, 8, 34, 8); y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij"); T["felt"] = .5 + .25 * noise(n, 25, 120, 9) + .30 * noise(n, 40, 200, 10, .3)
    T["knit"] = .5 + .5 * np.sin(2 * np.pi * (18 * x + .25 * np.sin(2 * np.pi * 18 * y))) * np.cos(2 * np.pi * 18 * y) * .8; T["web"] = .5 + .5 * np.sin(2 * np.pi * 8 * (x + y)) * np.sin(2 * np.pi * 8 * (x - y)); T["brush"] = .5 + .5 * noise(n, 10, 260, 11, .04); q = np.zeros((n, n))
    for i in range(4):
        for j in range(4):
            cx, cy, s = (j + .5) / 4, (i + .5) / 4, 1 if (i + j) % 2 else -1; u, v = ((x - cx) + s * (y - cy)) / math.sqrt(2), ((y - cy) - s * (x - cx)) / math.sqrt(2); q = np.maximum(q, np.clip(1.25 * (1 - (np.abs(u) / .125) ** 2.6 - (v / .030) ** 2), 0, 1))
    T["chequer"] = q; out = {}
    for k_, h in T.items(): h = nd.gaussian_filter(h.astype(np.float32), .8, mode="wrap"); out[k_] = np.stack([h, (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * n / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * n / 2], -1).astype(np.float32)
    return out


def soft(n=1024): return dict(big=noise(n, 1, 7, 20), mid=noise(n, 5, 40, 21), fine=noise(n, 30, 260, 22), scratch=scratches(n))
def scratches(n):
    im = Image.new("L", (n, n)); d = ImageDraw.Draw(im); r = np.random.default_rng(23)
    for _ in range(330):
        x, y, a, l = *r.uniform(0, n, 2), r.uniform(0, math.pi), r.exponential(.045) * n; [d.line([x + i * n - math.cos(a) * l, y + j * n - math.sin(a) * l, x + i * n + math.cos(a) * l, y + j * n + math.sin(a) * l], int(r.uniform(60, 255)), 1) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return np.asarray(im, np.float32) / 255

def look(t, u, v):
    """Tile at places u, v (in tiles), bilinear, repeating."""
    n = t.shape[0]; x, y = (u % 1) * n - .5, (v % 1) * n - .5; i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32); a, b = (x - i).astype(np.float32), (y - j).astype(np.float32); a, b = (a[:, None], b[:, None]) if t.ndim == 3 else (a, b); i0, i1, j0, j1 = i % n, (i + 1) % n, j % n, (j + 1) % n; return (t[j0, i0] * (1 - a) + t[j0, i1] * a) * (1 - b) + (t[j1, i0] * (1 - a) + t[j1, i1] * a) * b


# ---------------------------------------------------------------- lettering
INK = (226, 224, 214)
class Plate:
    """Flat picture on a frame: x to the right, y up, in metres."""
    def __init__(self, M, w, h, mats, px=14000, over=True, near=.02): self.M, self.w, self.h, self.mats, self.px, self.near = np.array(M, np.float64), w, h, mats, px, near; self.im = Image.new("RGBA", (int(w * px), int(h * px)), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def q(self, x, y): return ((x + self.w / 2) * self.px, (self.h / 2 - y) * self.px)
    def text(self, s, x, y, h, c=INK, anchor="mm", font=SANS, turn=0):
        f = ImageFont.truetype(font, max(6, int(h * self.px * 1.38)))
        if not turn: self.d.text(self.q(x, y), s, font=f, fill=(*c, 255), anchor=anchor); return
        b = self.d.textbbox((0, 0), s, font=f); t = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0)); ImageDraw.Draw(t).text((4 - b[0], 4 - b[1]), s, font=f, fill=(*c, 255)); t = t.rotate(turn, expand=True, resample=Image.BICUBIC); a, b_ = self.q(x, y); self.im.alpha_composite(t, (int(a - t.width / 2), int(b_ - t.height / 2)))
    def box(self, x0, y0, x1, y1, fill=None, line=None, w=.0004, r=0): a, b = self.q(x0, y1), self.q(x1, y0); self.d.rounded_rectangle([*a, *b], r * self.px, fill=fill and (*fill, 255), outline=line and (*line, 255), width=max(1, int(w * self.px)))
    def line(self, pts, w, c=INK): self.d.line([self.q(*p) for p in pts], fill=(*c, 255), width=max(1, int(w * self.px)))
    def disc(self, x, y, r, c): self.d.ellipse([*self.q(x - r, y + r), *self.q(x + r, y - r)], fill=(*c, 255))
    def tape(self, s, x, y, h=.0042, c=(28, 28, 32), turn=0):
        """Embossed tape: white letters on a dark strip, stuck on a little crooked."""
        f = ImageFont.truetype(SANS, int(h * self.px * 1.38)); w = f.getlength(s) + h * self.px * 1.6; t = Image.new("RGBA", (int(w), int(h * self.px * 2.1)), (*c, 255)); ImageDraw.Draw(t).text((w / 2, t.height / 2), s, font=f, fill=(222, 222, 216, 255), anchor="mm"); t = t.rotate(turn, expand=True, resample=Image.BICUBIC); a, b = self.q(x, y); self.im.alpha_composite(t, (int(a - t.width / 2), int(b - t.height / 2)))


WORDS = dict(delta=dict(sw=("POMPA 1", "POMPA 2", "LUCI", "FARI SUPPL.", "ABBAGL.", "TERGI", "VENT. RAD.", "VENT. INT.", "SBRINAT.", "TROMBE", "LUCE NAV.", "INTERF."), more=("BATTERIA", "AVVIAM.", "FUSIBILI"), tells=("GEN", "OLIO", "ABB", "FRENO"), trip=("TOTALE  km", "PARZIALE  km", "AZZERAM."), fire="ESTINTORE", tapes=("LUCE NAVIG.", "GIRI MAX 7500"), plate=("TO", "57236 H")),
    coupe=dict(sw=("PUMPE 1", "PUMPE 2", "LICHT", "ZUSATZ", "FERNL.", "WISCHER", "LÜFTER", "GEBLÄSE", "SCHEIBE", "HUPE", "LESEL.", "SPRECH."), more=("BATTERIE", "START", "SICHERUNGEN"), tells=("LADE", "ÖL", "FERNL.", "BREMSE"), trip=("GESAMT  km", "TEIL  km", "NULL"), fire="FEUERLÖSCHER", tapes=("LESELAMPE", "MAX 7000"), plate=("IN", "61 CQ")),
    field=dict(sw=("PUMP 1", "PUMP 2", "LIGHTS", "SPOTS", "MAIN", "WIPER", "FAN", "BLOWER", "DEMIST", "HORN", "MAP", "INTERC."), more=("BATTERY", "START", "FUSES"), tells=("GEN", "OIL", "MAIN", "BRAKE"), trip=("TOTAL  km", "STAGE  km", "RESET"), fire="EXTINGUISHER", tapes=("MAP LIGHT", "PRESS & HOLD"), plate=None))
PAINT = dict(delta={}, coupe=dict(shell=(.640, .638, .622), cage=(.640, .638, .622), strap=(.10, .10, .11)), field=dict(shell=(.520, .530, .540), cage=(.540, .550, .560), strap=(.10, .16, .42)))      # colours that differ from MAT


def lettering(I):
    """Everything that is written in the cabin."""
    T = I.Matrix.Translation; out = []; p = Plate(I.SW @ T((0, 0, .003)), .262, .19, ("swpanel", "plastic"), near=.0025); L = WORDS[I.NAME]; W = L["sw"]
    for (x, y), w in zip(I.SWITCHES, W): p.text(w, x, y + .0165, .0031 if len(w) < 9 else .0027); p.text("0", x - .0118, y - .0085, .0021)
    p.text(L["more"][0], .108, .0635, .0030, (222, 70, 52)); p.text(L["more"][1], .106, -.0165, .0030); p.line([(-.122, -.0265), (.094, -.0265)], .0005, (120, 120, 116)); p.text(L["more"][2], -.012, -.0295, .0024, (170, 168, 160))
    for row, y in enumerate((-.046, -.082)):
        for k in range(10): p.text(str(row * 10 + k + 1), -.012 - .0855 + k * .019, y - .0165, .0023, (190, 188, 180))
    out.append(p); p = Plate(I.FACE, .62, .165, (I.STYLE["plate"],), near=.004); [p.text(s, x, -.0745 if I.STYLE["hood"] else -.0695, .0030, (190, 188, 180) if I.STYLE["plate"] != "alu" else (24, 24, 26)) for s, x in zip(L["tells"], I.STYLE["tells"])]; out.append(p)
    kind, tx = I.STYLE["trip"]; M = I.frame((tx, .418, .772), (1, 0, 0), (0, -.93, .368)); G = (120, 120, 116)
    def counter(p, x, y, digits, w, h):                                                                   # wheels with figures, the last one red
        for k, c in enumerate(digits): u, last = x + (k - (len(digits) - 1) / 2) * w, k == len(digits) - 1; p.box(u - w * .47, y - h * .5, u + w * .47, y + h * .5, (214, 210, 196) if last else (20, 20, 21)); p.text(c, u, y, h * .59, (168, 30, 22) if last else (232, 230, 220)); [p.line([(u - w * .47, y + e * h * .48), (u + w * .47, y + e * h * .48)], .0012, (8, 8, 8)) for e in (-1, 1)]
    if kind == "twin":
        p = Plate(M @ T((0, 0, .012)), .19, .066, ("haldaface",), near=.004); p.text("HALDA", 0, .0255, .0050); p.text(L["trip"][0], -.042, -.0110, .0030); p.text(L["trip"][1], .042, -.0110, .0030); p.text(L["trip"][2], 0, -.0215, .0026, (180, 178, 170)); p.line([(-.066, -.0215), (-.030, -.0215)], .0004, G); p.line([(.030, -.0215), (.066, -.0215)], .0004, G); out.append(p)
        p = Plate(M @ T((0, 0, .0135)), .19, .066, ("haldadigits",), near=.004); counter(p, -.042, .008, "08412", .0128, .019); counter(p, .042, .008, "03765", .0128, .019); out.append(p)
    elif kind == "digital":
        p = Plate(M @ T((0, 0, .0118)), .17, .10, ("alu",), near=.003); K = (24, 24, 26); [p.text(t, x, y, .0027, K) for t, x, y in ((L["trip"][0], .058, .036), (L["trip"][1], .058, -.0085))]; [p.text(t, -.056 + k * .028, -.0375, .0025, K) for k, t in enumerate(("1", "2", "STOP", "CAL", L["trip"][2]))]; out.append(p)
        p = Plate(M @ T((0, 0, .0125)), .17, .10, ("haldadigits",), near=.004)
        for y, t in ((.029, "127.46"), (.001, "  4.83")): p.text("888.88", .036, y, .0150, (40, 9, 8), "rm", DIGIT); p.text(t, .036, y, .0150, (214, 44, 30), "rm", DIGIT)
        out.append(p); p = Plate(I.frame((.335, .470, .8752), (1, .06, 0), (0, -.02, 1)), .15, .107, ("paper",), px=9000, near=.003); K = (44, 46, 60); p.text("ZEITKARTE", -.030, .042, .0052, K)
        for k in range(7): p.line([(-.066, .032 - k * .0125), (.066, .032 - k * .0125)], .0003, K)
        for x in (-.066, -.022, .022, .066): p.line([(x, .032), (x, -.043)], .0003, K)
        for k, (a, b) in enumerate((("WP 7", "9.41"), ("WP 8", "10.06"), ("WP 9", "10.33"))): p.text(a, -.044, .0255 - k * .0125, .0046, K); p.text(b, 0, .0255 - k * .0125, .0056, (30, 44, 120), turn=3)
        out.append(p)
    else:
        p = Plate(M @ T((0, 0, .0258)), .11, .078, ("haldaface",), near=.0025); p.text("TRIP", 0, .0315, .0040); p.text("km", .044, .014, .0034); p.text(L["trip"][2], -.034, -.0325, .0026, (180, 178, 170)); p.text("+ / -", .034, -.0325, .0026, (180, 178, 170)); out.append(p); p = Plate(M @ T((0, 0, .0266)), .11, .078, ("haldadigits",), near=.004); counter(p, 0, .014, "02938", .0142, .0205); out.append(p)
    for i, x in enumerate(I.STYLE["watches"]):
        p = Plate(I.frame((x, .432, .776), (1, 0, 0), (0, -.93, .368)) @ T((0, 0, .008)), .056, .056, ("watchface",), near=.004); K = (24, 24, 26); p.disc(0, 0, .0263, (222, 219, 205))
        for k in range(60): a = math.pi * 2 * k / 60; r = .0205 if k % 5 == 0 else .0228; p.line([(math.sin(a) * r, math.cos(a) * r), (math.sin(a) * .0250, math.cos(a) * .0250)], .0008 if k % 5 == 0 else .0003, K)
        for k in range(12): a = math.pi / 6 * (k + 1); p.text(str((k + 1) * 5), math.sin(a) * .0172, math.cos(a) * .0172, .0036, K)
        p.disc(0, .0085, .0058, (205, 202, 188)); [p.line([(math.sin(a) * .0045, .0085 + math.cos(a) * .0045), (math.sin(a) * .0056, .0085 + math.cos(a) * .0056)], .0003, K) for a in np.linspace(0, 2 * math.pi, 13)]; p.line([(0, .0085), (.003, .0115)], .0006, K); a = (0.0, 2.3)[(i + (kind == "single")) % 2] + (.9 if kind == "digital" else 0); p.line([(-math.sin(a) * .005, -math.cos(a) * .005), (math.sin(a) * .0232, math.cos(a) * .0232)], .0007, (30, 34, 60)); p.disc(0, 0, .0014, K); out.append(p)
    p = Plate(I.frame((.365, .335 - .052, .300), (1, 0, 0), (0, -1, 0)), .13, .070, ("redpaint",), near=.03); p.box(-.062, -.032, .062, .032, (226, 224, 214)); p.text(L["fire"], 0, .019, .0095 if len(L["fire"]) < 11 else .0078, (170, 24, 20)); [p.line([(-.052, y), (.052 - .02 * (k % 3), y)], .0011, (70, 70, 72)) for k, y in enumerate(np.linspace(.006, -.024, 8))]; out.append(p)
    for (x, z), t, turn in zip(I.TAPES[I.NAME], L["tapes"], (.8, -.7)): p = Plate(I.tape(x, z, turn), .06, .012, ("tape",), near=.004); p.text(t, 0, 0, .0044, (222, 222, 214)); out.append(p)
    for x in I.STYLE.get("rockers", ()):                                                                  # signs on the broad keys: lamps, fog lamp, heated pane, blower ...
        for k in range(3):
            p = Plate(I.FACE @ T((x - (.010 if x > .24 else 0), .040 - k * .034, .006)), .036, .024, ("plastic",), near=.006); K, n = (176, 174, 164), k + 3 * list(I.STYLE["rockers"]).index(x)
            if n in (0, 1, 4): p.d.pieslice([*p.q(-.0045, .0042), *p.q(.0035, -.0042)], 270 if n != 1 else 90, 90 if n != 1 else 270, fill=(*K, 255)); [p.line([(.0015 if n != 1 else -.0065, y), (.0065 if n != 1 else -.0020, y - (.0012 if n else 0))], .0005, K) for y in (-.0028, 0, .0028)]
            elif n in (2, 5): p.box(-.0060, -.0040, .0060, .0040, None, K, .0005, .0008); [p.line([(a, -.0020), (a + .0008, 0), (a, .0020)], .0005, K) for a in (-.0032, 0, .0032)]
            elif n in (3, 8): [p.line([(0, 0), (math.cos(a) * .0052, math.sin(a) * .0052)], .0016, K) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
            else: p.line([(-.0050, -.0035), (0, .0045), (.0050, -.0035), (-.0050, -.0035)], .0005, K)
            out.append(p)
    if not L["plate"]: return out
    p = Plate(I.frame((.7355, -.200, .775), (0, -1, 0), (-1, 0, 0)), .30, .080, ("felt",), px=9000, near=.02); K = (24, 24, 26); p.box(-.146, -.036, .146, .036, (228, 227, 218), K, .0012, .004); p.text(L["plate"][0], -.105, 0, .034, K); p.text(L["plate"][1], .038, 0, .042, K); out.append(p)       # number plate on the door of the co-driver, as the works cars had it
    return out


def paint(I, pos, nrm, mats, names, ao):
    """mats, names: per texel (strings as numbers into the lists given in mats[1], names[1]). Returns colour (sRGB), coat/roughness/metal, slope of the bump in car space, cavity."""
    (mi, ML), (oi, OL) = mats, names; n = len(pos); base, orm, slope = np.empty((n, 3), np.float32), np.empty((n, 3), np.float32), np.zeros((n, 3), np.float32); T, S = tiles(), soft(); ax = np.abs(nrm).argmax(1); UA = np.array([[1, 2], [0, 2], [0, 1]]); u, v = pos[np.arange(n), UA[ax, 0]], pos[np.arange(n), UA[ax, 1]]; u = u + ax * .137
    big, mid, fine, scr = look(S["big"], u / 1.1, v / 1.1), look(S["mid"], u / .9, v / .9), look(S["fine"], u / .5, v / .5), look(S["scratch"], u / .42, v / .42)
    for k, m in enumerate(ML):
        j = np.nonzero(mi == k)[0]
        if not len(j): continue
        c, coat, rough, metal, tile, size, high = MAT[m]; c = np.array(PAINT[I.NAME].get(m, c), np.float32); b = np.repeat(c[None], len(j), 0); r = np.full(len(j), rough, np.float32); w = 1 + (.012 if m in ("shell", "cage") else 0 if m == "alu" else .035) * mid[j] + (.010 if m in ("shell", "cage") else .03) * fine[j]; b *= w[:, None]; r *= 1 + .025 * mid[j] + .05 * fine[j]; k_ = np.full(len(j), coat, np.float32); me = np.full(len(j), metal, np.float32)
        if tile:
            t = look(T[tile], u[j] / size, v[j] / size); g = t[:, 1:] * (high / size); a = UA[ax[j]]; slope[j, a[:, 0]] = g[:, 0]; slope[j, a[:, 1]] = g[:, 1]
            if tile in ("grain", "wrinkle", "felt", "knit", "web"): b *= (.80 + .28 * np.clip(t[:, :1], 0, 1)); r *= 1.10 - .16 * np.clip(t[:, 0], 0, 1)
        z, up = pos[j, 2], nrm[j, 2]; a = ao[j]; s = scr[j]
        if m in ("shell", "cage", "redpaint"): q = np.clip(s * (.45 + .3 * big[j]), 0, 1) * (.75 if m == "shell" else .5); b = b * (1 - .30 * q[:, None]); r = r + .15 * q; chip = np.clip((fine[j] + .35 * mid[j] + (1.3 if m == "shell" else .4) * np.clip((.42 - z) / .1, 0, 1) - 3.9) * 5, 0, 1); b = b * (1 - chip[:, None]) + np.array([.24, .235, .23]) * chip[:, None]; r = r + .2 * chip; k_ *= 1 - chip
        if m in ("alu", "chequer", "steel"): q = .05 if m == "alu" else .16; b = b * (1 - q * s[:, None]); r = np.clip(r + q * s + .05 * mid[j], .16, 1)
        if m == "alu": q = t[:, 0] - .5; b = b * (1 + .16 * q + .05 * big[j])[:, None]; r = np.clip(r + .16 * q, .2, .8)                 # drawn in one direction, along x
        if m == "chequer": top = np.clip(t[:, 0] * 1.4 - .2, 0, 1); b *= (.62 + .42 * top)[:, None]; r = r + .20 * (1 - top)
        if m in ("vinyl", "crinkle", "plastic"): b = b + (.035 * np.clip(s * (.4 + .5 * mid[j]), 0, 1))[:, None]
        if m in ("vinyl",): sun = np.clip(up, 0, 1) * np.clip((z - .80) / .06, 0, 1); b = b * (1 + .04 * sun[:, None]); r += .06 * sun                          # the top has been in the sun for a year
        # dust: on what looks up, in corners, near the floor
        d = DUSTY.get(m, 0)
        if d: low = np.clip((.60 - z) / .36, 0, 1) ** 1.5; amount = np.clip(d * ((.10 + .16 * np.clip(up, 0, 1) + .52 * low * (.35 + .65 * np.clip(up, 0, 1))) * (1 + .16 * big[j] + .14 * mid[j] + .30 * fine[j]) + .42 * np.clip(1 - a, 0, 1) ** 1.5 * (.4 + low)), 0, .88); amount = amount * (.5 + .5 * (1 - np.clip(t[:, 0], 0, 1))) if tile in ("grain", "wrinkle", "chequer") else amount; b = b * (1 - amount[:, None]) + DUST * (.86 + .10 * fine[j][:, None]) * amount[:, None] * (.80 if c.mean() < .2 else 1) ; r = r + (.88 - r) * amount; k_ *= 1 - np.clip(amount * 1.6, 0, 1); me *= 1 - np.clip(amount * 1.15, 0, 1)
        base[j], orm[j] = b, np.stack([k_, r, me], 1)
    for p in lettering(I):
        ok = np.isin(mi, [ML.index(m) for m in p.mats if m in ML]); j = np.nonzero(ok)[0]; R = np.linalg.inv(p.M); q = pos[j] @ R[:3, :3].T.astype(np.float32) + R[:3, 3].astype(np.float32); k = (np.abs(q[:, 0]) < p.w / 2) & (np.abs(q[:, 1]) < p.h / 2) & (np.abs(q[:, 2]) < p.near) & (nrm[j] @ p.M[:3, 2].astype(np.float32) > .5); j, q = j[k], q[k]
        if not len(j): print("  nothing under the lettering of", p.mats); continue
        im = np.asarray(p.im.resize((max(8, p.im.width // 4), max(8, p.im.height // 4)), Image.BOX), np.float32) / 255; h, w = im.shape[:2]; x = [(p.h / 2 - q[:, 1]) / p.h * h - .5, (q[:, 0] + p.w / 2) / p.w * w - .5]; a = nd.map_coordinates(im[..., 3], x, order=1, mode="nearest"); col = np.stack([nd.map_coordinates(im[..., c] * im[..., 3], x, order=1, mode="nearest") for c in range(3)], 1) / np.maximum(a, 1e-4)[:, None]; worn = a * np.clip(.93 - .10 * np.clip(fine[j], 0, 3), 0, 1); base[j] = base[j] * (1 - worn[:, None]) + col * worn[:, None]; slope[j] *= (1 - .8 * a)[:, None]
    return np.clip(base, .012, .95), np.clip(orm, .02, 1) * [1, 1, 1], slope, np.clip(ao, 0, 1) ** .8
