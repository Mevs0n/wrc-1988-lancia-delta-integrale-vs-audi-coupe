"""Wood, heath and stones of a generated stage -> OUT/scatter.pack, OUT/litter.pack (bare birches and the small things of the road), BUILD_DIR/solids.npz.   STAGE=cropton BUILD_DIR=… OUT=… python plants.py
Which tree stands where comes from the settings of the stage: BLOCKS = compartments of the forest along the road. A British plantation: straight rows, one kind per block, clear-felled ground between them, bare birches along the edge."""
import json, math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "film")]
from film import R, STAGE as OUT
from core import fbm, noise, sst
from pack import write_pack, read_pack, oct_encode, snorm, unorm, interleave
c, BUILD, TAU, REACH, CELL = R.c, os.environ["BUILD_DIR"], 2 * np.pi, 300.0, 10.0
V = dict(spruce_edge="spruce_edge_a spruce_edge_b spruce_edge_c", spruce_deep="spruce_deep_a spruce_deep_b spruce_deep_c", pine="pine_a pine_b", birch="birch_bare_a birch_bare_b birch_bare_c", young_spruce="young_spruce_a young_spruce_b young_spruce_c", bracken="bracken_a_dead bracken_b_dead bracken_c_dead", heather="heather_a heather_b heather_c", grass_tall="grass_tall_a_dead grass_tall_c_dead grass_tall_d_dead", sedge="grass_tall_b_dead grass_tall_d_dead", grass_short="grass_short_a_dead grass_short_b_dead grass_short_c_dead grass_short_d_dead", moss="moss_a moss_b moss_c", stick="stick_a stick_b stick_c stick_d", stump="stump_a stump_b stump_c", log="log_a log_b log_c", boulder="boulder_a boulder_b boulder_c", stone="stone_a stone_b stone_c stone_d", litter_stone=" ".join(f"stone_{i}" for i in range(10)), litter_twig="twig_0 twig_1 twig_2 twig_3")
KIND = getattr(c, "WOOD", ""); WINTER, MAQUIS = KIND == "winter", KIND not in ("", "south", "winter"); SOUTH = WINTER or MAQUIS or getattr(c, "WOOD", "") == "south"
if SOUTH: V = {k: v for k, v in V.items() if k in ("spruce_edge", "pine", "moss", "stick", "stump", "log", "stone", "litter_stone", "litter_twig")} | dict(beech="beech_a beech_b beech_c beech_d beech_e beech_f beech_g", bush="bush_a bush_b bush_c bush_d bush_e bush_f", meadow="meadow_a meadow_b meadow_c meadow_d", hay="hay_a hay_c hay_d", bracken="brake_a brake_b brake_c", fern="fern_a fern_b fern_c fern_d", heather="heather_a heather_b heather_c", boulder="boulder_a boulder_b boulder_c boulder_d boulder_e", leaves="fallen_a fallen_b fallen_c fallen_d", litter_leaf=" ".join(f"leaf_{i:02d}" for i in range(16)), wall="wall_a wall_b wall_c wall_d")
EDGE = getattr(c, "EDGE", None)                                                               # the walls of bracken, gorse and bramble beside a British forest road
if EDGE: V |= dict(gorse="gorse_a gorse_b gorse_c", bramble="bramble_a bramble_b bramble_c", brake="brake_a brake_b brake_c" if EDGE.get("summer") else V["bracken"], sapling="small_birch_a small_birch_b shrub_a shrub_b")
if MAQUIS: V |= dict(boulder="granite_a granite_b granite_c granite_d granite_e")
if KIND == "pampa": V |= dict(heather="cushion_a cushion_b cushion_c")
if KIND == "mato": V |= dict(gorse="gorse_a gorse_b gorse_c", heather="torga_a torga_b torga_c")
if KIND in ("taiga", "douglas"): V |= dict(beech="koivu_a koivu_b koivu_c koivu_d", bush="koivu_e koivu_f koivu_g koivu_h koivu_i", berry="blueberry_a blueberry_b blueberry_c lingonberry_a lingonberry_b lingonberry_c", spruce_deep="spruce_deep_a spruce_deep_b spruce_deep_c", young_spruce="young_spruce_a young_spruce_b young_spruce_c")
if KIND == "vinter": V |= dict(beech="birch_bare_a birch_bare_b birch_bare_c", bush="birch_bare_a birch_bare_b birch_bare_c", spruce_deep="spruce_deep_a spruce_deep_b spruce_deep_c", young_spruce="young_spruce_a young_spruce_b young_spruce_c")
if KIND == "bush": V |= dict(beech="tawa_a tawa_b tawa_c tawa_d tawa_e", bush="koivu_p koivu_q koivu_r", berry="blueberry_a blueberry_b blueberry_c lingonberry_a lingonberry_b lingonberry_c", ponga="ponga_a ponga_b ponga_c", crown="crown_a crown_c")
if KIND == "savanna": V |= dict(beech="mimosa_a mimosa_b mimosa_c mimosa_d mimosa_e", bush="mimosa_f mimosa_g mimosa_h mimosa_i")
if KIND == "selva": V |= dict(beech="tawa_a tawa_b tawa_c tawa_d tawa_e", bush="koivu_p koivu_q koivu_r", berry="blueberry_a blueberry_b blueberry_c lingonberry_a lingonberry_b lingonberry_c")
if KIND == "sintra": V |= dict(beech=" ".join(f"koivu_s{q}" for q in "abcdefg"), bush=" ".join(f"koivu_t{q}" for q in "abcdef"))
if KIND in ("douglas", "bush", "selva", "sintra"): V |= dict(fern="lush_a lush_b lush_c lush_d", bracken="lush_e lush_f lush_g", **(dict(berry="lush_h lush_i lush_j lush_k lush_l lush_m") if KIND != "sintra" else {}))
if WINTER: V["birch"] = "birch_bare_a birch_bare_b birch_bare_c"
V = {k: v.split() for k, v in V.items()}; BIG = ("spruce_edge", "pine", "beech", "birch") if WINTER else ("spruce_edge", "pine", "beech", *(("spruce_deep",) if KIND in ("taiga", "vinter", "douglas") else ())) if SOUTH else ("spruce_edge", "spruce_deep", "pine", "birch")
LEAFY = (*BIG, *(("brake", "gorse", "bramble", "sapling") if EDGE else ()), *(("bush", "bracken", "heather", "hay", "fern", *(("gorse",) if KIND == "mato" else ())) if SOUTH else ("young_spruce", "bracken", "heather", "grass_tall", "sedge")))                                          # what holds back light: light.py
TYPES = [("tree", "fixed", 0), ("boulder", "fixed", 0), ("stack", "fixed", 0), ("post", "breaks", 3), ("board", "breaks", 9), ("fence", "breaks", 6), ("tape", "breaks", 1), ("stump", "fixed", 0), ("log", "fixed", 0), ("sign", "breaks", 14), ("pole", "breaks", 1), ("culvert", "fixed", 0), ("bush", "bends", 0)]; T = {n: i for i, (n, _, _) in enumerate(TYPES)}
TRUNK = dict(spruce_edge=.0084, spruce_deep=.0065, pine=.0095, birch=.0070, ponga=.036, beech=.0070 if KIND in ("taiga", "vinter", "douglas") else .0120)


def block(P, s, d):
    """What the place belongs to: index into c.BLOCKS; edges between blocks are a little ragged."""
    w = s + 6 * (fbm(P[:, 0] / 30, P[:, 1] / 30, 81, 2) - .5); out = np.full(len(s), len(c.BLOCKS) - 1)
    for i, (a, b, d0, d1, _) in reversed(list(enumerate(c.BLOCKS))): out[(w >= a) & (w < b) & (d >= d0) & (d < d1)] = i
    return out
def kind(P, s, d): return np.array([b[4] for b in c.BLOCKS])[block(P, s, d)]
def light_at(P, s, d):
    """1 on clear-felled ground and among young trees, 0 in the wood."""
    k = kind(P, s, d); return np.where((k == "felled") | (k == "open"), 1.0, np.where(k == "young", .8, np.where(k == "pine", .35, 0.0)))


rng = np.random.default_rng(1988)
def rows(step, between, reach, inner, angle):
    """Places of a plantation: rows `between` metres apart, a tree every `step` metres. -> P, s, d on the stage's side of the mirrors."""
    lo, hi = np.array([R.X.min(), R.Y.min()]) - reach, np.array([R.X.max(), R.Y.max()]) + reach; m = np.hypot(*(hi - lo)) / 2; u, v = np.meshgrid(np.arange(-m, m, step), np.arange(-m, m, between)); u, v = u.ravel() + rng.normal(0, .16 * step, u.size), v.ravel() + rng.normal(0, .10 * between, u.size); P = (lo + hi) / 2 + np.stack([u * math.cos(angle) - v * math.sin(angle), u * math.sin(angle) + v * math.cos(angle)], 1)
    P = P[(np.maximum(R.over(P, 1), R.over(P, 2)) < -.7)]; q = R.tree.query(P, distance_upper_bound=reach + 1, workers=-1)[0]; P = P[np.isfinite(q)]; s, d = R.sd(P); k = (np.abs(d) < reach) & (np.abs(d) > inner); return P[k], s[k], d[k]
def spray(density, d0, d1, gap=.03):
    """Random places between d0 and d1 beside the road, about `density` per square metre."""
    n = int(density * 2 * (d1 - d0) * R.L); s, d = rng.uniform(0, R.L, n), rng.uniform(d0, d1, n) * rng.choice((-1, 1), n); P = R.xy(s, d); s1, d1_ = R.sd(P); k = (np.abs(d1_) > np.abs(d) - .3) & (np.maximum(R.over(P, 1), R.over(P, 2)) < -gap); return P[k], s1[k], d1_[k]


things = {}
def put(name, P, s, d, scale, tilt=.03, sink=.0, pick=None):
    n = len(s)
    if not n: return
    z = R._i(s, R.Z) + R.shape(s, d, P) - sink; q = [np.c_[P, z], np.c_[rng.normal(0, tilt, (n, 2)), rng.uniform(0, TAU, n)], np.broadcast_to(scale, n).copy(), rng.integers(0, 1 << 20, n) if pick is None else pick, s, d]
    things[name] = q if name not in things else [np.concatenate(a) for a in zip(things[name], q)]


def wood():
    for angle, step, between in ((c.ROWS, 2.6, 3.6),):
        P, s, d = rows(step, between, 124.0, EDGE["trees"] - .3 if EDGE else 7.2, angle); k = kind(P, s, d); a = np.abs(d); keep = rng.random(len(s)) < np.where(a > 17, *EDGE.get("wood", (.34, .80))) if EDGE else rng.random(len(s)) < np.where(a < 36, .80, np.where(a < 70, .42, .27)); tree = (k == "spruce") | (k == "pine"); near = a < 9.4
        lit = np.zeros(len(s), bool)                                                          # the first trees beside the road or beside open ground keep their branches down to the ground
        for off in ((9, 0), (-9, 0), (0, 9), (0, -9)): P2 = P + np.array(off); s2, d2 = R.sd(P2); lit |= light_at(P2, s2, d2) > .5
        edge = (tree & (k == "spruce")) & ((a < 12.5) & (rng.random(len(s)) < .55) | lit & (rng.random(len(s)) < .5)); size = np.clip(rng.normal(1.0, .11, len(s)), .7, 1.3) * (.86 + .3 * fbm(P[:, 0] / 40, P[:, 1] / 40, 82, 2)); m = keep & edge & ((a > 9.6) | (rng.random(len(s)) < .3)); 
        if EDGE: m = keep & (k == "spruce") & (a > EDGE["trees"]) & (rng.random(len(s)) < EDGE.get("skirts", .06)); near = a < EDGE["trees"]; edge = m
        put("spruce_edge", P[m], s[m], d[m], size[m] * np.where(a[m] < 11, .72, .88), .010, .06); deep = keep & (k == "spruce") & ~edge & ~near; put("spruce_deep", P[deep], s[deep], d[deep], size[deep], .012, .06); pn = keep & (k == "pine") & (a > 8.4) & (rng.random(len(s)) < .72); put("pine", P[pn], s[pn], d[pn], size[pn], .015, .05)
        stub = (k == "felled") & (a < 60) & (rng.random(len(s)) < .5); put("stump", P[stub], s[stub], d[stub], rng.uniform(.55, 1.0, stub.sum()), .03, .05); y = (k == "young") & (rng.random(len(s)) < .8); put("young_spruce", P[y], s[y], d[y], rng.uniform(.75, 1.35, y.sum()), .02, .03)
    P, s, d = spray(.040, 6.0, 26.0, .7); k = kind(P, s, d); m = rng.random(len(s)) < np.where(k == "felled", .30, np.where(np.abs(d) < 11, .95, .25)) * sst(.40, .62, fbm(P[:, 0] / 22, P[:, 1] / 22, 83, 2)); m &= not (EDGE and EDGE.get("summer")); put("birch", P[m], s[m], d[m], rng.uniform(.65, 1.15, m.sum()), .03, .04)
    P, s, d = spray(.010, 5.4, 12.0, .4); m = rng.random(len(s)) < sst(.45, .65, fbm(P[:, 0] / 15, P[:, 1] / 15, 84, 2)); put("young_spruce", P[m], s[m], d[m], rng.uniform(.4, .9, m.sum()), .03, .03)                                # self-sown at the edge


def floor():
    def some(name, dens, a, b, chance, scale, tilt=.05, sink=.0):
        P, s, d = spray(dens, a, b); lit = np.maximum(light_at(P, s, d), 1 - sst(5.5, 9.5, np.abs(d))); far = 1 - .6 * sst(14, 40, np.abs(d)); m = rng.random(len(s)) < chance(P, s, d, lit) * far; put(name, P[m], s[m], d[m], rng.uniform(*scale, m.sum()), tilt, sink)
    n = lambda P, k, seed: fbm(P[:, 0] / k, P[:, 1] / k, seed, 3)
    if EDGE: edge()
    some("grass_short", 2.6, 2.75, 15.0, lambda P, s, d, l: l * sst(2.7, 3.8, np.abs(d)) * (.35 + .65 * sst(.38, .55, n(P, 5, 85))), (.55, 1.35), .08, .015); some("grass_tall", 1.25, 3.4, 24.0, lambda P, s, d, l: l * sst(3.3, 4.6, np.abs(d)) * sst(.36, .58, n(P, 7, 86)), (.45, 1.15), .10, .02)
    some("sedge", .55, 3.6, 5.4, lambda P, s, d, l: .8 * sst(.42, .6, n(P, 9, 87)), (.40, .95), .10, .02); some("bracken", .75, 4.6, 34.0, lambda P, s, d, l: (.25 + .75 * l) * sst(.45, .60, n(P, 11, 88)), (.45, 1.05), .12, .03); some("heather", .95, 4.0, 36.0, lambda P, s, d, l: l * sst(.46, .60, n(P, 13, 89)), (.55, 1.45), .08, .02)
    some("moss", .85, 3.8, 24.0, lambda P, s, d, l: (1 - .75 * l) * sst(.42, .60, n(P, 6, 90)), (.5, 1.6), .05, .02); some("stick", .30, 5.0, 26.0, lambda P, s, d, l: 1 - .5 * l, (.5, 1.5), .05); some("log", .006, 8.0, 32.0, lambda P, s, d, l: .35 + .5 * l, (.6, 1.2), .03, .05); some("boulder", .010, 4.7, 30.0, lambda P, s, d, l: .5 + 0 * l, (.5, 1.1), .2, .08); some("stone", 3.2, 2.3, 5.2, lambda P, s, d, l: .75 * np.exp(-((np.abs(d) - 2.9) / .8) ** 2), (.25, 1.0), .3, .01)
    n_ = 62000; s = rng.uniform(0, R.L, n_); d = rng.uniform(-3.2, 3.2, n_); from_ = np.minimum(np.abs(np.abs(d - R._i(s, R.LINE)) - .74), .5); m = rng.random(n_) < .08 + 1.25 * from_ + .35 * sst(1.7, 2.3, np.abs(d)); s, d = s[m], d[m]; put("litter_stone", R.xy(s, d), s, d, np.exp(rng.normal(-.15, .42, len(s))).clip(.4, 2.5), .3, .004)
    s = rng.uniform(0, R.L, 2600); d = rng.uniform(1.5, 3.3, 2600) * rng.choice((-1, 1), 2600); put("litter_twig", R.xy(s, d), s, d, rng.uniform(.5, 1.7, 2600), .05)


def edge():
    """What closes the view beside the road: bracken as high as a man, cushions of gorse, bramble in front of them, straw on the verge. No ground shows through."""
    n = lambda P, k, seed: fbm(P[:, 0] / k, P[:, 1] / k, seed, 3); w = lambda s, d: np.abs(d) - R.edge(s, np.sign(d)) - EDGE["verge"] - .8 * (fbm(s / 6, np.sign(d) * 5.0, 141, 3) - .5)          # metres behind the front of the wall, which runs in and out
    thick = EDGE.get("thick", 1.0); fallen = not EDGE.get("summer")
    def some(name, dens, a, b, chance, size, tilt, sink): P, s, d = spray(dens * thick, R.HALF_W + a, R.HALF_W + b); q = w(s, d); m = rng.random(len(s)) < chance(P, q) * (1 - .55 * (kind(P, s, d) == "felled")); put(name, P[m], s[m], d[m], size(q[m]) * rng.uniform(.8, 1.2, m.sum()), tilt, sink)
    gorse = lambda P: sst(.50, .56, n(P, 7, 142)) if fallen else sst(.46, .52, n(P, 5, 142)); deep = lambda q: sst(0, .5, q) * (1 - sst(4.5, 8, q))
    gaps = (lambda P: .35 + .65 * sst(.40, .52, n(P, 2.4, 146))) if fallen else (lambda P: 1)          # in November half of the bracken has gone down, grass and bramble stand in the gaps
    some("brake", 3.2, .3, 9.0, lambda P, q: (1 - .85 * gorse(P)) * deep(q) * gaps(P), (lambda q: (.75 + .80 * sst(0, 1.8, q)) * rng.uniform(.6, 1.3, q.shape)) if fallen else (lambda q: (.80 + .85 * sst(0, 1.8, q)) * rng.choice((.55, .8, 1.05, 1.3), q.shape)), .34 if fallen else .26, .06)
    if fallen: some("grass_tall", 4.5, .3, 8.0, lambda P, q: (1.25 - gaps(P)) * deep(q), lambda q: .95 + 0 * q, .16, .03); some("bramble", 1.6, .6, 7.0, lambda P, q: (1.15 - gaps(P)) * deep(q), lambda q: 1.5 + 0 * q, .16, .06)
    some("gorse", 3.4, .3, 8.0, lambda P, q: gorse(P) * deep(q), lambda q: 1.6 + 1.7 * sst(0, 1.6, q), .10, .10)
    some("bramble", 4.4 if fallen else 1.0, .1, 4.0, lambda P, q: sst(-.15, .15, q) * (1 - sst(.8, 2.4, q)) * sst(.40, .52, n(P, 4, 143)), (lambda q: .85 + .6 * sst(0, .9, q)) if fallen else (lambda q: 1.0 + .7 * sst(0, .9, q)), .30, .06)          # in summer bramble climbs over the foot of the wall
    some("grass_tall", 3.0 if fallen else 5.0, .1, 2.6, lambda P, q: .75 * sst(-.45, -.1, q) * (1 - sst(.2, .7, q)), lambda q: .55 + 0 * q if fallen else rng.uniform(.4, .8, q.shape), .12, .03)
    some("grass_short", 22.0, -.30, 1.6, lambda P, q: .95 * (1 - sst(.0, .5, q)) * sst(.24, .44, n(P, 1.6, 144)), lambda q: .55 + 0 * q, .10, .03)
    if EDGE.get("middle"): m_ = int(16 * R.L); s = rng.uniform(0, R.L, m_); d = R._i(s, R.LINE) + rng.normal(0, .22, m_); P = R.xy(s, d); m = rng.random(m_) < .9 * sst(.30, .55, n(P, 2.2, 145)); put("grass_short", P[m], s[m], d[m], rng.uniform(.30, .75, m.sum()), .16, .02)
    if EDGE.get("summer"): some("sapling", .035, 1.6, 9.0, lambda P, q: sst(1.0, 1.6, q), lambda q: 1.15 + 0 * q, .03, .05)


def thicket(end):
    """Dense young wood at the far end of the mirrored world, so that nobody looks out of it."""
    y, d = np.meshgrid(np.arange(222, 297, 4.2), np.arange(-95, 95.1, 4.2)); y, d = (a.ravel() + rng.uniform(-1.7, 1.7, a.size) for a in (y, d)); k = np.abs(d) > 5.8; y, d = y[k], d[k]; s = y if end == 1 else R.L - y; P = R.xy(s, d); s1, d1 = R.sd(P); k = np.abs(d1) > 5.5; P, s, d = P[k], s1[k], d1[k]; n = len(s)
    return [np.c_[P, R._i(s, R.Z) + R.shape(s, d, P) - .06], np.c_[rng.normal(0, .012, (n, 2)), rng.uniform(0, TAU, n)], rng.uniform(.75, 1.2, n), rng.integers(0, 1 << 20, n), s, d]


FAR = {**dict.fromkeys(BIG, 300), "young_spruce": 300, "stump": 110, "log": 110, "boulder": 120, **dict.fromkeys(("bracken", "heather", "grass_tall", "sedge", "brake", "gorse", "bramble", "sapling"), 120), "grass_short": 90, "moss": 70, "stick": 50, "stone": 60, "litter_stone": 50, "litter_twig": 45, "beech": 300, "bush": 300, "wall": 300, "hay": 120, "fern": 100, "meadow": 90, "ponga": 200, "crown": 200, "leaves": 60, "litter_leaf": 45, "berry": 70}
def with_ends(name, q):
    """The images behind both ends; last column = place along the road, < 0 behind the start, > length behind the finish."""
    A = [[*q, q[4]]]
    for end in (1, 2):
        y = q[4] if end == 1 else R.L - q[4]; k = y <= FAR[name]; g = [a[k] for a in q]
        if KIND not in ("pampa", "mato", "crete", "savanna") and name == ("beech" if SOUTH and not WINTER else "spruce_edge"): g = [np.concatenate(z) for z in zip(g, thicket(end))]
        p = R.image(g[0], end); owner = R.over(p, end) >= R.over(p, 3 - end); a = R.end[end - 1][1]; g = [p, np.stack([-g[1][:, 0], g[1][:, 1], 2 * math.atan2(a[1], a[0]) + np.pi - g[1][:, 2]], 1), *g[2:]]; g.append(-g[4] if end == 1 else 2 * R.L - g[4]); A.append([z[owner] for z in g])
    return [np.concatenate(z) for z in zip(*A)]


LIE = dict(meadow=1.0, moss=1.0, leaves=1.0, stick=1.0, heather=.8, berry=.7, hay=.6, fern=.5, bracken=.4)          # how far a low plant leans back with the slope it grows on
def lie(name, p, rot):
    """What lies on the ground lies on it on a bank as well: upright, the lower half of a tuft hangs in the air like a small island. The tilt comes before the turn."""
    if name not in LIE or not len(p): return rot
    g = [(R.ground(p[:, :2] + np.array(o) * .4) - R.ground(p[:, :2] - np.array(o) * .4)) / .8 for o in ((1, 0), (0, 1))]; c, n = np.cos(rot[:, 2]), np.sin(rot[:, 2]); a, b = (np.arctan(np.clip(q, -1.4, 1.4)) * LIE[name] for q in (c * g[0] + n * g[1], -n * g[0] + c * g[1]))
    return np.c_[rot[:, 0] + b, rot[:, 1] - a, rot[:, 2]]


def pack():
    names, tilts, classes, words, places, extra = [], [], [], [], [], {}
    for name in sorted(things, key=lambda n: (n.startswith("litter"), n not in BIG)):
        p, rot, scale, pick, s, d, there = with_ends(name, things[name]); i = np.argsort(there, kind="stable"); p, rot, scale, pick, s, d, there = (a[i] for a in (p, rot, scale, pick, s, d, there)); rot = lie(name, p, rot); u = round(float(max(np.percentile(np.abs(rot[:, :2]), 99.5) / 7.4, .008)), 4); base = np.arange(len(names), len(names) + len(V[name]), dtype=np.uint32); names += V[name]; tilts += [u] * len(base); v = base[pick % len(base)]
        k = i < len(things[name][4]); extra[name] = (p, rot, scale, np.array(V[name])[pick % len(base)], s, d, there); g = np.array([1024, 1024, 4096.]) if name.startswith("litter") else np.array([512, 512, 1024.]); w = np.empty((len(s), 4), np.uint32); w[:, :3] = (np.round(p * g) / g).astype(np.float32).view(np.uint32); tx, ty = (np.clip(np.round(rot[:, a] / u) + 8, 0, 15).astype(np.uint32) for a in (0, 1)); w[:, 3] = (np.round(rot[:, 2] / TAU * 256).astype(np.int64) & 255).astype(np.uint32) | np.clip(np.round(scale * 100), 1, 255).astype(np.uint32) << 8 | tx << 16 | ty << 20 | v << 24
        n0 = sum(map(len, words)); edges = np.arange(-REACH, R.L + REACH + CELL, CELL); cell = n0 + np.searchsorted(there, edges); cell[0] = n0; cell[-1] = n0 + len(s); classes.append(dict(name=name, first=n0, count=len(s), tilt=u, lies=name in LIE, variants=base.tolist(), cell=cell.tolist())); words.append(w); places.append(np.stack([np.round(s * 20), np.clip(np.round(d * 200), -32767, 32767)], 1).astype(np.int16)); print(f"{name:14s}{len(s):8d}")
    W = np.concatenate(words); names = [n if n not in names[:i] else n for i, n in enumerate(names)]; print(len(W), "instances", len(names), "variants"); t = f"{BUILD}/scatter.raw"
    write_pack(t, dict(variants=names, tilt=tilts, classes=classes, cellSize=CELL, firstCell=int(-REACH / CELL), big=list(BIG), litter=[n for n in ("litter_stone", "litter_twig", "litter_leaf") if n in things], sUnit=1 / 20, dUnit=1 / 200, note="as stage/scatter.pack"), dict(inst=W.view(np.uint8).reshape(-1, 16), sd=np.concatenate(places)), dict(inst="vertex", sd="vertex")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, os.path.join(OUT, "scatter.pack")], check=True)
    np.savez(f"{BUILD}/things.npz", **{f"{n}|{k}": a for n, q in extra.items() if n in LEAFY or n in ("boulder", "stump", "log", "wall") for k, a in zip(("p", "rot", "scale", "variant", "s", "d", "there"), q)}); return extra


def solids(extra, H):
    out = []; far = lambda t: (t > -130) & (t < R.L + 130)
    for name, kind_ in dict(spruce_edge="tree", spruce_deep="tree", pine="tree", birch="tree", stump="stump", log="log", boulder="boulder", young_spruce="bush", beech="tree", ponga="tree", bush="bush", wall="wall").items():
        if name not in extra: continue
        p, rot, k, v, s, d, there = extra[name]; m = (np.abs(d) < (14 if kind_ == "bush" else 30)) & far(there); p, rot, k, v, there = p[m], rot[m], k[m], v[m], there[m]; h, r = (np.array([H[x][i] for x in v]) for i in (0, 1))
        if kind_ == "log":
            for x in np.linspace(-.92, .92, 7): out.append(np.c_[p[:, 0] + np.cos(rot[:, 2]) * x * r * k, p[:, 1] + np.sin(rot[:, 2]) * x * r * k, .30 * h * k, p[:, 2] + h * k, np.full(len(p), T["log"]), there])
            continue
        if kind_ == "wall":
            for x in (-.75, -.25, .25, .75): out.append(np.c_[p[:, 0] + np.cos(rot[:, 2]) * x, p[:, 1] + np.sin(rot[:, 2]) * x, np.full(len(p), .25), p[:, 2] + h, np.full(len(p), T["boulder"]), there])
            continue
        rad = dict(tree=TRUNK.get(name, 0) * h + .004, stump=.55 * r, boulder=.72 * r, bush=.30 * r)[kind_] * k; ok = rad > (.18 if kind_ == "boulder" else 0); out.append(np.c_[p[:, :2], rad, p[:, 2] + h * k, np.full(len(p), T[kind_]), there][ok])
    a = np.concatenate(out); return a[np.argsort(a[:, 5], kind="stable")]


def main():
    os.makedirs(OUT, exist_ok=True); import south; (getattr(south, KIND) if MAQUIS else south.grow)(sys.modules[__name__]) if SOUTH else (wood(), floor()); extra = pack(); import birch; H = birch.make(SOUTH, WINTER, MAQUIS and KIND); a = solids(extra, H); from props import pieces; b = pieces(); a = np.concatenate([a[:, :5], b]) if len(b) else a[:, :5]; np.savez(f"{BUILD}/solids.npz", a=a, first=len(a) - len(b), types=[t[0] for t in TYPES], kinds=[t[1] for t in TYPES], mass=[t[2] for t in TYPES]); print(len(a), "solids")
if __name__ == "__main__": main()
