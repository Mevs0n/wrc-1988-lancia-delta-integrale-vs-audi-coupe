"""Finished files of the inside of a car of 1988 that has one of its own: inside_shape.py -> atlas, light of the 24 lobes, bounced light for the sun, soft lamps, paint, picture for reflections -> <out>/cabin*, pano.pack.
    node pipeline/cars80/unpack.ts public/assets/car/driver.pack work/driver.raw.pack        (the same for period/wheel.pack -> wheel80.raw.pack, period/mate.pack -> mate.raw.pack and rain/glass.pack -> glass.raw.pack)
    python pipeline/cars80/inside.py delta|coupe|field work out/folder size=4096 prt=2048 spp=64           # Python with bpy, numpy, scipy, Pillow
    node pipeline/lib/squeeze.mjs out/folder/cabin.raw.pack out/folder/cabin.pack
ambient=10: even light in hundredths, on top of the lamps. light=0 paints again and keeps the light (only when the shape has not changed). Formats: docs/ASSETS.md; order of the steps as in build.py. Side and rear panes let PANE of the light through."""
import sys, os, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import bpy, numpy as np
from concurrent.futures import ThreadPoolExecutor
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix
from scipy import ndimage as nd
from PIL import Image
import pack as PK, shape, inside_shape as I, inside_paint as IP

name, WORK, OUT = sys.argv[1:4]; opt = dict(size=4096, prt=2048, spp=64, light=1, ambient=10); opt.update((k, int(v)) for k, v in (a.split("=") for a in sys.argv[4:])); S, P = opt["size"], opt["prt"]; os.makedirs(OUT, exist_ok=True); t0 = time.time(); PANE = .70; LIGHT = os.path.join(WORK, f"light_{name}.npz")
def log(*a): print(f"[{time.time() - t0:6.1f}]", *a, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; W = I.windows(os.path.join(WORK, "glass.raw.pack")); car = getattr(I, name)(W); objs = car.parts
# ---------------------------------------------------------------- one mesh, one atlas
SIZES = dict(swpanel=4.5, haldadigits=4.5, haldaface=4, watchface=4, paper=2, tape=6, crinkle=2.0, vinyl=1.75, chrome=1.5, zinc=1.3, bezel=1.4, plastic=1.3, brass=1.2, blackgloss=1.3, shell=.52, floor=.45, felt=.55, cage=1.5, foam=.95, steel=.7, void=.35, rubber=.8, chequer=.9, dial=.3, dialglass=.2, redpaint=1.1, alu=1.1)
SMALL = {"REAR_WALL": .4, "REAR_SHELF": .5, "ARCH": .4, "SEAL_rear": .4, "FRAME_rear": .4, "FRAME_back_l": .6, "FRAME_back_r": .6, "SEAL_back_l": .6, "SEAL_back_r": .6, "TUNNEL": .8, "INTERCOM": .6}
for ob in objs:
    ob.modifiers.new("t", "TRIANGULATE"); shape.apply(ob); me = ob.data
    for q in me.polygons: q.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(ob["smooth"]))
    if ob["mat"] in ("vinyl", "crinkle", "swpanel", "shell", "plastic", "alu"): m = ob.modifiers.new("w", "WEIGHTED_NORMAL"); m.keep_sharp = True; m.weight = 60; shape.apply(ob); me = ob.data
    cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); me.normals_split_custom_set(cn.reshape(-1, 3).tolist())
    if not me.uv_layers: me.uv_layers.new(name="A")
# ---------------------------------------------------------------- what no eye in the car can see stays out of the atlas and only throws its shadow
EYES = [(x, y, z) for x in (-.10, 0, .10) for y in (-.82, -.72, -.60) for z in (1.16, 1.30)] + [(x, y, z) for x in (-.55, -.365, -.18) for y in (-.32, -.20) for z in (1.04, 1.22)] + [(.25, -.1, 1.2), (.10, .1, 1.15), (-.1, .1, 1.1), (0, .25, 1.05)]
OUTSIDE = [] if name == "delta" else [(s * 1.7, y, 1.35) for s in (-1, 1) for y in (-1.2, -.3, .6)] + [(x, 2.4, 1.5) for x in (-.6, .6)] + [(x, -3.0, 1.5) for x in (-.6, .6)]       # bodies without an inside of their own show this one through their windows
MIDDLE = np.array([0, -.4, .85])
def corners3(ob): me = ob.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); return co.reshape(-1, 3)[vi].reshape(-1, 3, 3), vi.reshape(-1, 3)
TRI = [corners3(ob) for ob in objs]; ALL = np.concatenate([t[0] for t in TRI]).astype(np.float64); still = np.concatenate([np.full(len(t[0]), ob["node"] == "body" and ob["kind"] not in ("glass", "screen")) for t, ob in zip(TRI, objs)]); own = np.nonzero(still)[0]; tree = BVHTree.FromPolygons(ALL[own].reshape(-1, 3).tolist(), np.arange(len(own) * 3).reshape(-1, 3).tolist(), all_triangles=True); nn = np.cross(ALL[:, 1] - ALL[:, 0], ALL[:, 2] - ALL[:, 0]); size = np.linalg.norm(nn, axis=1); nn /= size[:, None] + 1e-20
def seen(js):
    r = np.random.default_rng(3); out = []
    for j in js:
        if not still[j]: out.append(j); continue
        q = ALL[j]; w = [(1/3, 1/3, 1/3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)] + r.dirichlet((.7, .7, .7), min(90, 4 + int(size[j] / 2 / 4e-4) + int(260 * np.abs(np.diff(q[[0, 1, 2, 0]], axis=0)).max()) * 2 // 3)).tolist(); hit = False
        for p in np.array(w) @ q + nn[j] * .0004:
            for e in EYES + (OUTSIDE if nn[j] @ (MIDDLE - p) > 0 else []):
                d = np.subtract(e, p)
                if d @ nn[j] > 0 and tree.ray_cast(p.tolist(), d.tolist(), float(np.linalg.norm(d)))[0] is None: hit = True; break
            if hit: break
        if hit: out.append(j)
    return out
from multiprocessing import get_context
with get_context("fork").Pool(4) as pool: ok = np.zeros(len(ALL), bool); ok[np.concatenate(pool.map(seen, np.array_split(np.random.default_rng(0).permutation(len(ALL)), 32))).astype(int)] = True
at_, HIDDEN = 0, []
import bmesh
for ob, (q, vi) in list(zip(objs, TRI)):
    k = ok[at_:at_ + len(q)]; at_ += len(q); near = np.zeros(vi.max() + 1, bool); near[vi[k]] = True; k = k | near[vi].all(1); HIDDEN.append(q[~k])                               # and the triangles between those that are seen
    if k.all(): continue
    if not k.any(): objs.remove(ob); bpy.data.objects.remove(ob); continue
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~k)[0]], context="FACES"); bm.to_mesh(ob.data); bm.free(); ob.data.update()
HIDDEN = np.concatenate(HIDDEN); log("never seen:", len(HIDDEN), "of", len(ALL), "triangles")
bpy.ops.object.select_all(action="DESELECT")
for ob in objs: ob.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0, area_weight=.3, scale_to_bounds=False, correct_aspect=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
for ob in objs: k = SIZES.get(ob["mat"], 1.0) * SMALL.get(ob.name.split(".")[0], 1); u = np.zeros(len(ob.data.loops) * 2, np.float32); ob.data.uv_layers[0].uv.foreach_get("vector", u); ob.data.uv_layers[0].uv.foreach_set("vector", u * k)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0009, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT"); log("atlas")
V, N, UV, O = [], [], [], []
for i, ob in enumerate(objs):
    me = ob.data; me.calc_loop_triangles(); n = len(me.loop_triangles); lt = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get("loops", lt); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get("vector", uv); V.append(co.reshape(-1, 3)[vi][lt]); N.append(cn.reshape(-1, 3)[lt]); UV.append(uv.reshape(-1, 2)[lt]); O.append(np.full(n, i))
V, N, UV, O = (np.concatenate(a) for a in (V, N, UV, O)); UV[:, 1] = 1 - UV[:, 1]; area = np.linalg.norm(np.cross(V[1::3] - V[::3], V[2::3] - V[::3]), axis=1); keep = area > 1e-12; V, N, UV = (a.reshape(-1, 3, a.shape[1])[keep].reshape(-1, a.shape[1]) for a in (V, N, UV)); O = O[keep]
KIND = np.array([o["kind"] for o in objs]); MATS = [o["mat"] for o in objs]; NODE = np.array([o["node"] for o in objs]); NAMES = [o.name.split(".")[0] for o in objs]; ML = sorted(set(MATS)); MI = np.array([ML.index(m) for m in MATS]); log(len(O), "triangles")
du, dv = UV[1::3] - UV[::3], UV[2::3] - UV[::3]; ua = np.abs(du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0]); print("  mm per texel:", {m: round(float(np.sqrt(area[keep][MI[O] == k].sum() / max(ua[MI[O] == k].sum(), 1e-12)) / S * 1000), 2) for k, m in enumerate(ML) if m in ("vinyl", "shell", "swpanel", "crinkle", "felt", "cage", "haldadigits", "floor")})
Ng = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20); a, b, c = V[::3], V[1::3], V[2::3]; sg = np.sign(du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0])[:, None]; TT = np.repeat(((b - a) * dv[:, 1:2] - (c - a) * du[:, 1:2]) * sg, 3, 0); BB = np.repeat(((c - a) * du[:, :1] - (b - a) * dv[:, :1]) * sg, 3, 0); TT -= Ng * (TT * Ng).sum(1, keepdims=True); l = np.linalg.norm(TT, axis=1, keepdims=True); alt = np.cross(Ng, np.where(np.abs(Ng[:, 2:]) < .9, (0, 0, 1), (1, 0, 0))); TT = np.where(l > 1e-12, TT / np.maximum(l, 1e-20), alt / np.linalg.norm(alt, axis=1, keepdims=True)); HH = np.where((np.cross(Ng, TT) * BB).sum(1) >= 0, 1., -1.)


def cover(size):
    tri, b1, b2 = np.full((size, size), -1, np.int32), np.zeros((size, size), np.float32), np.zeros((size, size), np.float32); Q = UV.reshape(-1, 3, 2) * size - .5
    for i, q in enumerate(Q):
        x0, y0 = np.maximum(np.floor(q.min(0) - .5), 0).astype(int); x1, y1 = np.minimum(np.ceil(q.max(0) + .5), size - 1).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b = q[1] - q[0], q[2] - q[0]; det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-9: continue
        dx, dy = X - q[0, 0], Y - q[0, 1]; u, v = (dx * b[1] - dy * b[0]) / det, (dy * a[0] - dx * a[1]) / det; g = .75 / max(math.sqrt(abs(det)), 1.0); k = (u >= -g) & (v >= -g) & (u + v <= 1 + g); inside = (u >= 0) & (v >= 0) & (u + v <= 1); k &= inside | (tri[y0:y1 + 1, x0:x1 + 1] < 0); s = np.s_[y0:y1 + 1, x0:x1 + 1]; tri[s][k] = i; b1[s][k] = np.clip(u[k], 0, 1); b2[s][k] = np.clip(v[k], 0, 1)
    return tri, b1, b2
def at(a, t, u, v): i = t * 3; return a[i] * (1 - u - v)[:, None] + a[i + 1] * u[:, None] + a[i + 2] * v[:, None]
def spread(a, ok): i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); return a[i[0], i[1]]
def save(f, a, q=88): p = os.path.join(OUT, f"cabin_{f}.avif"); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p, quality=q, subsampling="4:4:4", speed=7); return f"{f} {os.path.getsize(p) / 1e6:.2f} MB"
def sampler(size, a):
    """Bilinear look into a picture of the atlas at places uv."""
    return lambda uv: np.stack([nd.map_coordinates(a[..., k], [uv[:, 1] * size - .5, uv[:, 0] * size - .5], order=1, mode="nearest") for k in range(a.shape[-1])], 1)


# ---------------------------------------------------------------- light
def lobes(ids, w=512, h=256):
    a = np.ones((h, w, 4), np.float32); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); az = np.degrees((x - .25) * 2 * math.pi); el = np.degrees(math.pi / 2 - (1 - y) * math.pi)
    for c, i in enumerate(ids): j, b = i % 8, i // 8; d = np.abs((az - 45 * j + 180) % 360 - 180); A = np.cos(np.pi / 2 * np.minimum(d / 45, 1)) ** 2; q0, q1 = np.clip((el + 25) / 33, 0, 1), np.clip((el - 8) / 37, 0, 1); a[..., c] = A * (np.cos(np.pi / 2 * q0) ** 2, np.where(el < 8, np.sin(np.pi / 2 * q0) ** 2, np.cos(np.pi / 2 * q1) ** 2), np.sin(np.pi / 2 * q1) ** 2)[b]
    im = bpy.data.images.new("lobes", w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(a.ravel()); im.update(); return im
def diffuse(n, c, target=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o, d = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfDiffuse")); nt.links.new(d.outputs[0], o.inputs[0]); i = None
    if c == "albedo": q = nt.nodes.new("ShaderNodeAttribute"); q.attribute_name = "albedo"; nt.links.new(q.outputs["Fac"], d.inputs[0])
    else: d.inputs[0].default_value = (c, c, c, 1)
    if target: i = nt.nodes.new("ShaderNodeTexImage"); nt.nodes.active = i
    return m, i
def mesh(n, v, m, uv=None):
    me = bpy.data.meshes.new(n); v = np.asarray(v, np.float32).reshape(-1, 3); k = len(v) // 3; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(k * 3); me.loops.foreach_set("vertex_index", np.arange(k * 3)); me.polygons.add(k); me.polygons.foreach_set("loop_start", np.arange(k) * 3); me.update(calc_edges=True)
    if uv is not None: me.uv_layers.new(name="A").uv.foreach_set("vector", (uv * [1, -1] + [0, 1]).astype(np.float32).ravel())
    ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob); me.materials.append(m); return ob
def pack_tris(f, nodes):
    meta, arr = PK.read_pack(os.path.join(WORK, f)); vb, ib, out = arr["vb"].reshape(-1, 20).view(np.uint8), arr["ib"].astype(np.uint32), []
    for n in meta["nodes"]:
        for d in n["draws"]:
            if n["name"] in nodes and d.get("lod", 0) == 0 and d["kind"] in ("opaque", "visor"): i = ib[d["first"]:d["first"] + d["count"]]; out.append(np.array(n["lo"]) + vb[i, :6].copy().view(np.uint16).reshape(-1, 3) / 65535 * np.array(n["size"]))
    return np.concatenate(out)


solid = KIND[O] == "opaque"; solid3 = np.repeat(solid, 3); D = P // 2; mir = KIND == "mirror"; lamps = (((-1.30, .05, 1.42), (0, .35, .80), .9, .55, 5.5, (.90, .96, 1)), ((1.30, -.05, 1.42), (-.1, .3, .80), .9, .55, 6.5, (.90, .96, 1)), ((.10, -1.50, 1.36), (-.05, .5, .80), 1.0, .45, 5.0, (.95, .97, 1)), ((0, 1.05, 1.72), (0, .20, .80), 1.3, .5, 4.5, (.92, .97, 1)))
if opt["light"]:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    lum = {m: float(np.clip(np.dot(np.array(IP.MAT[m][0]) ** 2.2, (.2126, .7152, .0722)), .015, .8)) for m in ML}; G, timg = diffuse("CABIN", "albedo", True); k = solid3 | np.repeat(KIND[O] == "mirror", 3); bake = mesh("BAKE", V[k], G, UV[k]); bake.shadow_terminator_geometry_offset, bake.shadow_terminator_shading_offset = .12, .10; bake.data.polygons.foreach_set("use_smooth", np.ones(int(k.sum()) // 3, bool)); bake.data.normals_split_custom_set(Ng[k].tolist()); al = bake.data.attributes.new("albedo", "FLOAT", "FACE"); al.data.foreach_set("value", np.array([lum[m] for m in MATS], np.float32)[O[k[::3]]])
    dark, _ = diffuse("PEOPLE", .10); mesh("DRIVER", pack_tris("driver.raw.pack", ("body", "cloth", "hands", "head")), dark); mesh("MATE", pack_tris("mate.raw.pack", ("mate",)), dark); mesh("WHEEL", pack_tris("wheel80.raw.pack", ("hands",)), dark); body, _ = diffuse("BONNET", .45); q = np.array([(-.80, .80, .845), (.80, .80, .845), (.80, 1.95, .70), (-.80, .80, .845), (.80, 1.95, .70), (-.80, 1.95, .70)]); mesh("BONNET_", q, body); mesh("HIDDEN", HIDDEN, dark)
    outer, _ = diffuse("OUTER", .30); bx = lambda lo, hi: np.array([[lo[0] if i & 1 else hi[0], lo[1] if i & 2 else hi[1], lo[2] if i & 4 else hi[2]] for i in range(8)])[[0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6]]
    for lo, hi in (((-.80, -2.0, .10), (.80, 2.0, .19)), ((-.60, -1.40, 1.490), (.60, .16, 1.500)), ((-.80, .87, .19), (.80, 1.95, .60)), ((-.80, -2.0, .19), (.80, -1.70, .86))): mesh("SHELL", bx(lo, hi), outer)
    pane = bpy.data.materials.new("PANE"); pane.use_nodes = True; nt = pane.node_tree; nt.nodes.clear(); a, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent"); b.inputs[0].default_value = (PANE,) * 3 + (1,); nt.links.new(b.outputs[0], a.inputs[0]); [mesh("PANE_" + k, np.concatenate([[W[k][0], W[k][i], W[k][i + 1]] for i in range(1, len(W[k]) - 1)]), pane) for k in ("door_l", "door_r", "back_l", "back_r", "rear")]
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 5; sc.cycles.transparent_max_bounces = 8; sc.render.bake.margin = 0; w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); a, bg, e = (nt.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexEnvironment")); nt.links.new(e.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], a.inputs[0]); w.light_settings.distance = .06
    def run(size, spp, what, kind="DIFFUSE"):
        sc.cycles.samples = spp; im = bpy.data.images.new("bake", size, size, float_buffer=True, alpha=True, is_data=True); im.generated_color = (0, 0, 0, 0); timg.image = im; bpy.ops.object.select_all(action="DESELECT"); bake.select_set(True); bpy.context.view_layer.objects.active = bake; bpy.ops.object.bake(type=kind, pass_filter=what, margin=0, use_clear=True); q = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(q); timg.image = None; bpy.data.images.remove(im); return q.reshape(size, size, 4)[::-1].copy()
    GEO = {}
    for z in {P, D}: tr, u, v = cover(z); on = (tr >= 0); on &= (KIND[O] != "glass")[np.maximum(tr, 0)] & (KIND[O] != "screen")[np.maximum(tr, 0)]; pm, nm = np.full((z, z, 3), 99, np.float32), np.zeros((z, z, 3), np.float32); pm[on], nm[on] = at(V, tr[on], u[on], v[on]), at(Ng, tr[on], u[on], v[on]); GEO[z] = (on, pm, nm)
    def quiet(a, good, z, r0=4, wide=.006):
        """Mean over neighbours on the same surface."""
        _, pm, nm = GEO[z]
        for r in range(r0):
            s = 1 << r; acc, ws = a.copy(), np.ones((z, z, 1), np.float32)
            def one(o): dy, dx = o; sh = lambda x: np.roll(x, (dy * s, dx * s), (0, 1)); q = sh(pm) - pm; k = (np.exp(-(q * q).sum(-1) / (2 * (wide * s) ** 2)) * np.clip((sh(nm) * nm).sum(-1), 0, 1) ** 16 * (good & sh(good)))[..., None].astype(np.float32); return sh(a) * k, k
            with ThreadPoolExecutor(4) as ex:
                for x, k in ex.map(one, ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1))): acc += x; ws += k
            a = acc / ws
        return a
    def filled(a, good): return spread(a, good)
    grow = lambda a, z: np.stack([nd.zoom(a[..., c], z / a.shape[0], order=1, grid_mode=True, mode="nearest") for c in range(3)], -1); Z = {}
    im = lobes([0, 1, 2]); e.image = im; q = run(D, 48, set(), "AO"); good = GEO[D][0] & (q[..., 3] > 0); Z["ao"] = filled(quiet(q[..., :3], good, D, 2)[..., :1], good)[..., 0].astype(np.float16); bpy.data.images.remove(im); log("shade of corners"); prt, ind = [], []
    for k in range(8):
        im = lobes([k * 3 + c for c in range(3)]); e.image = im; on = GEO[P][0]; q = run(P, opt["spp"], {"DIRECT"}); good = on & (q[..., 3] > 0); d = quiet(q[..., :3], good, P, 3, .004); q = run(D, opt["spp"], {"INDIRECT"}); g2 = GEO[D][0] & (q[..., 3] > 0); i = filled(quiet(q[..., :3], g2, D, 4, .010), g2); prt.append(np.maximum(filled(d, good) + grow(i, P), 0).astype(np.float16)); ind.append(i.reshape(512, D // 512, 512, D // 512, 3).mean((1, 3)).astype(np.float16)); bpy.data.images.remove(im); log("lobes", k, "direct", d[good].mean(0).round(4), "bounced", i.mean((0, 1)).round(4))
    e.image = None; nt.links.remove(bg.inputs[0].links[0]); bg.inputs[0].default_value = (0, 0, 0, 1)
    for loc, to, sx, sy, power, col in lamps: l = bpy.data.lights.new("L", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = sx, sy; l.color = col; l.energy = power; o = bpy.data.objects.new("L", l); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(loc) @ (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    q = run(D, opt["spp"] * 2, {"DIRECT", "INDIRECT"}); good = GEO[D][0] & (q[..., 3] > 0); Z["fill"] = filled(quiet(q[..., :3], good, D, 4, .010), good).astype(np.float16); Z["prt"], Z["ind"] = np.concatenate(prt, -1), np.concatenate(ind, -1); np.savez(LIGHT, **Z); log("lamps", Z["fill"].mean((0, 1)))
Z = dict(np.load(LIGHT))
AMBIENT = opt["ambient"] / 100; Z["fill"] = Z["fill"].astype(np.float32) + AMBIENT * np.clip(Z["ao"].astype(np.float32), 0, 1)[..., None] ** 1.3 * np.array([.94, .98, 1.0], np.float32)       # what the panes scatter into every corner of a real car: no lobe and no lamp above carries it, without it the lower half goes black

# ---------------------------------------------------------------- pictures
def peak(a, q=99.95): return np.maximum(np.percentile(a.reshape(-1, a.shape[-1])[::7].astype(np.float32), q, axis=0) * 1.02, 1e-5)
scales = dict(prtScale=[round(float(x), 6) for x in peak(Z["prt"])], indScale=[round(float(x), 6) for x in peak(Z["ind"])], fillScale=round(float(peak(Z["fill"]).max()), 6)); jobs = []; ex = ThreadPoolExecutor(4)
for k in range(8): s = np.s_[..., k * 3:k * 3 + 3]; jobs += [ex.submit(lambda s=s, k=k: save(f"prt{k}", np.sqrt(np.clip(Z["prt"][s].astype(np.float32) / np.array(scales["prtScale"][s[1]], np.float32), 0, 1)), 85)), ex.submit(lambda s=s, k=k: save(f"ind{k}", np.sqrt(np.clip(Z["ind"][s].astype(np.float32) / np.array(scales["indScale"][s[1]], np.float32), 0, 1)), 85))]
jobs.append(ex.submit(lambda: save("fill", np.sqrt(np.clip(Z["fill"].astype(np.float32) / scales["fillScale"], 0, 1)), 85))); log("sum of the lobes", np.percentile(Z["prt"].astype(np.float32).sum(-1), [5, 50, 95]).round(3)); print(" ", ", ".join(j.result() for j in jobs))
tri, b1, b2 = cover(S); ok = tri >= 0; log("texels", round(float(ok.mean()), 3)); t, u, v = tri[ok], b1[ok], b2[ok]; pos, nrm = at(V, t, u, v).astype(np.float32), at(Ng, t, u, v).astype(np.float32); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9; z = Z["ao"].astype(np.float32)[..., None]; ao = sampler(z.shape[0], z)(np.stack([(np.nonzero(ok)[1] + .5) / S, (np.nonzero(ok)[0] + .5) / S], 1))[:, 0]
base, orm, slope, cav = IP.paint(I, pos, nrm, (MI[O[t]], ML), (O[t], NAMES), ao); log("painted")
TX = at(TT, t, u, v).astype(np.float32); TX -= nrm * (TX * nrm).sum(1, keepdims=True); TX /= np.linalg.norm(TX, axis=1, keepdims=True) + 1e-9; BX = np.cross(nrm, TX) * HH[t * 3][:, None]; bent = nrm - (slope - nrm * (slope * nrm).sum(1, keepdims=True)); bent /= np.linalg.norm(bent, axis=1, keepdims=True); nm = np.stack([(bent * TX).sum(1) * .5 + 128 / 255, (bent * BX).sum(1) * .5 + 128 / 255, cav], 1); i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
def picture(a, f, q):
    im = np.zeros((S, S, 3), np.uint8); im[ok] = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); im = im[i[0], i[1]]; p = os.path.join(OUT, f"cabin_{f}.avif"); Image.fromarray(im).save(p, quality=q, subsampling="4:4:4", speed=7); return f"{f} {os.path.getsize(p) / 1e6:.2f} MB", im
R = [ex.submit(picture, *a) for a in ((base, "base", 86), (orm, "orm", 80), (nm, "nrm", 84))]; print(" ", ", ".join(r.result()[0] for r in R)); basepic = R[0].result()[1]; log("pictures")

# ---------------------------------------------------------------- picture of the cabin for reflections (docs/ASSETS.md, pano.pack)
POS, PW, PH, Q = (0.0, .25, 1.05), 256, 128, 3; F = np.nonzero(solid & np.isin(NODE[O], ("body",)))[0]; tree = BVHTree.FromPolygons(V.reshape(-1, 3, 3)[F].reshape(-1, 3).tolist(), np.arange(len(F) * 3).reshape(-1, 3).tolist(), all_triangles=True); X, Y = np.meshgrid((np.arange(PW * Q) + .5) / (PW * Q), (np.arange(PH * Q) + .5) / (PH * Q)); az, el = (X - .5) * 2 * np.pi, (.5 - Y) * np.pi; dirs = np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1).reshape(-1, 3); hit = [tree.ray_cast(POS, d) for d in dirs.tolist()]; f = np.array([-1 if h[2] is None else h[2] for h in hit]); g = f >= 0; pt = np.array([h[0] if h[0] is not None else (0, 0, 0) for h in hit])
q = V.reshape(-1, 3, 3)[F[f[g]]]; e1, e2, r = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], pt[g] - q[:, 0]; d11, d12, d22, r1, r2 = ((x * y).sum(1) for x, y in ((e1, e1), (e1, e2), (e2, e2), (r, e1), (r, e2))); de = d11 * d22 - d12 * d12 + 1e-20; uu, vv = (d22 * r1 - d12 * r2) / de, (d11 * r2 - d12 * r1) / de; uvh = at(UV, F[f[g]], uu, vv); L = np.zeros((len(f), 24), np.float32); L[g] = sampler(P, Z["prt"].astype(np.float32))(uvh); C = np.zeros((len(f), 3), np.float32); C[g] = (basepic[np.clip((uvh[:, 1] * S).astype(int), 0, S - 1), np.clip((uvh[:, 0] * S).astype(int), 0, S - 1)] / 255.) ** 2.2
small = lambda a: a.reshape(PH, Q, PW, Q, -1).sum((1, 3)); n = small(g.astype(np.float32)); full = n[..., 0] > Q * Q / 2; L, C = small(L) / np.maximum(n, 1), small(C) / np.maximum(n, 1)
def wrap(a): j = nd.distance_transform_edt(~np.concatenate([full] * 3, 1), return_distances=False, return_indices=True); return np.concatenate([a] * 3, 1)[j[0], j[1]][:, PW:2 * PW]
L, C = wrap(L), wrap(C); s = np.maximum(np.quantile(L.reshape(-1, 24), .9995, axis=0), 1e-6); ar = dict(lobes=np.ascontiguousarray(np.round(np.sqrt(np.clip(L / s, 0, 1)) * 255).astype(np.uint8).transpose(2, 0, 1)), mask=np.round((1 - n[..., 0] / (Q * Q)) * 255).astype(np.uint8), tint=np.round(np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); PK.write_pack(os.path.join(OUT, "pano.pack"), dict(pos=list(POS), scale=[round(float(x), 7) for x in s], note="as car/pano.pack, for the cabin of this car"), ar, {}, gz=True); log("reflections, open", round(float(1 - n.mean() / (Q * Q)), 3))

# ---------------------------------------------------------------- the pack
dials = [i for i, n in enumerate(NAMES) if n == "DIAL"]
for i, (M, r, (cx, cy), cr) in zip(dials, I.DIALS): k = np.repeat(O == i, 3); q = (np.c_[V[k], np.ones(int(k.sum()))] @ np.array(M.inverted()).T)[:, :2]; UV[k] = np.c_[(cx + q[:, 0] / r * cr) / 1024, (cy - q[:, 1] / r * cr) / 518]
vbs, ib, out, nv, first = [], [], [], 0, 0; KINDS = KIND
for n in ("body", "shifter", "handbrake"):
    own = NODE[O] == n; draws = []; lo, hi = V.reshape(-1, 3, 3)[own].min((0, 1)), V.reshape(-1, 3, 3)[own].max((0, 1)); size = np.maximum(hi - lo, 1e-4)
    for kind in ("opaque", "mirror", "screen", "glass"):
        j = np.nonzero(own & (KINDS[O] == kind))[0]
        if not len(j): continue
        i = (j[:, None] * 3 + np.arange(3)).ravel(); vb = np.zeros((len(i), 20), np.uint8); vb[:, :6] = np.round((V[i] - lo) / size * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6); vb[:, 8:12] = np.round(PK.oct_encode(Ng[i]) * 32767).astype(np.int16).view(np.uint8).reshape(-1, 4); vb[:, 12:14] = np.round(PK.oct_encode(TT[i]) * 127).astype(np.int8).view(np.uint8).reshape(-1, 2); vb[:, 14] = (HH[i] * 127).astype(np.int8).view(np.uint8); vb[:, 16:] = np.round(np.clip(UV[i], 0, 1) * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 4)
        w, inv = np.unique(vb, axis=0, return_inverse=True); vbs.append(w); ib.append(inv.ravel().astype(np.uint32) + nv); nv += len(w); d = dict(kind=kind, first=first, count=len(i), hero=1, lod=0, name=f"{n}_{kind}"); first += len(i); draws.append(d)
        if kind == "glass": d["tint"] = [.9, .92, .9]
    f = lambda q: [round(float(x), 6) for x in q]; out.append(dict(name=n, parent=None, draws=draws, lo=f(lo), size=f(size), pivot=list(I.PIVOTS.get(n, (0, 0, 0))), axes=[[1, 0, 0], [0, 1, 0], [0, 0, 1]]))
PK.write_pack(os.path.join(OUT, "cabin.raw.pack"), dict(set="cabin", car=name, nodes=out, atlas=S, emitScale=0, note="Made by pipeline/cars80/inside.py.", **scales), dict(vb=np.concatenate(vbs), ib=np.concatenate(ib)), dict(vb="vertex", ib="index")); log("pack", nv, "vertices", first // 3, "triangles")
