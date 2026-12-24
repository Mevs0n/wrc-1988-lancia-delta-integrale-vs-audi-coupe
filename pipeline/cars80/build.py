"""Finished files of a 1980s car: real.py, field.py or drawn.py -> atlas, paint, light of the 24 lobes -> public/assets/car/<name>/exterior*.
    python pipeline/cars80/build.py delta out/folder size=4096 prt=1024 spp=96        # Python with bpy, numpy, scipy, Pillow; about three minutes on four cores
then node pipeline/lib/squeeze.mjs out/folder/exterior.raw.pack out/folder/exterior.pack. Formats: docs/ASSETS.md; the light is baked as in pipeline/car/out_light.py."""
import sys, os, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import bpy, numpy as np
from scipy import ndimage as nd
from PIL import Image
import pack as PK, shape, real, field, drawn, paint, emblems

name, OUT = sys.argv[1:3]; opt = dict(size=4096, prt=1024, spp=96, light=1); opt.update((k, int(v)) for k, v in (a.split("=") for a in sys.argv[3:])); S, P = opt["size"], opt["prt"]; os.makedirs(OUT, exist_ok=True); t0 = time.time()
def log(*a): print(f"[{time.time() - t0:6.1f}]", *a, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; car, par = {**real.CARS, **field.CARS, **drawn.CARS}[name](); emblems.put(car, name); shape.night_lamps(car)
# ---------------------------------------------------------------- one mesh, one atlas
objs = car.parts
for ob in objs:
    if ob.get("exact"): ob.data.uv_layers.new(name="A"); ob.data.update(); continue                          # skin.py: triangles with exact normals of their own
    me = ob.data; ob.modifiers.new("t", "TRIANGULATE").min_vertices = 5; shape.apply(ob); me = ob.data
    for q in me.polygons: q.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(ob["smooth"]))
    if ob["mat"] == "paint": shape.soft_normals(me)
    me.uv_layers.new(name="A") if not me.uv_layers else None; ob.data.update()
sizes = {"bulb": .5, "reflector": .8, "lamp_glass": .8, "tyre": .55, "under": .2, "black": .45, "steel": .4, "caliper": .4, "flap": .5, "cage": .55, "rubber": .5, "chrome": .7, "emblem": 4, "glass": .6}
bpy.ops.object.select_all(action="DESELECT")
for ob in objs: ob.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, area_weight=.3, scale_to_bounds=False, correct_aspect=False); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
for ob in objs:
    k = sizes.get(ob["mat"], 1.0); u = np.zeros(len(ob.data.loops) * 2, np.float32); ob.data.uv_layers[0].uv.foreach_get("vector", u); ob.data.uv_layers[0].uv.foreach_set("vector", u * k)
# needles: a triangle without width is an island of its own and the averaging blows it up sixty times, then there is no room for the rest (Golf: a fifth of the texels)
flat = []
for ob in objs:
    me = ob.data; u = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get("vector", u); u = u.reshape(-1, 2); k = sizes.get(ob["mat"], 1.0)
    for p in me.polygons: l = list(p.loop_indices); b = np.array([me.vertices[me.loops[i].vertex_index].co for i in l]); flat.append((ob, u, l, np.ptp(u[l], axis=0).max() / max(np.ptp(b, axis=0).max(), 1e-6) / k))
usual = np.median([q[3] for q in flat])
for ob, u, l, much in flat:
    if much > 4 * usual: m = u[l].mean(0); u[l] = m + (u[l] - m) * usual / much; ob.data.uv_layers[0].uv.foreach_set("vector", u.ravel()); print("needle in", ob.name)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0012, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); log("atlas")
def inset(ob, pad=.0007):
    """Dark parts keep off the edge of their place in the atlas: on the small mip levels the white of the paint beside them ran in and drew a dotted line along the bars of the cage."""
    me = ob.data; n = len(me.loops); u = np.zeros(n * 2, np.float32); me.uv_layers[0].uv.foreach_get("vector", u); u = u.reshape(-1, 2); vi = np.zeros(n, np.int32); me.loops.foreach_get("vertex_index", vi); _, at = np.unique(np.c_[vi, np.round(u * 65536)].astype(np.int64), axis=0, return_inverse=True); at = at.ravel(); root = np.arange(at.max() + 1); F = np.array([(at[p.loop_start], at[l]) for p in me.polygons for l in p.loop_indices])
    while True:
        low = np.minimum(root[F[:, 0]], root[F[:, 1]]); new = root.copy(); np.minimum.at(new, F[:, 0], low); np.minimum.at(new, F[:, 1], low); new = new[new]
        if (new == root).all(): break
        root = new
    _, k = np.unique(root[at], return_inverse=True); k = k.ravel(); lo, hi = np.full((k.max() + 1, 2), 9.), np.full((k.max() + 1, 2), -9.); np.minimum.at(lo, k, u); np.maximum.at(hi, k, u); m, w = (lo + hi) / 2, np.maximum(hi - lo, 1e-9); u = m[k] + (u - m[k]) * (np.maximum(w - 2 * pad, np.minimum(w, 2 * pad)) / w)[k]; me.uv_layers[0].uv.foreach_set("vector", u.astype(np.float32).ravel())


for ob in objs:
    if ob["mat"] in ("cage", "black", "trim", "rubber", "steel", "under"): inset(ob)


def triangles(obs):
    V, N, UV, O = [], [], [], []
    for i, me in obs:
        me.calc_loop_triangles(); n = len(me.loop_triangles); lt = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get("loops", lt); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get("vector", uv)
        V.append(co.reshape(-1, 3)[vi][lt]); N.append(cn.reshape(-1, 3)[lt]); UV.append(uv.reshape(-1, 2)[lt]); O.append(np.full(n, i))
    V, N, UV, O = (np.concatenate(a) for a in (V, N, UV, O)); UV[:, 1] = 1 - UV[:, 1]; return V, N, UV, O


V, N, UV, O = triangles((i, ob.data) for i, ob in enumerate(objs)); INFO = [dict(name=o.name.split(".")[0], kind=o["kind"], hero=o["hero"], light=o["light"]) for o in objs]; mats = np.array([o["mat"] for o in objs]); nodes = np.array([o["node"] for o in objs]); log(len(O), "triangles")
# far level of the large models: the same surfaces with fewer triangles, small things left out
FAR = None
if par.get("far"):
    far = []; share = par["far"] / len(O)
    for i, ob in enumerate(objs):
        n = int((O == i).sum()); size = max(ob.dimensions)
        if size < .05 and ob["kind"] == "opaque": continue
        q = ob.copy(); q.data = ob.data.copy(); q.modifiers.clear(); sc.collection.objects.link(q)
        if n > 60: m = q.modifiers.new("d", "DECIMATE"); m.ratio = min(1, max(share * (1.25 if ob["mat"] == "paint" else .8), 40 / n)); shape.apply(q); q.data.set_sharp_from_angle(angle=math.radians(ob["smooth"] + 8))
        far.append((i, q.data)); bpy.data.objects.remove(q)
    FAR = triangles(far); log(len(FAR[3]), "triangles far away")


# ---------------------------------------------------------------- which triangle lies on which texel
def cover(size):
    tri, b1, b2 = np.full((size, size), -1, np.int32), np.zeros((size, size), np.float32), np.zeros((size, size), np.float32); Q = UV.reshape(-1, 3, 2) * size - .5
    for i, q in enumerate(Q):
        x0, y0 = np.maximum(np.floor(q.min(0) - .5), 0).astype(int); x1, y1 = np.minimum(np.ceil(q.max(0) + .5), size - 1).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b = q[1] - q[0], q[2] - q[0]; det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-9: continue
        dx, dy = X - q[0, 0], Y - q[0, 1]; u, v = (dx * b[1] - dy * b[0]) / det, (dy * a[0] - dx * a[1]) / det; g = .75 / max(math.sqrt(abs(det)), 1.0); k = (u >= -g) & (v >= -g) & (u + v <= 1 + g); inside = (u >= 0) & (v >= 0) & (u + v <= 1); k &= inside | (tri[y0:y1 + 1, x0:x1 + 1] < 0); s = np.s_[y0:y1 + 1, x0:x1 + 1]; tri[s][k] = i; b1[s][k] = np.clip(u[k], 0, 1); b2[s][k] = np.clip(v[k], 0, 1)
    return tri, b1, b2


def at(a, t, u, v): i = t * 3; return a[i] * (1 - u - v)[:, None] + a[i + 1] * u[:, None] + a[i + 2] * v[:, None]
def spread(a, ok):
    i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); return a[i[0], i[1]]
def save(f, a, q=88): p = os.path.join(OUT, f"exterior_{f}.avif"); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p, quality=q, subsampling="4:4:4", speed=7); log(f, round(os.path.getsize(p) / 1e6, 2), "MB")


tri, b1, b2 = cover(S); ok = tri >= 0; log("texels", round(float(ok.mean()), 3)); t, u, v = tri[ok], b1[ok], b2[ok]; pos, nrm = at(V, t, u, v), at(N, t, u, v)
e = V.reshape(-1, 3, 3); long = np.linalg.norm(e - np.roll(e, 1, 1), axis=2).max(1); par["needles"] = ((np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) < .003 * long) & (long > .008))[t]
par["sheets"] = [i for i, o in enumerate(objs) if o["name0"] in ("DOORPLATE", "POPUP")]; par["spoilers"] = [i for i, o in enumerate(objs) if o["name0"].startswith("SPOILER")]; par["mirrors"] = [i for i, o in enumerate(objs) if o["name0"] == "MIRROR"]; par["lamps"] = {i for i, o in enumerate(objs) if o["kind"] == "lamp"}; par["badges"] = {i: o["badge"] for i, o in enumerate(objs) if o.get("badge")}; base, orm, emit, cav, tilt = paint.paint(name, par, pos, nrm, mats[O[t]], O[t], np.where(nodes == "popup", "body", nodes)[O[t]], np.array([o["light"] for o in objs]))
for f, a, z in (("base", base, None), ("orm", orm, None), ("nrm", np.concatenate([tilt, cav[:, None]], 1), None)): im = np.zeros((S, S, 3), np.float32); im[ok] = a; save(f, spread(im, ok))
im = np.zeros((S, S, 3), np.float32); im[ok] = emit; save("emit", im.reshape(S // 2, 2, S // 2, 2, 3).mean((1, 3))); del im

# ---------------------------------------------------------------- the start number: which way the door and the roof lie in the atlas, so that the game can write there
START = paint.numbers(name); SHEET = np.array([o["name0"] == "DOORPLATE" for o in objs])[O[t]]; uvt = np.argwhere(ok)[:, ::-1] + .5                                             # texels (x, y) of `pos`
for q in START["places"]:
    side, a, b, h = q; top = side == "roof"; A, B = (pos[:, 0], pos[:, 1]) if top else (pos[:, 1], pos[:, 2]); k = (np.abs(A - a) < h * .9) & (np.abs(B - b) < h * .55) & (nodes[O[t]] == "body") & (mats[O[t]] == "paint") & (~SHEET if top or not SHEET.any() else SHEET) & (nrm[:, 2] > .8 if top else (nrm[:, 0] > .7) & (pos[:, 0] > .7) if side == "right" else (nrm[:, 0] < -.7) & (pos[:, 0] < -.7))
    if top: k &= pos[:, 2] > par.get("roof", 1.4)
    M, *_ = np.linalg.lstsq(np.c_[A[k], B[k], np.ones(int(k.sum()))], uvt[k], rcond=None); bad = np.abs(np.c_[A[k], B[k], np.ones(int(k.sum()))] @ M - uvt[k]).max(); log("number", side, int(k.sum()), "texels, off by", round(float(bad), 2)); assert bad < 6, "the place of the number lies in several pieces of the atlas"
    q[1:] = [dict(at=[a, b], height=h, map=[[round(float(x), 7) for x in r] for r in M / S])]                # map: rows for the first axis, the second one and 1 -> u, v


# ---------------------------------------------------------------- light
def lobes(ids, w=512, h=256):
    a = np.ones((h, w, 4), np.float32); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); az = np.degrees((x - .25) * 2 * math.pi); el = np.degrees(math.pi / 2 - (1 - y) * math.pi)
    for c, i in enumerate(ids): j, b = i % 8, i // 8; d = np.abs((az - 45 * j + 180) % 360 - 180); A = np.cos(np.pi / 2 * np.minimum(d / 45, 1)) ** 2; q0, q1 = np.clip((el + 25) / 33, 0, 1), np.clip((el - 8) / 37, 0, 1); a[..., c] = A * (np.cos(np.pi / 2 * q0) ** 2, np.where(el < 8, np.sin(np.pi / 2 * q0) ** 2, np.cos(np.pi / 2 * q1) ** 2), np.sin(np.pi / 2 * q1) ** 2)[b]
    im = bpy.data.images.new("lobes", w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(a.ravel()); im.update(); return im


def grey(n, g): m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o, d, i = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfDiffuse", "TexImage")); d.inputs[0].default_value = (g, g, g, 1); nt.links.new(d.outputs[0], o.inputs[0]); nt.nodes.active = i; return m, i


def obj(n, v, uv=None, m=None):
    me = bpy.data.meshes.new(n); me.from_pydata([], [], []); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); k = len(v) // 3; me.loops.add(k * 3); me.loops.foreach_set("vertex_index", np.arange(k * 3)); me.polygons.add(k); me.polygons.foreach_set("loop_start", np.arange(k) * 3); me.update(calc_edges=True)
    if uv is not None: me.uv_layers.new(name="A").uv.foreach_set("vector", (uv * [1, -1] + [0, 1]).astype(np.float32).ravel())
    ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob); me.materials.append(m); return ob


scales = {}; LIGHT = os.path.join(OUT, "light.json")
if opt["light"] == 0 and os.path.exists(LIGHT): scales = json.load(open(LIGHT))                             # paint again, keep the light
if opt["light"]:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = opt["spp"]; sc.cycles.max_bounces = 4; sc.cycles.use_denoising = False; sc.render.bake.margin = 0; glass = np.isin(mats, ("glass", "lamp_glass"))[O]; G, timg = grey("CAR", .35); pane = np.repeat(glass, 3); high = V + (nodes == "popup")[O].repeat(3)[:, None] * [0, 0, .6]; bake = obj("BAKE", high[~pane], UV[~pane], G); bake.data.polygons.foreach_set("use_smooth", np.ones(int((~glass).sum()), bool)); bake.data.normals_split_custom_set(N[~pane].tolist())
    D, _ = grey("DARK", .06); floor, fimg = grey("FLOOR", .12); box = lambda lo, hi: np.array([[lo[0] if i & 1 else hi[0], lo[1] if i & 2 else hi[1], lo[2] if i & 4 else hi[2]] for i in range(8)])[[0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6]]
    obj("INNER", box((-.6, -1.3, .3), (.6, .3, 1.25)) if not par.get("whole") else box((-.48, -1.0, .3), (.48, .2, 1.05)), None, D); g = np.array([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, -60, 0), (60, 60, 0), (-60, 60, 0)], float); ground = obj("GROUND", g, None, floor)
    back = np.repeat(np.char.startswith(nodes, "wheel_f")[O], 3); obj("REAR", V[back] - [0, 2.46, 0], None, D); w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); a, b, e = (nt.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexEnvironment")); nt.links.new(e.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], a.inputs[0])
    def run(ob, node, size):
        im = bpy.data.images.new("bake", size, size, float_buffer=True, alpha=True, is_data=True); im.generated_color = (0, 0, 0, 0); node.image = im; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True); q = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(q); node.image = None; bpy.data.images.remove(im); return q.reshape(size, size, 4)[::-1]
    tr, u, v = cover(P); on = (tr >= 0) & ~glass[np.maximum(tr, 0)]; pm, nm = np.full((P, P, 3), 99, np.float32), np.zeros((P, P, 3), np.float32); pm[on], nm[on] = at(V, tr[on], u[on], v[on]), at(N, tr[on], u[on], v[on])
    def quiet(a, good):
        for r in range(3):
            s = 1 << r; acc, ws = a.copy(), np.ones((P, P, 1), np.float32)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)): sh = lambda x: np.roll(x, (dy * s, dx * s), (0, 1)); q = sh(pm) - pm; k = (np.exp(-(q * q).sum(-1) / (2 * (.006 * s) ** 2)) * np.clip((sh(nm) * nm).sum(-1), 0, 1) ** 16 * (good & sh(good)))[..., None].astype(np.float32); acc += sh(a) * k; ws += k
            a = acc / ws
        return a
    scale = []; total = 0
    for k in range(8):
        im = lobes([k * 3 + c for c in range(3)]); e.image = im; q = run(bake, timg, P); good = on & (q[..., 3] > 0) & (q[..., :3].sum(-1) > 0); a = quiet(q[..., :3], good); s = np.maximum(np.percentile(a[good], 99.9, axis=0) * 1.02, 1e-4); scale += [round(float(x), 5) for x in s]; total = total + a.sum(-1)
        # panes take the light of an open side: mean of the paint that looks the same way
        pn = tr >= 0; pn &= glass[np.maximum(tr, 0)]
        if pn.any():
            gn = at(N, tr[pn], u[pn], v[pn]); src = nm[good][::37]; val = a[good][::37]; hi = pm[good][::37][:, 2] > .8; src, val = src[hi], val[hi]
            for o_ in np.unique(O[tr[pn]]): j = O[tr[pn]] == o_; d = src @ gn[j].mean(0); m = val[d > np.quantile(d, .97)].mean(0); yx = np.argwhere(pn)[j]; a[yx[:, 0], yx[:, 1]] = m
        save(f"prt{k}", np.sqrt(np.clip(spread(a, good | pn) / s, 0, 1)), 85); bpy.data.images.remove(im)
    scales["prtScale"] = scale; json.dump(scales, open(LIGHT, "w")); log("sum of the lobes (1 = open sky and grey ground)", np.percentile(total[on], [5, 50, 95]).round(3)); GB = (-2.25, 2.25, -3.35, 3.35); e.image = None; b.inputs[0].default_value = (1, 1, 1, 1); nt.links.remove(b.inputs[0].links[0]) if b.inputs[0].links else None
    x0, x1, y0, y1 = GB; bpy.data.objects.remove(ground); g = obj("SPOT", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y0, 0), (x1, y1, 0), (x0, y1, 0)], np.array([(0, 1), (1, 1), (1, 0), (0, 1), (1, 0), (0, 0)], float), floor); q = nd.gaussian_filter(run(g, fimg, 512)[..., 0], 1.5); q = np.clip(q / np.concatenate([q[0], q[-1]]).mean(), 0, 1); Image.fromarray(np.round(q * 255).astype(np.uint8)).convert("RGB").save(os.path.join(OUT, "ground_ao.avif"), quality=90)

# ---------------------------------------------------------------- the pack
near = len(O); V, N, UV, O = (np.concatenate(a) for a in zip((V, N, UV, O), FAR)) if FAR else (V, N, UV, O); away = np.arange(len(O)) >= near
Ng = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20); a, b, c = V[::3], V[1::3], V[2::3]; du, dv = UV[1::3] - UV[::3], UV[2::3] - UV[::3]; det = du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0]; sg = np.sign(det)[:, None]; T = ((b - a) * dv[:, 1:2] - (c - a) * du[:, 1:2]) * sg; B = ((c - a) * du[:, :1] - (b - a) * dv[:, :1]) * sg; T, B = np.repeat(T, 3, 0), np.repeat(B, 3, 0); T -= Ng * (T * Ng).sum(1, keepdims=True); l = np.linalg.norm(T, axis=1, keepdims=True); alt = np.cross(Ng, np.where(np.abs(Ng[:, 2:]) < .9, (0, 0, 1), (1, 0, 0))); T = np.where(l > 1e-12, T / np.maximum(l, 1e-20), alt / np.linalg.norm(alt, axis=1, keepdims=True)); H = np.where((np.cross(Ng, T) * B).sum(1) >= 0, 127, -127).astype(np.int8)
ARMS = {}; order = ["body", "popup"] + [f"{q}_{c}" for q in ("wheel", "hub", "flap") for c in ("fl", "fr", "rl", "rr")]; rank = dict(opaque=0, mirror=1, lamp=2, glass=3); vbs, ib, out, nv = [], [], [], 0; STR = dict(aux=1085, brake=1.9381, head=707.5, indicator=146.375, rear=.6445, reverse=49.9781); tn = nodes[O]; first = 0
low = {"wheel": .325, "hub": .325}
for n in order:
    k = np.nonzero(tn == n)[0]
    if not len(k): continue
    keys = np.array([f"{rank[INFO[i]['kind']]}|{1 - INFO[i]['hero']}|{INFO[i]['light']}|{INFO[i]['name'] if INFO[i]['kind'] in ('glass', 'mirror') else ''}" for i in range(len(INFO))])[O[k]]; draws = []; dist = away[k]
    if n == "body":                                                                                         # what the driver sees of the paint: bonnet and front wings
        m = V.reshape(-1, 3, 3)[k]; up = (np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0])[:, 2] > 0) & (m[:, :, 2].min(1) > .55) & (m[:, :, 1].max(1) > .45); keys = np.array([("0|0||" if h and s.startswith("0|1") else s) for s, h in zip(keys, up & ~dist & ~np.isin(np.array([o['name'] for o in INFO])[O[k]], ('INSIDE', 'WIPER', 'STRIP')))])
    lo, hi = V.reshape(-1, 3, 3)[k].min((0, 1)), V.reshape(-1, 3, 3)[k].max((0, 1)); size = np.maximum(hi - lo, 1e-4)
    for s, a in sorted(set(zip(keys.tolist(), dist.tolist())), key=lambda q: q[::-1]):
        r, h, light, nm_ = s.split("|"); j = k[(keys == s) & (dist == a)]; i = (j[:, None] * 3 + np.arange(3)).ravel(); kind = list(rank)[int(r)]; vb = np.zeros((len(i), 20), np.uint8); vb[:, :6] = np.round((V[i] - lo) / size * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6); vb[:, 8:12] = np.round(PK.oct_encode(Ng[i]) * 32767).astype(np.int16).view(np.uint8).reshape(-1, 4); vb[:, 12:14] = np.round(PK.oct_encode(T[i]) * 127).astype(np.int8).view(np.uint8).reshape(-1, 2); vb[:, 14] = H[i].view(np.uint8); vb[:, 16:] = np.round(np.clip(UV[i], 0, 1) * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 4)
        w, inv = np.unique(vb, axis=0, return_inverse=True); vbs.append(w); ib.append(inv.ravel().astype(np.uint32) + nv); nv += len(w); d = dict(kind=kind, first=first, count=len(i), hero=1 - int(h), lod=0, name=nm_.lower() or (light or n) + ("" if h == "0" or light else "_rest"))
        if light: d.update(light=light, strength=STR[light])
        if kind == "glass": d["tint"] = [.86, .93, .9]
        first += len(i); f_ = dict(d, lod=1, hero=0, name=d["name"] + "_far"); draws += [f_] if a else [d] if FAR else [d, f_]
    f = lambda q: [round(float(x), 6) for x in q]; sx = -1 if n.endswith("l") else 1; wy = 1.23 if n[-2:-1] == "f" else -1.23; piv = (sx * .78, wy, .325) if n.startswith(("wheel", "hub")) else (0, wy - .403, .32) if n.startswith("flap") else (0, 0, 0); out.append(dict(name=n, parent=None, draws=draws, lo=f(lo), size=f(size), pivot=f(piv), axes=[[1, 0, 0], [0, 1, 0], [0, 0, 1]]))
for c in "lr": q = next(n for n in out if n["name"] == "wheel_f" + c); out.append(dict(q, name="wheel_r" + c, lo=[q["lo"][0], q["lo"][1] - 2.46, q["lo"][2]], pivot=[q["pivot"][0], -1.23, .325], draws=[dict(d, name=d["name"].replace("_f", "_r")) for d in q["draws"]]))
meta = dict(set="exterior", car=name, start=START, whole=bool(par.get("whole")), nodes=out, atlas=S, lampStrength=STR, emitScale=1.0, wheelRadius=.325, groundAO=dict(x0=-2.25, x1=2.25, y0=-3.35, y1=3.35), note="Made by pipeline/cars80.", **scales); PK.write_pack(os.path.join(OUT, "exterior.raw.pack"), meta, dict(vb=np.concatenate(vbs), ib=np.concatenate(ib)), dict(vb="vertex", ib="index")); log("pack", nv, "vertices", first // 3, "triangles")
