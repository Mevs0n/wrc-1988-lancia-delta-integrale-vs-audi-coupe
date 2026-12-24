"""Plants and walls of the mountains above Sanremo: the shapes of the film in other colours ("of" in the pack, no second copy of the points), and dry stone walls made here."""
import numpy as np
from pack import interleave, oct_encode, snorm, unorm

# new name: (shape of the film, its colour times this)
GOLD, COPPER, GREEN, STRAW, FRESH, RUST, SAGE, OLIVE = (.74, .76, 1.45), (.52, .53, 1.40), (.46, .66, 1.20), (.98, .92, 1.75), (.66, .82, 1.45), (.70, .72, 1.45), (.47, .54, 1.15), (.63, .70, 1.38)      # SAGE, OLIVE: bushes that are still green in October, but not like in May
SAME = {"beech_a": ("birch_a", GOLD), "beech_b": ("birch_b", GREEN), "beech_c": ("birch_c", COPPER), "beech_d": ("birch_a", GREEN), "beech_e": ("birch_d", GOLD), "beech_f": ("birch_c", GOLD), "beech_g": ("birch_b", COPPER),
        "bush_a": ("small_birch_a", GOLD), "bush_b": ("small_birch_b", SAGE), "bush_c": ("shrub_a", OLIVE), "bush_d": ("shrub_b", SAGE), "bush_e": ("shrub_c", GOLD), "bush_f": ("rowan_b", COPPER),
        "meadow_a": ("grass_short_a", STRAW), "meadow_b": ("grass_short_b", FRESH), "meadow_c": ("grass_short_c", STRAW), "meadow_d": ("grass_short_d", STRAW), "hay_a": ("grass_tall_a", STRAW), "hay_c": ("grass_tall_c", FRESH), "hay_d": ("grass_tall_d", STRAW),
        "brake_a": ("bracken_a", RUST), "brake_b": ("bracken_b", RUST), "brake_c": ("bracken_c", RUST), "fallen_a": ("leaves_a", RUST), "fallen_b": ("leaves_b", COPPER), "fallen_c": ("leaves_c", RUST), "fallen_d": ("leaves_d", COPPER)}
LENGTH = 2.0                                                                                  # of one piece of wall


# January at a thousand metres: oaks that keep their brown leaves, box and juniper, straw
DRY, BROWN, BOX, PALE = (.46, .60, 1.50), (.34, .46, 1.20), (.56, .372, .90), (1.22, .97, 1.55)
COLD = {k: (v[0], dict(beech=(DRY, BROWN)[k[-1] in "bdf"], bush=BOX, meadow=PALE, hay=PALE, brake=(.72, .66, 1.15), fallen=((.56, .52, 1.10), BROWN)[k[-1] in "bd"])[k.split("_")[0]]) for k, v in SAME.items()}


# the maquis of Corsica in May: holm oaks, a few green chestnuts, strawberry trees and tree heath, red granite
HOLM, OAK, CHESTNUT, MYRTLE, ERICA, MAY, REST = (.62, .82, .50), (.50, .66, .42), (.55, .76, .52), (.62, .58, .50), (.54, .47, .48), (.96, .90, 1.45), (1.15, .95, 1.45)
WARM = {"beech_a": ("olive_a", HOLM), "beech_b": ("olive_b", OAK), "beech_c": ("olive_c", HOLM), "beech_d": ("olive_b", HOLM), "beech_e": ("olive_c", OAK), "beech_f": ("olive_a", OAK), "beech_g": ("birch_b", CHESTNUT),
        "bush_a": ("shrub_a", MYRTLE), "bush_b": ("shrub_b", ERICA), "bush_c": ("shrub_c", MYRTLE), "bush_d": ("shrub_a", ERICA), "bush_e": ("shrub_b", MYRTLE), "bush_f": ("shrub_c", ERICA), **{k: (v[0], dict(meadow=MAY, hay=REST, brake=(.77, .88, .76), fallen=(.62, .50, 1.05))[k.split("_")[0]]) for k, v in SAME.items() if k.split("_")[0] in ("meadow", "hay", "brake", "fallen")}, **{f"granite_{q}": (f"boulder_{q}", (1.16, .93, .72)) for q in "abcde"}}


# a mountain forest in Greece at the end of May: oaks between Greek firs, straw, thorny cushions, grey limestone
LEAF, DARK, THORN, HERB, STRAWY, SUNBURNT, LIME = (.66, .90, .44), (.52, .74, .42), (.50, .57, .56), (.56, .60, .50), (1.02, .86, 1.10), (1.22, .92, 1.10), (1.10, 1.0, .98)
ARID = {k: ("olive_b" if k == "beech_g" else v[0], dict(beech=(LEAF, DARK)[k[-1] in "bdf"], bush=(THORN, HERB)[k[-1] in "bdf"], meadow=STRAWY, hay=SUNBURNT, brake=(.60, 1.0, .85), fallen=(.70, .56, .95), granite=LIME)[k.split("_")[0]]) for k, v in WARM.items()}


# the Sierras Grandes of Córdoba in August, above the trees: tussocks of pale grass, grey cushions, granite with lichen, a tabaquillo here and there
PAJA, SHORN, GREY, LICHEN = (1.22, 1.12, 2.10), (1.75, .92, 3.40), (1.16, .84, .98), (1.02, 1.03, .92)
WINTRY = {k: (v[0], dict(beech=(.60, .66, .50), bush=(.62, .56, .60), meadow=SHORN, hay=PAJA, brake=(1.02, .76, .60), fallen=(.70, .56, .95), granite=LICHEN)[k.split("_")[0]]) for k, v in ARID.items()} | {f"cushion_{q}": (f"heather_{q}", GREY) for q in "abc"}


# Finland at the end of August: birches still green, rowans, the first yellow in the grass
KOIVU, LEHTI, NURMI, OLKI = (.70, .76, .90), (.80, .82, .90), (.74, .86, 1.30), (.98, .90, 1.50)
SUMMER = {f"koivu_{q}": (f"birch_{q}", t) for q, t in zip("abcd", (KOIVU, LEHTI, KOIVU, LEHTI))} | {"koivu_e": ("small_birch_a", KOIVU), "koivu_f": ("small_birch_b", LEHTI), "koivu_g": ("rowan_a", KOIVU), "koivu_h": ("rowan_b", LEHTI), "koivu_i": ("shrub_b", KOIVU)} | {k: (v[0], dict(meadow=(OLKI, NURMI)[k[-1] in "bd"], hay=(OLKI, NURMI)[k[-1] == "c"], brake=(.52, .92, .95), fallen=RUST, granite=(1.02, 1.0, .96))[k.split("_")[0]]) for k, v in WARM.items() if k.split("_")[0] in ("meadow", "hay", "brake", "fallen", "granite")}


# ferns and bracken that are green all the year: `lush_` in scatter_shade.wgsl
LUSH = {f"lush_{q}": (of, (.62, .62, .62) if q in "abcd" else (.80, .80, .80)) for q, of in zip("abcdefg", ("fern_a", "fern_b", "fern_c", "fern_d", "bracken_a", "bracken_b", "bracken_c"))} | {f"lush_{q}": (of, (.80, .80, .80)) for q, of in zip("hijklm", ("blueberry_a", "blueberry_b", "blueberry_c", "lingonberry_a", "lingonberry_b", "lingonberry_c"))}


# the Black Hills of Washington in June: red alders in the places of the birches, bracken and grass still green
ALDER, LEAFAGE = (.58, .74, .80), (.66, .78, .84)
OREGON = {k: (of, ((ALDER, LEAFAGE)[k[-1] in "bdfh"] if k.startswith("koivu") else dict(meadow=((.62, .84, 1.05), (.92, .92, 1.45))[k[-1] in "bd"], hay=(.90, .90, 1.45), brake=(.44, 1.02, .85), fallen=(.70, .56, .95), granite=(.70, .72, .74))[k.split("_")[0]])) for k, (of, _) in SUMMER.items()} | LUSH


# the bush of New Zealand in July: evergreen and dark, the ferns fresh, dry fronds and pale toetoe beside the road
TAWA, RIMU, MANUKA = (.72, .80, .62), (.57, .67, .51), (.58, .64, .62)
BUSH = {f"tawa_{q}": (f"jungle_{q}", (TAWA, RIMU)[q in "bd"]) for q in "abcde"} | {f"koivu_{q}": (f"shrub_{w}", (MANUKA, TAWA)[q == "q"]) for q, w in zip("pqr", "abc")} | {f"crown_{q}": (f"fern_{q}", (.66, .66, .66)) for q in "ac"} | {k: (of, dict(meadow=((.60, .82, 1.0), (.86, .90, 1.35))[k[-1] in "bd"], hay=(1.10, 1.0, 1.65), brake=(.74, .72, .90), fallen=(.70, .56, .95), granite=(.92, .92, .92))[k.split("_")[0]]) for k, (of, _) in SUMMER.items() if not k.startswith("koivu")} | LUSH


# the clay hills below Radicofani in October: oaks that begin to turn, broom, stubble and straw
CRETA = {k: (of, dict(beech=((.86, .78, .40), (.62, .70, .42))[k[-1] in "bdf"], bush=((.62, .56, .78), (.70, .60, .80))[k[-1] in "bdf"], meadow=(1.22, 1.0, 1.55), hay=(1.26, 1.04, 1.60), brake=(1.0, .72, .85), fallen=RUST, granite=(1.12, 1.06, .92))[k.split("_")[0]]) for k, (of, _) in ARID.items()}


# the slopes of Mount Suswa at the beginning of the long rains: thorn trees, grass between straw and green, black lava
MIMOSA, THORNS = (1.04, 1.0, .74), (.64, .56, .52)
STEPPE = {f"mimosa_{q}": (f"acacia_{q}", MIMOSA) for q in "abcde"} | {f"mimosa_{q}": (of, THORNS) for q, of in zip("fghi", ("shrub_a", "shrub_b", "shrub_c", "olive_d"))} | {k: (of, dict(meadow=((1.34, .92, 1.30), (1.22, .88, 1.10))[k[-1] in "bd"], hay=((1.24, 1.02, 1.60), (1.05, .98, 1.45))[k[-1] == "c"], brake=(1.0, .72, .85), fallen=(.70, .56, .95), granite=(.46, .43, .42))[k.split("_")[0]]) for k, (of, _) in ARID.items() if k.split("_")[0] in ("meadow", "hay", "brake", "fallen", "granite")}


# the forest of Sintra in March: pines, evergreen oaks and mimosas, green ferns, granite with moss
SERRA = {{"beech_": "koivu_s", "bush_": "koivu_t"}.get(k[:-1], k[:-1]) + k[-1]: (of, dict(beech=((.52, .72, .44), (.60, .78, .46), (.48, .62, .42))[ord(k[-1]) % 3], bush=(.56, .68, .50), meadow=(.74, .90, 1.20), hay=(.74, .92, 1.10), brake=(.60, 1.0, .9), fallen=(.70, .56, .95), granite=(.92, .95, .86))[k.split("_")[0]]) for k, (of, _) in WARM.items()} | LUSH


# the rain forest north of Abidjan in September, cocoa and young trees along the road, grass higher than a man
SELVA = {k: (of, dict(tawa=((.86, .92, .60), (.73, .80, .54))[k[-1] in "bd"], koivu=(.66, .86, .62), meadow=(.66, .92, .95), hay=(.80, .96, 1.05), brake=(.60, 1.0, .9), fallen=(.80, .60, .95), granite=(1.10, .80, .62))[k.split("_")[0]]) for k, (of, _) in BUSH.items() if k.split("_")[0] in ("tawa", "koivu", "meadow", "hay", "brake", "fallen", "granite")} | LUSH


# Värmland in February: straw and dead bracken that look out of the snow, grey stones; the birches are bare (birch.py)
VINTER = {k: (v[0], dict(meadow=(1.16, .98, 1.75), hay=(1.24, 1.0, 1.70), brake=(.80, .68, 1.05), fallen=(.70, .56, .95), granite=(.98, 1.0, 1.02))[k.split("_")[0]]) for k, v in WARM.items() if k.split("_")[0] in ("meadow", "hay", "brake", "fallen", "granite")}


# the hills of northern Portugal at the beginning of March: gorse, heather and last year's straw between granite, some fresh grass
TOJO, FETO = (.80, .86, .80), (1.10, .80, 1.0)
MARCH = {k: (v[0], dict(beech=(.60, .72, .48), bush=(.54, .53, .46), meadow=((1.30, .96, 2.0), (.86, .92, 1.40))[k[-1] in "bd"], hay=(1.12, 1.04, 1.95), brake=FETO, fallen=(.70, .56, .95), granite=(1.04, 1.02, .95))[k.split("_")[0]]) for k, v in ARID.items()} | {f"torga_{q}": (f"heather_{q}", (.80, .77, .80)) for q in "abc"} | {"gorse_a": ("heather_a", (.50, .86, .62)), "gorse_b": ("heather_b", (.54, .84, .60)), "gorse_c": ("heather_c", (.98, 1.12, .42))}          # one in three is in flower


def aliases(veg, winter=False, maquis=False):
    """Entries for the pack. The game and light.py take the shape from the plant that `of` names."""
    out = {}
    for name, (of, tint) in (COLD if winter else dict(maquis=WARM, firs=ARID, pampa=WINTRY, taiga=SUMMER, vinter=VINTER, douglas=OREGON, bush=BUSH, selva=SELVA, crete=CRETA, savanna=STEPPE, sintra=SERRA, mato=MARCH)[maquis] if maquis else SAME).items(): v = veg[of]; vary = v.get("vary") or dict(tint0=[1.11, 1.01, .94], tint1=[.89, .99, 1.06], bright=[.82, 1.18]); out[name] = dict(of=of, kind=name.split("_")[0], height=v["height"], radius=v["radius"], vary={k: [a * b for a, b in zip(vary[k], tint)] if k != "bright" else vary[k] for k in ("tint0", "tint1", "bright")})
    if maquis in ("maquis", "sintra"): out[next(k for k in ("beech_g", "koivu_sg") if k in out)]["of"] = "alder_b"
    if not winter and maquis in (False, "douglas"):                                       # alders and chestnuts of trees.pack, as high and as wide as the birches whose places and tints they take
        for name, m in out.items(): m["of"] = {"koivu_a": "alder_a", "koivu_b": "alder_b", "koivu_c": "alder_c", "beech_a": "alder_a", "beech_b": "alder_b", "beech_c": "alder_c", "beech_d": "alder_a", "beech_f": "alder_c"}.get(name, m["of"])
    return out


def stone(rows, cols, worn=.32):
    """A block with worn corners: unit points and normals, (rows + 1) x (cols + 1)."""
    v, u = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, rows + 1), np.linspace(0, 2 * np.pi, cols + 1) + np.pi / cols, indexing="ij"); p = lambda a, e: np.sign(a) * np.abs(a) ** e; P = np.stack([p(np.cos(v), worn) * p(np.cos(u), worn * 1.125), p(np.cos(v), worn) * p(np.sin(u), worn * 1.125), p(np.sin(v), worn)], -1); i, j = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij"); a = (i * (cols + 1) + j).ravel(); w = cols + 1
    return P, np.concatenate([np.stack([a, a + 1, a + w + 1], 1), np.stack([a, a + w + 1, a + w], 1)])


def wall(seed, lod, mortar=False):
    """Rough blocks in courses, flat ones on top; mortar = the parapet of a mountain road: broken stone of any size with filled joints. -> V, N, colour, visibility, moss, uv, F"""
    r = np.random.default_rng(seed); grid = ((6, 12), (4, 8), (3, 4))[lod]; out = [[] for _ in range(7)]; n = 0; z = -.30; P0, F0 = stone(*grid, .13 if mortar else .32); tones = np.array([(176, 172, 164), (196, 188, 172), (158, 158, 156), (186, 172, 150)])
    if mortar:                                                                                # what fills the joints: one long block a little behind the faces of the stones
        tones = np.array([(206, 198, 182), (188, 182, 170), (170, 168, 162), (200, 184, 160)]); b, f = stone(4, 8, .05); s = np.array([LENGTH / 2 + .03, .222, .42]); P = (b * s + (0, 0, .12)).reshape(-1, 3); U = b.reshape(-1, 3); N = np.sign(U) * (0, 1, 0)          # only its two long faces are seen
        for q, v in zip(out, (P, N, np.tile([150., 146, 136], (len(P), 1)), np.full(len(P), .8), 0 * P[:, 0], P[:, [0, 2]] * .55, f)): q.append(v)
        n = len(P)
    for c, h in enumerate(r.permutation([.19, .24, .15, .17, .16]).tolist() + [.08] if mortar else (.24, .20, .17, .16, .14, .08)):
        for side in ((0,) if c == 5 else (-1, 1)):
            x = -LENGTH / 2 - r.uniform(0, .25)
            while x < LENGTH / 2 - .06:
                l = (r.uniform(.14, .58) if mortar else r.uniform(.22, .52)) * (1.25 if c == 5 else 1); a, b = max(x, -LENGTH / 2 - .04), min(x + l, LENGTH / 2 + .04); x += l
                if b - a < .07: continue
                deep = (.50 if side == 0 else .245) if mortar else .50 - .022 * c if side == 0 else .25 - .014 * c; size = np.array([(b - a) / 2 - .004, deep / 2, h / 2 * r.uniform(.90, 1.04)]); mid = np.array([(a + b) / 2, side * (deep / 2 - .015) + r.normal(0, .012), z + h / 2]); P = P0 * size * (1 + r.normal(0, .035, P0.shape[:2])[..., None] * (lod < 2)); P[:, -1] = P[:, 0]; t = r.normal(0, .035); P = P + np.stack([-P[..., 2] * t, 0 * t * P[..., 0], P[..., 0] * t], -1) + mid
                du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = np.cross(du, dv); flat = np.sign(P0) * np.abs(P0) ** 5; N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9) + flat * .8; N /= np.linalg.norm(N, axis=-1, keepdims=True); P, N, U = P.reshape(-1, 3), N.reshape(-1, 3), P0.reshape(-1, 3)
                col = tones[r.integers(4)] * r.uniform(.72, 1.08); edge = np.abs(U).clip(0, 1); seam = np.sort(edge, 1)[:, 1] ** 6; vis = (np.clip(.45 + (P[:, 2] + .02) * .9, .3, .95) * (1 - .45 * seam) * np.where(np.abs(P[:, 1]) < .06, .35 if c < 5 else 1, 1)).clip(.08, 1); moss = np.clip((N[:, 2] - .2) * .5 - .25 + (.35 - P[:, 2]) * .5 + r.normal(0, .15), 0, 1)
                side_ = np.abs(N[:, 1]) > .6; top = N[:, 2] > .6; uv = np.where(top[:, None], P[:, :2], np.where(side_[:, None], P[:, [0, 2]], P[:, [1, 2]])) * .55 + r.uniform(0, 4, 2)
                for q, v in zip(out, (P, N, np.repeat(col[None], len(P), 0), vis, moss, uv, F0 + n)): q.append(v)
                n += len(P)
        z += h
    return [np.concatenate(q) for q in out]


def walls(vb, ib, nv, ni, variants, H, mortar=False):
    for name, seed in (("wall_a", 3), ("wall_b", 8), ("wall_c", 14), ("wall_d", 21)):
        L = [wall(seed, l, mortar) for l in range(3)]; A = np.concatenate([q[0] for q in L]); lo, size = A.min(0) - .01, np.ptp(A, 0) + .02; lods = []
        for (V, N, C, vis, moss, uv, F), until in zip(L, (14, 40, 100000)):
            e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = F[np.linalg.norm(e, axis=1) > 1e-8]; e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = np.where(((e * N[F[:, 0]]).sum(1) < 0)[:, None], F[:, ::-1], F); n = len(V)
            vb.append(interleave(unorm(np.c_[(V - lo) / size, 0 * V[:, 0]], 16), snorm(oct_encode(N), 8), np.stack([vis * 255, 5 + 8 * np.round(moss * 31)], 1).round().astype(np.uint8), np.c_[C, np.full(n, 222)].clip(0, 255).round().astype(np.uint8), uv.astype(np.float16))); ib.append((F + nv).astype(np.uint32).ravel()); nv += n
            lods.append(dict(tris=len(F), until=until, parts=[dict(mat="rock", zlo=float(V[:, 2].min()), zhi=float(V[:, 2].max()), first=ni, count=int(F.size), tex=5, tex2=6)])); ni += F.size
        variants[name] = dict(kind="wall", height=float(A[:, 2].max()), radius=LENGTH / 2, lo=lo.tolist(), size=size.tolist(), lods=lods, impostor=None, far=300); H[name] = (variants[name]["height"], LENGTH / 2); print(name, [q["tris"] for q in lods])
    return nv, ni


def slope(R, P): at = lambda x, y: R.ground(P + np.array((x, y))); return np.hypot(at(.8, 0) - at(-.8, 0), at(0, .8) - at(0, -.8)) / 1.6
def rocks(p, P, s, d, k, tilt):
    """On a steep bank a stone sits as deep as its lower side needs. Radii of boulder_a .. e."""
    i = p.rng.integers(0, 1 << 20, len(s)); r = np.array([.23, .48, .72, .98, 1.49])[i % 5]; m = np.abs(d) - p.R.edge(s, np.sign(d)) > r * k + .35 if p.MAQUIS else np.ones(len(s), bool); p.put("boulder", P[m], s[m], d[m], k[m], tilt, (k * (.08 + .62 * r * slope(p.R, P)))[m], i[m])


def grow(p):
    """The wood over the pass: beeches with pines and a few firs, then the open ground beyond. In winter: pines with bare oaks and hornbeams, firs, rock on the steep banks. p = module plants with its places and dice."""
    R, rng, put, spray, fbm, sst, kind, light_at = p.R, p.rng, p.put, p.spray, p.fbm, p.sst, p.kind, p.light_at; n = lambda P, k, seed: fbm(P[:, 0] / k, P[:, 1] / k, seed, 3)
    P, s, d = p.rows(4.3, 4.3, 124.0, 5.6, .3); P = P + rng.uniform(-1.6, 1.6, P.shape); s, d = R.sd(P); a = np.abs(d); wood = (kind(P, s, d) == "wood") & (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (a > 5.4); m = wood & (rng.random(len(s)) < np.where(a < 40, .92, np.where(a < 75, .62, .45)) * (.45 + .55 * sst(5.4, 8.5, a))); P, s, d, a = P[m], s[m], d[m], a[m]
    W = p.WINTER; w = n(P, 38, 121); u = rng.random(len(s)); pine = u < (.80 * sst(.40, .56, w) if W else .75 * sst(.52, .62, w)); fir = ~pine & (u > (.90 if W else .955)); b = ~(pine | fir); bare = b & W & (rng.random(len(s)) < .82); b &= ~bare; size = np.clip(rng.normal(1.12, .17, len(s)), .7, 1.6) * (.84 + .32 * n(P, 45, 122)); k = b; put("beech", P[k], s[k], d[k], size[k] * (.55 if W else 1), .03, .08); k = bare; put("birch", P[k], s[k], d[k], size[k] * .9, .04, .06) if W else None; put("pine", P[pine], s[pine], d[pine], size[pine] * .82, .02, .06); put("spruce_edge", P[fir], s[fir], d[fir], size[fir] * .75, .012, .06)
    P, s, d = spray(.030, 4.9, 34.0, .5); k = kind(P, s, d); m = rng.random(len(s)) < np.where(k == "wood", np.where(np.abs(d) < 9, .75, .30), .20) * sst(.40, .58, n(P, 14, 123)); h = m & W & (rng.random(len(s)) < .7); m &= ~h; put("bush", P[m], s[m], d[m], rng.uniform(.45, 1.15, m.sum()) * (.6 if W else 1), .04, .04); put("birch", P[h], s[h], d[h], rng.uniform(.18, .42, h.sum()), .08, .04) if W else None
    P, s, d = spray(.022, 12.0, 95.0, .5); m = (kind(P, s, d) != "wood") & (rng.random(len(s)) < sst(.44, .60, n(P, 24, 127))); put("bush", P[m], s[m], d[m], rng.uniform(.4, 1.2, m.sum()), .04, .05)
    P, s, d = spray(.004, 9.0, 110.0, .5); m = (kind(P, s, d) != "wood") & (rng.random(len(s)) < sst(.42, .6, n(P, 30, 124))); put("beech", P[m], s[m], d[m], rng.uniform(.4, .8, m.sum()), .04, .06)
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0): P, s, d = spray(dens, a, b); l = np.maximum(light_at(P, s, d), np.maximum(.75 * (1 - sst(4.5, 8.0, np.abs(d))), .38 * W)); m = rng.random(len(s)) < chance(P, s, d, l) * (1 - .6 * sst(14, 42, np.abs(d))); m &= (not W) | (np.abs(d) > R.edge(s, np.sign(d)) + (.9 if name in ("boulder", "log", "stump") else .1)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if W and name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    some("meadow", 3.4, 2.95, 20.0, lambda P, s, d, l: l * sst(2.9, 3.6, np.abs(d)) * (.25 + .75 * sst(.36, .54, n(P, 5, 85))), (.6, 1.45), .08, .015); some("hay", 1.1, 3.3, 30.0, lambda P, s, d, l: l * sst(3.2, 4.4, np.abs(d)) * sst(.40, .60, n(P, 7, 86)), (.40, 1.0), .10, .02)
    some("hay", .45, 26.0, 66.0, lambda P, s, d, l: 1.6 * (light_at(P, s, d) > .5) * sst(.36, .56, n(P, 9, 94)), (.7, 1.3), .10, .02); some("bracken", .55, 4.2, 34.0, lambda P, s, d, l: (.35 + .5 * l) * sst(.46, .60, n(P, 11, 88)), (.45, 1.05), .12, .03); some("fern", 0 if W else .30, 3.6, 16.0, lambda P, s, d, l: (1 - .7 * l) * sst(.45, .6, n(P, 8, 89)), (.5, 1.1), .10, .02); some("heather", .10 if W else .30, 6.0, 40.0, lambda P, s, d, l: l * sst(.52, .64, n(P, 13, 90)), (.5, 1.3), .08, .02)
    some("leaves", 1.5, 2.85, 24.0, lambda P, s, d, l: (1 - .75 * l) * (.35 + .65 * sst(.35, .55, n(P, 4, 91))), (.7, 1.7), .05); some("moss", .16 if W else .40, 3.4, 18.0, lambda P, s, d, l: (1 - .8 * l) * sst(.44, .60, n(P, 6, 92)), (.5, 1.5), .05, .02); some("stick", .25, 4.2, 26.0, lambda P, s, d, l: 1 - .7 * l, (.5, 1.4), .05)
    some("log", .004, 7.0, 32.0, lambda P, s, d, l: .7 - .6 * l, (.6, 1.1), .03, .05); some("boulder", .030, 3.9, 34.0, lambda P, s, d, l: .25 + .55 * sst(.5, .62, n(P, 10, 93)), (.5, 1.3), .2, .10); some("stone", 2.4, 2.75, 5.0, lambda P, s, d, l: .6 * np.exp(-((np.abs(d) - 3.4) / .7) ** 2), (.25, .9), .3, .01); some("stump", .004, 6.0, 40.0, lambda P, s, d, l: .5 + 0 * l, (.6, 1.0), .04, .05)
    if W:                                                                                     # rock looks out of the banks between the legs of the road
        P, s, d = spray(.55, 4.6, 26.0, .5); m = rng.random(len(s)) < sst(.85, 1.35, slope(R, P)) * sst(.34, .52, n(P, 6, 97)); k = rng.uniform(.9, 2.4, m.sum()); rocks(p, P[m], s[m], d[m], k, .35)
    # fallen leaves on the tarmac: blown out of the wheel tracks to its edges
    q = 34000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .82, R.HALF_W - .05 + rng.normal(0, .36, q), rng.uniform(0, 2.4, q)) * rng.choice((-1, 1), q); P = R.xy(s, d); m = (light_at(P, s, d) < .5) & (rng.random(q) < .3 + 1.2 * sst(.38, .62, fbm(s / 6, d / 1.5, 125, 3))); put("litter_leaf", P[m], s[m], d[m], rng.uniform(.7, 1.35, m.sum()), .10)
    q = 9000; s = rng.uniform(0, R.L, q); d = (R.HALF_W + rng.normal(.10, .24, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.15, .42, q)).clip(.4, 2.5), .3, .004); s = rng.uniform(0, R.L, 1800); d = (R.HALF_W + rng.uniform(-.7, .6, 1800)) * rng.choice((-1, 1), 1800); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.7, 1800), .05)
    parapets(p)


def wide(R, sst, on):
    """Metres that stay free of trees and stones outside a bend and behind it, where a car slides wide. -> function of s and d"""
    tight = np.array([np.max(np.clip(np.sign(q) * np.interp(np.arange(0, R.L + 1, 2.0)[:, None] - np.arange(-10, 46, 4.0), np.arange(len(R.K)) * R.DS, R.K), 0, 1), 1) for q in (1, -1)])
    return lambda s, d: on * (.8 + 4.2 * sst(1 / 85, 1 / 50, np.where(d < 0, *(np.interp(s, np.arange(tight.shape[1]) * 2.0, q) for q in tight))))


def maquis(p):
    """Corsica: holm oaks and pines standing in scrub as high as a man, red granite between them, grass of May on the verge. WOOD = "firs", Greece: oaks and firs, less scrub, more straw and stones, no walls."""
    G = p.KIND == "firs"; R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); room = wide(R, sst, G)
    P, s, d = p.rows(4.6, 4.6, 124.0, 5.8, .4); P = P + rng.uniform(-1.9, 1.9, P.shape); s, d = R.sd(P); a = np.abs(d); m = (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (beside(s, d) > 2.9 + room(s, d)) & (rng.random(len(s)) < np.where(a < 40, .74, .72) * (.35 + .65 * sst(5.4, 9.5, a)) * sst(.30, .46, n(P, 24, 151))); P, s, d, a = P[m], s[m], d[m], a[m]
    pine = rng.random(len(s)) < .06 + (.75 if G else .60) * sst(.44 if G else .54, .56 if G else .64, n(P, 46, 152)); size = np.clip(rng.normal(1.05, .24, len(s)), .55, 1.7) * (.80 + .40 * n(P, 40, 153)); fir = G & ~pine & (rng.random(len(s)) < .03 + .22 * sst(.50, .62, n(P, 33, 155))); k = ~(pine | fir); put("spruce_edge", P[fir], s[fir], d[fir], size[fir] * .86, .012, .06) if G else None; put("beech", P[k], s[k], d[k], size[k], .05, .12); put("pine", P[pine], s[pine], d[pine], size[pine] * .82, .03, .06)
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("boulder", "bush") else 0)) & (rng.random(len(s)) < chance(P, d) * (1 - .6 * sst(16, 44, np.abs(d)))); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    near = lambda d: sst(4.0, 5.6, np.abs(d)); scrub = lambda P: sst(.33, .50, n(P, 9, 154))
    some("bush", .13 if G else .20, 4.2, 48.0, lambda P, d: near(d) * scrub(P), (.45, 1.25), .05, .06, 1.0); some("heather", .22 if G else .48, 4.0, 32.0, lambda P, d: near(d) * (.25 + .75 * scrub(P)), (1.1, 2.6), .08, .04, .9); some("bracken", .22 if G else .35, 4.0, 26.0, lambda P, d: near(d) * sst(.48, .60, n(P, 11, 88)), (.5, 1.15), .12, .03, .8)
    P, s, d = spray(.055, 46.0, 124.0, .5); m = rng.random(len(s)) < scrub(P); put("bush", P[m], s[m], d[m], rng.uniform(.8, 1.7, m.sum()), .05, .06)
    verge = lambda d: 1 - .75 * sst(4.8, 8.5, np.abs(d)); some("meadow", 1.9 if G else 2.2, 2.8, 18.0, lambda P, d: verge(d) * (.25 + .75 * sst(.36, .54, n(P, 5, 85))), (.6, 1.5), .08, .015, .15); some("hay", 1.7 if G else .95, 3.0, 26.0, lambda P, d: verge(d) * sst(.40, .58, n(P, 7, 86)), (.45, 1.15), .10, .02, .35)
    some("leaves", .65, 2.8, 22.0, lambda P, d: .30 + .60 * sst(.35, .55, n(P, 4, 91)), (.7, 1.6), .05); some("stick", .14, 4.2, 24.0, lambda P, d: .7, (.5, 1.3), .05); some("stone", 3.4 if G else 1.9, 2.75, 5.4, lambda P, d: .7 * np.exp(-((np.abs(d) - 3.5) / .8) ** 2), (.3, 1.1), .3, .01)
    some("boulder", .11 if G else .06, 3.9, 40.0, lambda P, d: .25 + .75 * sst(.5, .62, n(P, 10, 93)), (.6, 1.7), .25, 0, 1.6 if G else .9)
    P, s, d = spray(.50, 4.4, 34.0, .5); m = (beside(s, d) > 1.3 + room(s, d)) & (rng.random(len(s)) < sst(.62, 1.05, slope(R, P)) * sst(.36, .54, n(P, 7, 97))); rocks(p, P[m], s[m], d[m], rng.uniform(.9, 2.7, m.sum()), .35)
    # needles, leaves and grit along the edges of the tarmac, as the reports of 1988 have it
    q = 2500 if G else 16000; s = rng.uniform(0, R.L, q); d = (R.HALF_W - .05 + rng.normal(0, .34, q)) * rng.choice((-1, 1), q); P = R.xy(s, d); m = rng.random(q) < .25 + 1.1 * sst(.40, .62, p.fbm(s / 6, d / 1.5, 125, 3)); put("litter_leaf", P[m], s[m], d[m], rng.uniform(.6, 1.1, m.sum()), .10)
    q = 21000 if G else 12000; s = rng.uniform(0, R.L, q); d = (R.HALF_W + rng.normal(.08, .26, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.1, .45, q)).clip(.4, 2.6), .3, .004); s = rng.uniform(0, R.L, 1500); d = (R.HALF_W + rng.uniform(-.7, .6, 1500)) * rng.choice((-1, 1), 1500); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.5, 1500), .05)
    if not G: parapets(p)


firs = sintra = maquis


def pampa(p):
    """Argentina, 1850 m: no forest. Tussock grass over everything, granite in heaps and slabs, low grey bushes in the hollows."""
    R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); heap = lambda P: sst(.50, .66, n(P, 26, 161)) + .8 * sst(.55, 1.0, slope(R, P))
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free) & (rng.random(len(s)) < chance(P, d)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    tuft = lambda P: .22 + .78 * sst(.36, .52, n(P, 6, 162)); far = lambda d: 1 - .55 * sst(14, 40, np.abs(d))
    some("hay", 1.75, 3.0, 62.0, lambda P, d: tuft(P) * far(d) * (1 - .6 * np.clip(heap(P), 0, 1)), (.55, 1.25), .10, .02, .45); some("hay", .42, 60.0, 118.0, lambda P, d: tuft(P) * (1 - .6 * np.clip(heap(P), 0, 1)), (.8, 1.45), .10, .02); some("meadow", 2.4, 2.8, 20.0, lambda P, d: far(d) * (.30 + .70 * sst(.36, .54, n(P, 5, 85))), (.5, 1.25), .08, .015, .15)
    some("heather", .16, 4.0, 60.0, lambda P, d: sst(.44, .58, n(P, 12, 163)), (.9, 2.1), .08, .04, .9); some("bush", .022, 5.5, 90.0, lambda P, d: sst(.52, .64, n(P, 20, 164)), (.35, .85), .05, .06, 2.6); some("bracken", .10, 4.2, 30.0, lambda P, d: sst(.52, .64, n(P, 9, 88)), (.35, .75), .12, .03, .9)
    P, s, d = spray(.0022, 16.0, 118.0, .5); m = rng.random(len(s)) < sst(.52, .62, n(P, 20, 164)); put("beech", P[m], s[m], d[m], rng.uniform(.38, .75, m.sum()), .08, .10)
    some("boulder", .15, 4.6, 118.0, lambda P, d: np.clip(.06 + heap(P), 0, 1) * (1 - .35 * sst(30, 90, np.abs(d))), (.5, 1.9), .3, 0, 2.0); some("boulder", .035, 9.0, 118.0, lambda P, d: np.clip(heap(P), 0, 1), (1.8, 3.4), .25, 0, 6.0)
    some("stone", 3.6, 2.75, 5.6, lambda P, d: .7 * np.exp(-((np.abs(d) - 3.5) / .9) ** 2), (.3, 1.2), .3, .01); some("stick", .02, 5.0, 24.0, lambda P, d: .5, (.4, .8), .05)
    q = 22000; s = rng.uniform(0, R.L, q); d = (R.HALF_W + rng.normal(.05, .30, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.05, .48, q)).clip(.4, 2.9), .3, .004)


def taiga(p):
    """Finland: spruces and pines with birches between them, birches and rowans along the road, blueberries and moss on the ground, tall grass on the banks; hay fields with a birch here and there. In the winter of Värmland the birches are bare, and only straw and heather look out of the snow."""
    snow = p.KIND == "vinter"; room = wide(p.R, p.sst, snow)
    R, rng, put, spray, sst, kind = p.R, p.rng, p.put, p.spray, p.sst, p.kind; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); wood = lambda P, s, d: kind(P, s, d) == "wood"
    P, s, d = p.rows(3.7, 3.7, 124.0, 5.8, .5); P = P + rng.uniform(-1.6, 1.6, P.shape); s, d = R.sd(P); a = np.abs(d); m = wood(P, s, d) & (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (beside(s, d) > 2.6 + room(s, d)) & (rng.random(len(s)) < np.where(a < 34, .82, np.where(a < 70, .55, .36)) * (.30 + .70 * sst(5.6, 9.0, a))); P, s, d, a = P[m], s[m], d[m], a[m]
    u = rng.random(len(s)); size = np.clip(rng.normal(1.0, .16, len(s)), .6, 1.4) * (.82 + .36 * n(P, 40, 172)); rim = (a < 10.5) | ~np.logical_and.reduce([wood(P + o, *R.sd(P + o)) for o in np.array([(8, 0), (-8, 0), (0, 8), (0, -8)])]); b = u < np.where(rim, .46, .10 + .40 * sst(.54, .64, n(P, 30, 173))); pine = ~b & (rng.random(len(s)) < .10 + .85 * sst(.46, .56, n(P, 48, 171))); edge = ~(b | pine) & (rim | (rng.random(len(s)) < .15)); deep = ~(b | pine | edge)
    for name, k, f, sink in (("beech", b, .92, .06), ("pine", pine, .95, .05), ("spruce_edge", edge, .78, .06), ("spruce_deep", deep, .95, .06)): put(name, P[k], s[k], d[k], size[k] * f, .025 if name == "beech" else .012, sink)
    P, s, d = spray(.0016, 14.0, 118.0, .5); m = ~wood(P, s, d) & (rng.random(len(s)) < sst(.44, .58, n(P, 22, 174))); put("beech", P[m], s[m], d[m], rng.uniform(.6, 1.05, m.sum()), .03, .06)          # left standing in the fields
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1, where=1.0, field=0.0): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("boulder", "bush", "young_spruce", "stump", "log") else 0)) & (rng.random(len(s)) < chance(P, d) * np.where(wood(P, s, d), where, field)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    far = lambda d: 1 - .6 * sst(14, 42, np.abs(d)); verge = lambda d: 1 - .80 * sst(6.5, 11.0, np.abs(d))
    some("bush", .060, 5.2, 13.0, lambda P, d: sst(.42, .58, n(P, 10, 175)), (.14, .38) if snow else (.45, 1.15), .05, .05, 1.8, 1, .25); some("young_spruce", .026, 5.6, 26.0, lambda P, d: sst(.44, .60, n(P, 15, 84)), (.35, 1.0), .03, .03, 2.0)
    if not snow: some("berry", 2.9, 4.2, 34.0, lambda P, d: far(d) * sst(4.2, 5.6, np.abs(d)) * (.30 + .70 * sst(.32, .50, n(P, 7, 176))), (.7, 1.7), .08, .01, .9); some("moss", .55, 4.6, 26.0, lambda P, d: far(d) * sst(.42, .58, n(P, 6, 90)), (.6, 1.7), .05, .02, .6); some("fern", .16, 4.4, 20.0, lambda P, d: sst(.52, .64, n(P, 9, 89)), (.5, 1.05), .10, .02, .8); some("leaves", .35, 3.0, 18.0, lambda P, d: sst(.42, .58, n(P, 4, 91)), (.6, 1.3), .05, 0, .3)
    some("heather", .20 if snow else .45, 4.2, 26.0, lambda P, d: sst(.54, .66, n(P, 12, 177)) if snow else .12 + .88 * sst(.50, .62, n(P, 12, 177)), (.7, 1.5), .08, .02, .5)
    some("meadow", 1.3 if snow else 3.2, 2.95, 16.0, lambda P, d: verge(d) * (.35 + .65 * sst(.34, .52, n(P, 5, 85))), (.6, 1.45), .08, .015, .12, 1, 1.2); some("hay", .9 if snow else 1.5, 3.2, 14.0, lambda P, d: verge(d) * sst(.38, .56, n(P, 7, 86)), (.45, 1.10), .10, .02, .45, 1, .8)
    some("hay", .62, 9.0, 62.0, lambda P, d: .55 + .45 * sst(.4, .55, n(P, 8, 94)), (.55, .95), .07, .02, 4.0, 0, 1); some("meadow", .70, 14.0, 50.0, lambda P, d: far(d), (.8, 1.6), .08, .015, 4.0, 0, 1); some("hay", .26, 60.0, 118.0, lambda P, d: .8, (.8, 1.3), .07, .02, 4.0, 0, 1)
    some("stick", .18, 4.8, 26.0, lambda P, d: .7, (.5, 1.4), .05); some("log", .003, 8.0, 32.0, lambda P, d: .7, (.6, 1.1), .03, .05); some("stump", .004, 6.5, 40.0, lambda P, d: .6, (.6, 1.0), .04, .05, 2.5); some("boulder", .030, 4.8, 42.0, lambda P, d: .15 + .85 * sst(.52, .64, n(P, 14, 93)), (.5, 1.5), .2, 0, 2.2, 1, .12)
    some("stone", 1.9, 2.9, 5.0, lambda P, d: .6 * np.exp(-((np.abs(d) - 3.5) / .7) ** 2), (.25, .8), .3, .01, .05, 1, 1); q = 26000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .7, R.HALF_W + rng.normal(-.05, .32, q), rng.uniform(0, 2.6, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.35, .40, q)).clip(.35, 2.0), .3, .004); s = rng.uniform(0, R.L, 900); d = (R.HALF_W + rng.uniform(-.6, .6, 900)) * rng.choice((-1, 1), 900); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.4, 900), .05)


vinter = taiga


def douglas(p):
    """The coast range of Washington, planted again after the felling: tall Douglas firs close together, red alders where there is light, sword ferns, salal, bracken, moss, rotten logs and the stumps of the old forest."""
    R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); room = wide(R, sst, True)
    P, s, d = p.rows(3.5, 3.5, 124.0, 5.8, .3); P = P + rng.uniform(-1.4, 1.4, P.shape); s, d = R.sd(P); a = np.abs(d); m = (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (beside(s, d) > 2.6 + room(s, d)) & (rng.random(len(s)) < np.where(a < 34, .80, np.where(a < 70, .55, .36)) * (.25 + .75 * sst(5.6, 9.5, a))); P, s, d, a = P[m], s[m], d[m], a[m]
    size = np.clip(rng.normal(1.12, .15, len(s)), .7, 1.5) * (.80 + .45 * n(P, 45, 182)); rim = a < 11.0; b = rng.random(len(s)) < np.where(rim, .20 + .62 * sst(.46, .60, n(P, 26, 183)), .06 + .30 * sst(.56, .66, n(P, 30, 184))); edge = ~b & (rng.random(len(s)) < np.where(rim, .72, .12)); deep = ~(b | edge)
    for name, k, f, sink in (("beech", b, 1.0, .06), ("spruce_edge", edge, .86, .06), ("spruce_deep", deep, 1.06, .06)): put(name, P[k], s[k], d[k], size[k] * f, .035 if name == "beech" else .012, sink)
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("boulder", "bush", "young_spruce", "stump", "log") else 0)) & (rng.random(len(s)) < chance(P, d)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    far = lambda d: 1 - .65 * sst(13, 40, np.abs(d)); verge = lambda d: 1 - .92 * sst(5.6, 8.5, np.abs(d))
    some("bush", .085, 5.0, 12.0, lambda P, d: sst(.40, .58, n(P, 10, 185)), (.5, 1.3), .06, .05, 1.8); some("young_spruce", .035, 5.2, 24.0, lambda P, d: sst(.44, .60, n(P, 13, 186)), (.3, .95), .03, .03, 1.8)
    some("fern", 1.05, 3.9, 32.0, lambda P, d: far(d) * sst(4.0, 6.0, np.abs(d)) * sst(.34, .54, n(P, 8, 187)), (.8, 1.7), .10, .02, .5); some("berry", 1.0, 4.4, 30.0, lambda P, d: far(d) * sst(.42, .60, n(P, 9, 188)), (1.2, 2.4), .08, .01, .8); some("bracken", .30, 3.8, 14.0, lambda P, d: sst(.46, .62, n(P, 11, 189)), (.7, 1.25), .10, .02, .7)
    some("moss", .70, 4.2, 26.0, lambda P, d: far(d) * sst(.38, .56, n(P, 6, 90)), (.6, 1.8), .05, .02, .5); some("meadow", 3.0, 2.95, 9.0, lambda P, d: verge(d) * (.25 + .75 * sst(.36, .54, n(P, 5, 85))), (.6, 1.35), .08, .015, .12); some("hay", .8, 3.2, 8.0, lambda P, d: verge(d) * sst(.46, .62, n(P, 7, 86)), (.45, 1.0), .10, .02, .45)
    some("stick", .30, 4.4, 26.0, lambda P, d: .8, (.5, 1.6), .05); some("log", .009, 7.0, 34.0, lambda P, d: .8, (.7, 1.4), .03, .08); some("stump", .009, 6.5, 40.0, lambda P, d: .7, (.9, 1.7), .04, .06, 2.5); some("boulder", .006, 4.8, 30.0, lambda P, d: sst(.56, .66, n(P, 14, 93)), (.4, 1.0), .2, 0, 2.0); some("leaves", .08, 3.6, 16.0, lambda P, d: sst(.46, .60, n(P, 4, 91)), (.6, 1.3), .05, 0, .3)
    some("stone", 2.6, 2.9, 5.2, lambda P, d: .7 * np.exp(-((np.abs(d) - 3.5) / .8) ** 2), (.25, .9), .3, .01, .05); q = 30000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .7, R.HALF_W + rng.normal(-.05, .34, q), rng.uniform(0, 2.6, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.28, .42, q)).clip(.35, 2.2), .3, .004); s = rng.uniform(0, R.L, 1200); d = (R.HALF_W + rng.uniform(-.6, .6, 1200)) * rng.choice((-1, 1), 1200); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.4, 1200), .05)


def bush(p):
    """The bush of the East Cape of New Zealand: tall evergreen trees over a storey of tree ferns, shrubs of manuka, ferns down to the ditch, toetoe where a slip has let in the light. In the rain forest of the Ivory Coast (`selva`) there are no tree ferns; tall grass stands along the road."""
    wet = p.KIND == "selva"
    R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); room = wide(R, sst, True)
    P, s, d = p.rows(5.2, 5.2, 124.0, 6.4, .7); P = P + rng.uniform(-2.2, 2.2, P.shape); s, d = R.sd(P); a = np.abs(d); m = (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (beside(s, d) > 3.2 + room(s, d)) & (rng.random(len(s)) < np.where(a < 40, .80, .62) * (.30 + .70 * sst(6.5, 11.0, a))); P, s, d, a = P[m], s[m], d[m], a[m]
    size = np.clip(rng.normal(.82, .18, len(s)), .45, 1.3) * (.70 + .55 * n(P, 40, 192)) * (.72 + .28 * sst(7.0, 16.0, a)); put("beech", P, s, d, size, .04, .10)
    P, s, d = spray(.030, 4.8, 60.0, .5); m = (beside(s, d) > 2.0 + .8 * room(s, d)) & (rng.random(len(s)) < sst(.36, .56, n(P, 13, 193)) * (1 - .6 * sst(20, 50, np.abs(d)))); P, s, d = P[m], s[m], d[m]; k = rng.uniform(.45, 1.45, m.sum()); wet or put("ponga", P, s, d, k, .0, .08); wet or put("crown", P, s, d, rng.uniform(2.3, 3.3, m.sum()), .07, .22 - 3.0 * k)          # trunks of 3 m, scaled; the crown is a fern that stands on them
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("boulder", "bush", "stump", "log") else 0)) & (rng.random(len(s)) < chance(P, d)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    far = lambda d: 1 - .65 * sst(13, 40, np.abs(d)); verge = lambda d: 1 - .92 * sst(5.6, 8.5, np.abs(d))
    some("bush", .15, 4.8, 26.0, lambda P, d: (1 - .6 * sst(10, 24, np.abs(d))) * sst(.36, .54, n(P, 9, 195)), (.45, 1.35), .06, .05, 1.6); some("fern", 1.35, 3.8, 32.0, lambda P, d: far(d) * sst(3.8, 5.2, np.abs(d)) * sst(.30, .50, n(P, 7, 197)), (.8, 2.1), .12, .02, .4); some("bracken", .35, 3.7, 14.0, lambda P, d: sst(.46, .62, n(P, 11, 199)), (.7, 1.3), .10, .02, .6)
    some("berry", .60, 4.4, 26.0, lambda P, d: far(d) * sst(.46, .62, n(P, 9, 198)), (1.0, 2.0), .08, .01, .8); some("moss", .70, 4.0, 24.0, lambda P, d: far(d) * sst(.38, .56, n(P, 6, 90)), (.6, 1.8), .05, .02, .4); some("meadow", 2.8, 2.9, 9.0, lambda P, d: verge(d) * (.25 + .75 * sst(.36, .54, n(P, 5, 85))), (.6, 1.4), .08, .015, .12); some("hay", 1.6 if wet else .45, 3.6, 9.5, lambda P, d: sst(*((.36, .52) if wet else (.52, .64)), n(P, 8, 196)), (1.2, 2.9) if wet else (1.2, 2.3), .10, .02, .7)
    some("stick", .30, 4.2, 24.0, lambda P, d: .8, (.5, 1.6), .05); some("log", .006, 7.0, 34.0, lambda P, d: .8, (.7, 1.4), .03, .08); some("stump", .003, 6.5, 30.0, lambda P, d: .7, (.8, 1.4), .04, .06, 2.5); some("boulder", .020, 4.4, 30.0, lambda P, d: sst(.52, .66, n(P, 12, 93)), (.4, 1.2), .2, 0, 2.0); some("leaves", .10, 3.6, 16.0, lambda P, d: sst(.44, .60, n(P, 4, 91)), (.6, 1.3), .05, 0, .2)
    some("stone", 2.6, 2.7, 5.0, lambda P, d: .7 * np.exp(-((np.abs(d) - 3.2) / .8) ** 2), (.25, .9), .3, .01, .05); q = 30000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .7, R.HALF_W + rng.normal(-.05, .34, q), rng.uniform(0, 2.4, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.28, .42, q)).clip(.35, 2.2), .3, .004); s = rng.uniform(0, R.L, 1600); d = (R.HALF_W + rng.uniform(-.7, .6, 1600)) * rng.choice((-1, 1), 1600); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.4, 1600), .05)


selva = bush


def crete(p):
    """Clay hills in Tuscany: oak woods in the hollows, broom and junipers on the slopes, stubble fields, tall straw along a white road."""
    R, rng, put, spray, sst, kind = p.R, p.rng, p.put, p.spray, p.sst, p.kind; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); room = wide(R, sst, True); of = lambda P, s, d, wood, scrub, field: (lambda k: np.where(k == "wood", wood, np.where(k == "scrub", scrub, field)))(kind(P, s, d))
    P, s, d = p.rows(4.8, 4.8, 124.0, 5.8, .6); P = P + rng.uniform(-2, 2, P.shape); s, d = R.sd(P); a = np.abs(d); m = (np.maximum(R.over(P, 1), R.over(P, 2)) < -.7) & (beside(s, d) > 2.9 + room(s, d)) & (rng.random(len(s)) < of(P, s, d, .74, .10 * sst(.44, .60, n(P, 24, 201)) + .015, .004) * (.4 + .6 * sst(5.6, 9.5, a))); P, s, d = P[m], s[m], d[m]; put("beech", P, s, d, np.clip(rng.normal(1.10, .22, len(s)), .6, 1.7) * (.85 + .35 * n(P, 40, 203)), .05, .12)
    def some(name, dens, a, b, wood, scrub, field, spot, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("boulder", "bush") else 0)) & (rng.random(len(s)) < of(P, s, d, wood, scrub, field) * (sst(*spot[1:], n(P, spot[0], spot[0] + 200)) if spot else 1)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    some("bush", .11, 4.4, 60.0, .55, 1, .02, (9, .40, .58), (.4, 1.15), .05, .06, 1.2); some("hay", 1.7, 2.95, 9.0, .5, 1, 1, (5, .30, .50), (.55, 1.25), .10, .02, .2); some("hay", .55, 9.0, 60.0, .10, .8, .15, (8, .36, .54), (.5, 1.1), .10, .02); some("meadow", 1.9, 2.8, 22.0, .55, .8, 1, (5, .28, .46), (.5, 1.2), .08, .015, .12); some("meadow", .75, 22.0, 75.0, .10, .6, 1, (7, .24, .42), (.8, 1.5), .08, .015)
    some("heather", .22, 4.6, 34.0, .3, .8, 0, (9, .48, .62), (1.0, 2.0), .08, .04, .8); some("bracken", .14, 4.0, 22.0, 1, .3, 0, (11, .48, .60), (.5, 1.0), .12, .03, .8); some("leaves", .50, 2.8, 22.0, 1, .10, 0, (4, .35, .55), (.7, 1.6), .05); some("stick", .12, 4.2, 24.0, .8, .1, 0, None, (.5, 1.3), .05); some("boulder", .012, 4.4, 40.0, .5, 1, .1, (10, .50, .62), (.4, 1.1), .25, 0, 1.6)
    some("stone", 2.8, 2.7, 5.2, .7, .7, .7, None, (.25, .9), .3, .01); q = 24000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .7, R.HALF_W + rng.normal(-.05, .32, q), rng.uniform(0, 2.4, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.25, .42, q)).clip(.35, 2.2), .3, .004); s = rng.uniform(0, R.L, 700); d = (R.HALF_W + rng.uniform(-.6, .6, 700)) * rng.choice((-1, 1), 700); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.4, 700), .05)


def savanna(p):
    """The Rift Valley: grass in tussocks, umbrella thorns far apart and whistling thorn in groups, blocks of lava."""
    R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); room = wide(R, sst, True)
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free + (room(s, d) if name in ("beech", "boulder", "bush") else 0)) & (rng.random(len(s)) < chance(P, d)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    some("beech", .0085, 7.5, 124.0, lambda P, d: sst(.44, .66, n(P, 55, 211)) + .05, (.55, 1.15), .05, .10, 3.5); some("bush", .050, 4.8, 110.0, lambda P, d: sst(.50, .66, n(P, 24, 212)), (.35, 1.1), .06, .05, 1.4)
    some("hay", 1.5, 2.95, 26.0, lambda P, d: .25 + .75 * sst(.36, .54, n(P, 6, 213)), (.5, 1.15), .10, .02, .25); some("hay", .42, 26.0, 100.0, lambda P, d: .3 + .7 * sst(.38, .56, n(P, 9, 214)), (.9, 1.7), .10, .02); some("meadow", 2.2, 2.8, 24.0, lambda P, d: .2 + .8 * sst(.34, .52, n(P, 5, 85)), (.5, 1.3), .08, .015, .12); some("meadow", .55, 24.0, 80.0, lambda P, d: .3 + .7 * sst(.34, .52, n(P, 7, 86)), (.9, 1.7), .08, .015)
    some("boulder", .040, 4.4, 80.0, lambda P, d: sst(.52, .66, n(P, 15, 93)), (.4, 1.5), .25, 0, 1.8); some("stick", .05, 4.2, 24.0, lambda P, d: .6, (.5, 1.3), .05); some("stone", 2.8, 2.7, 5.6, lambda P, d: .6 * np.exp(-((np.abs(d) - 3.4) / .9) ** 2), (.3, 1.2), .3, .01)
    q = 26000; s = rng.uniform(0, R.L, q); d = np.where(rng.random(q) < .7, R.HALF_W + rng.normal(-.05, .36, q), rng.uniform(0, 2.6, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.15, .45, q)).clip(.35, 2.6), .3, .004); s = rng.uniform(0, R.L, 300); d = (R.HALF_W + rng.uniform(-.6, .6, 300)) * rng.choice((-1, 1), 300); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.4, 300), .05)


def mato(p):
    """Northern Portugal: hills without trees, gorse and heather to the knee and to the hip, granite boulders, dead bracken, straw and new grass; a few pines in groups."""
    R, rng, put, spray, sst = p.R, p.rng, p.put, p.spray, p.sst; n = lambda P, k, seed: p.fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); beside = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)); heap = lambda P: sst(.54, .68, n(P, 24, 181)) + .7 * sst(.45, .8, slope(R, P)); gorse = lambda P: sst(.46, .56, n(P, 11, 182)); far = lambda d: 1 - .55 * sst(16, 44, np.abs(d))
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0, free=.1): P, s, d = spray(dens, a, b); m = (beside(s, d) > free) & (rng.random(len(s)) < chance(P, d)); k = rng.uniform(*scale, m.sum()); rocks(p, P[m], s[m], d[m], k, tilt) if name == "boulder" else put(name, P[m], s[m], d[m], k, tilt, sink)
    some("gorse", .62, 3.8, 60.0, lambda P, d: far(d) * gorse(P), (.7, 1.9), .10, .08, 1.3); some("gorse", .16, 58.0, 118.0, lambda P, d: gorse(P), (1.2, 2.4), .10, .10); some("heather", 1.05, 3.6, 60.0, lambda P, d: far(d) * (1 - .8 * gorse(P)) * (.25 + .75 * sst(.40, .54, n(P, 8, 183))), (1.0, 2.5), .08, .03, .6); some("heather", .30, 58.0, 118.0, lambda P, d: 1 - .7 * gorse(P), (1.6, 3.0), .08, .04)
    some("hay", 1.25, 3.1, 58.0, lambda P, d: far(d) * (1 - .7 * gorse(P)) * (.15 + .85 * sst(.40, .56, n(P, 7, 86))), (.45, 1.05), .10, .02, .4); some("hay", .26, 58.0, 118.0, lambda P, d: 1 - .8 * gorse(P), (.7, 1.2), .10, .02); some("meadow", 2.8, 2.9, 22.0, lambda P, d: far(d) * (.30 + .70 * sst(.36, .54, n(P, 5, 85))), (.5, 1.3), .08, .015, .12); some("bracken", .34, 4.0, 40.0, lambda P, d: sst(.52, .64, n(P, 10, 88)), (.4, .85), .22, .03, .8)
    P, s, d = spray(.012, 14.0, 118.0, .5); m = (beside(s, d) > 9) & (rng.random(len(s)) < sst(.60, .68, n(P, 34, 184))); put("pine", P[m], s[m], d[m], rng.uniform(.45, .85, m.sum()), .03, .06); some("bush", .012, 6.0, 90.0, lambda P, d: sst(.50, .62, n(P, 20, 164)), (.4, 1.0), .05, .06, 3.0)
    some("boulder", .11, 4.8, 118.0, lambda P, d: np.clip(.05 + heap(P), 0, 1) * (1 - .35 * sst(30, 90, np.abs(d))), (.5, 1.9), .3, 0, 2.2); some("boulder", .022, 10.0, 118.0, lambda P, d: np.clip(heap(P), 0, 1), (1.8, 3.4), .25, 0, 6.5)
    some("stone", 2.8, 2.85, 5.4, lambda P, d: .7 * np.exp(-((np.abs(d) - 3.5) / .8) ** 2), (.3, 1.1), .3, .01); some("stick", .03, 5.0, 24.0, lambda P, d: .5, (.4, .8), .05)
    q = 24000; s = rng.uniform(0, R.L, q); d = (R.HALF_W + rng.normal(.02, .32, q)) * rng.choice((-1, 1), q); put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.12, .46, q)).clip(.4, 2.7), .3, .004)


def parapets(p):
    R, rng, fbm = p.R, p.rng, p.fbm
    # walls on the side of the valley where the road bends, in runs of at least 14 m; gaps where the boards of the stage stand
    s = np.arange(1.0, R.L, LENGTH - .04)
    for side in (-1, 1):
        drop = R.shape(s, side * (R.edge(s, side) + 7.0)); bend = np.convolve(np.abs(R._i(s, R.K)), np.ones(13) / 13, "same"); on = (drop < -1.3) & ((bend > 1 / 75) | (fbm(s / 45, 0 * s + side, 126, 2) > (.60 if p.R.c.WOOD == "south" else .50)))
        for x in R.c.OPEN: on &= (s < x[0]) | (s > x[1])
        cut = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); runs = [(a, b) for a, b in cut.reshape(-1, 2) if b - a >= 7]; i = np.concatenate([np.arange(a, b) for a, b in runs] or [np.zeros(0, int)]); t = s[i]; d = side * (R.edge(t, side) + .52); P = R.xy(t, d); m = len(t); print("walls", side, [(round(s[a]), round(s[b - 1])) for a, b in runs])
        # they follow the road and its slope; the pieces of a run overlap a little on the outside of a bend
        g = R._i(t, np.gradient(R.Z, R.DS)); rot = np.c_[0 * t, -np.arctan(g), np.pi / 2 - R._i(t, R.HEAD) - np.arctan(side * (R.edge(t + .8, side) - R.edge(t - .8, side)) / 1.6)]; q = [np.c_[P, R._i(t, R.Z) + R.shape(t, d, P)], rot, np.full(m, 1.0), rng.integers(0, 1 << 20, m), t, d]; p.things["wall"] = q if "wall" not in p.things else [np.concatenate(z) for z in zip(p.things["wall"], q)]
