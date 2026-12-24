"""Bodies and heads of the people beside the road, from the Rocketbox avatars (MIT, Microsoft): three levels of detail, bones, places of the picture.
   python3 parts.py <folder with one folder per avatar> <work folder>        needs bpy (pip install bpy)"""
import bpy, glob, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bones import BONES, PREFIX

SRC, OUT = sys.argv[1], sys.argv[2]
#: triangles of body and head, near, middle, far
WANT = dict(body=(99999, 1500, 430), head=(99999, 950, 230))


def load(folder):
    f = [q for q in glob.glob(folder + '/*.fbx') if 'facial' not in q][0]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; return arm, [o for o in bpy.data.objects if o.type == 'MESH']


def group_map(o, arm):
    """vertex group -> number of the bone; the bones of the face move with the head"""
    m = {}
    for g in o.vertex_groups:
        b = g.name.replace(PREFIX, ''); m[g.index] = BONES.index(b) if b in BONES else BONES.index('Head')
    return m


def triangles(o, arm, want):
    """want: material part -> kind (0 skin of body or head, 2 hair with holes)"""
    me = o.data; me.calc_loop_triangles(); X = np.array(o.matrix_world); R = np.linalg.inv(X[:3, :3]).T; gm = group_map(o, arm)
    parts = [m.name.split('.')[0].split('_', 1)[1] for m in me.materials]; uv = me.uv_layers[0].data; cn = me.corner_normals; seen = {}; V, N, U, K, BI, BW, T = [], [], [], [], [], [], []
    for t in me.loop_triangles:
        p = parts[t.material_index]
        if p not in want: continue
        idx = []
        for l in t.loops:
            vi = me.loops[l].vertex_index; n = R @ np.array(cn[l].vector); n /= np.linalg.norm(n) or 1; key = (vi, round(uv[l].uv[0], 4), round(uv[l].uv[1], 4), *np.round(n, 1), p)
            if key not in seen:
                w = {}
                for g in me.vertices[vi].groups: w[gm[g.group]] = w.get(gm[g.group], 0) + g.weight
                q = sorted(w.items(), key=lambda e: -e[1])[:4]; s = sum(e[1] for e in q) or 1; q += [(0, 0)] * (4 - len(q))
                seen[key] = len(V); V.append(X[:3, :3] @ np.array(me.vertices[vi].co) + X[:3, 3]); N.append(n); U.append(tuple(uv[l].uv)); K.append(want[p]); BI.append([e[0] for e in q]); BW.append([e[1] / s for e in q])
            idx.append(seen[key])
        if len(set(idx)) == 3: T.append(idx)
    return dict(v=np.array(V, 'f4').reshape(-1, 3), n=np.array(N, 'f4').reshape(-1, 3), uv=np.array(U, 'f4').reshape(-1, 2), k=np.array(K, 'u1'), bi=np.array(BI, 'u1').reshape(-1, 4), bw=np.array(BW, 'f4').reshape(-1, 4), t=np.array(T, 'u4').reshape(-1, 3))


def only(o, names):
    """a copy that has just these materials"""
    import bmesh
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); parts = [m.name.split('.')[0].split('_', 1)[1] for m in c.data.materials]; bm = bmesh.new(); bm.from_mesh(c.data)
    uv = bm.loops.layers.uv[0]; mouth = lambda f: names == ['head'] and all(l[uv].uv[0] < .22 and l[uv].uv[1] < .42 for l in f.loops)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if parts[f.material_index] not in names or mouth(f)], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(c.data); bm.free(); return c


def fewer(c, n):
    have = sum(len(p.vertices) - 2 for p in c.data.polygons)
    if have > n:
        for m in list(c.modifiers): c.modifiers.remove(m)
        d = c.modifiers.new('d', 'DECIMATE'); d.ratio = n / have; d.use_collapse_triangulate = True; bpy.context.view_layer.update(); e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); c.modifiers.clear(); old = c.data; c.data = me
        for i, m in enumerate(old.materials):
            if i >= len(me.materials): me.materials.append(m)
    return c


for d in sorted(glob.glob(SRC + '/*')):
    name = os.path.basename(d); to = f'{OUT}/{name}.npz'
    if os.path.exists(to): continue
    arm, meshes = load(d); W = np.array(arm.matrix_world); out = {}
    q, p = [], []
    for b in BONES: M = arm.matrix_world @ arm.data.bones[PREFIX + b].matrix_local; q.append(tuple(M.to_quaternion())); p.append(tuple(M.translation))
    out['rest_q'], out['rest_p'] = np.array(q, 'f4'), np.array(p, 'f4'); have = {m.name.split('.')[0].split('_', 1)[1] for o in meshes for m in o.data.materials}; o = meshes[0]
    for part in ('body', 'head'):
        for lod in range(3):
            if lod: c = fewer(only(o, [part]), WANT[part][lod]); g = triangles(c, arm, {part: 0})
            else: g = triangles(o, arm, {part: 0})
            if part == 'head' and 'opacity' in have and lod < 2:
                h = triangles(o if not lod else fewer(only(o, ['opacity']), 260), arm, {'opacity': 2}); n = len(g['v']); g = {k: np.concatenate([g[k], h[k] + (n if k == 't' else 0)]) for k in g}
            for k, a in g.items(): out[f'{part}{lod}_{k}'] = a
    np.savez(to, **out); print('PART', name, [len(out[f'{p}{l}_t']) for p in ('body', 'head') for l in range(3)], flush=True)
