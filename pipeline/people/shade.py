"""Shade in the folds: how much of its surroundings every point of the people sees while they stand and walk (0 … 1), written to the free byte of the normals.
Last step after pack_people.py:  node pipeline/people/poses.ts poses.json && python3 -I pipeline/people/shade.py poses.json      (needs embreex)"""
import json, os, sys
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../lib')
from pack import read_pack, write_pack
PACK = HERE + '/../../public/assets/people/geometry.pack'; S = json.load(open(sys.argv[1])); meta, arrays = read_pack(PACK); arrays = {k: np.array(a) for k, a in arrays.items()}; RAYS, FAR = 96, .45
ROW = np.dtype([('v', '3<f4'), ('n', '4i1'), ('uv', '2<u2'), ('bi', '4u1'), ('bw', '4u1'), ('x', '4u1')]); rows = lambda k: np.frombuffer(arrays[k + '_v'].tobytes(), ROW)


def posed(key, pose, slot):
    r = rows(key); M = np.array(S['poses'][pose]).reshape(-1, 3, 4); w = r['bw'] / 255; T = (M[slot[r['bi']]] * w[..., None, None]).sum(1); n = r['n'][:, :3] / 127; v = np.einsum('kij,kj->ki', T[:, :, :3], r['v']) + T[:, :, 3]; n = np.einsum('kij,kj->ki', T[:, :, :3], n); return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def seen(v, n, tris):
    scene = rtcore_scene.EmbreeScene(); TriangleMesh(scene, np.concatenate(tris).astype('f4')); g = np.random.default_rng(1); u = (np.arange(RAYS) + .5) / RAYS; a = np.arange(RAYS) * 2.399963; r = np.sqrt(u); d = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - u)], 1)
    t = np.cross(n, np.where(abs(n[:, 2:3]) < .9, [[0., 0, 1]], [[1., 0, 0]])); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(n, t); s = g.random(len(v)) * 6.283; c, z = np.cos(s)[:, None], np.sin(s)[:, None]; t, b = t * c + b * z, b * c - t * z; total = np.zeros(len(v))
    for e in d: way = t * e[0] + b * e[1] + n * e[2]; far = scene.run((v + n * .004).astype('f4'), way.astype('f4'), dists=np.full(len(v), FAR, 'f4'), query='DISTANCE'); total += np.where(far >= FAR * .999, 1, (far / FAR) ** .7 * .8)
    return total / RAYS


own = np.arange(len(meta['bones'])); up = np.array(S['head']); tri = lambda k, v: v[arrays[k + '_i'].reshape(-1, 3)]; mean = {}
for key in [f'body_{b["name"]}' for b in meta['bodies']] + [f'head_{h["name"]}' for h in meta['heads']] + [f'hat_{h["name"]}' for h in meta['hats']] + [f'scarf_{b["name"]}' for b in meta['bodies']]:
    kind, name = key.split('_', 1); slot = own if kind in ('body', 'scarf') else up if kind == 'head' else np.full(len(own), S['hat']); pose = 'body_' + name if kind == 'scarf' else key; a = 0
    if f'{key}0_v' not in arrays: continue
    for act in ('idle', 'walk'):
        v, n = posed(key + '0', f'{act} {pose}', slot); body = 'body_' + (name if kind in ('body', 'scarf') else meta['bodies'][0]['name']); head = 'head_' + (name if kind == 'head' else [h['head'] for h in meta['hats'] if h['name'] == name][0] if kind == 'hat' else meta['heads'][0]['name'])
        rest = [tri(k + '0', posed(k + '0', f'{act} {pose}', s)[0]) for k, s in ((body, own), (head, up)) if k != key and not (kind == 'hat' and k == head)]; mine = tri(key + '0', v); hair = rows(key + '0')['x'][arrays[key + '0_i'].reshape(-1, 3)[:, 0], 1] == 1
        a = a + seen(v, n, [mine, *rest]) / 2 if not hair.any() else a + seen(v, n, [mine, *rest]) / 4 + seen(v, n, [mine[~hair], *rest]) / 4      # half of the light gets through hair
    a = np.clip(a * 1.04, .06, 1); mean[key] = round(float(a.mean()), 2)
    for k in [f'{key}{lod}' for lod in range(3) if f'{key}{lod}_v' in arrays]:
        r = rows(k).copy(); from_ = rows(key + '0')
        if k.endswith('0'): b = a
        else:
            from scipy.spatial import cKDTree
            far, i = cKDTree(from_['v']).query(r['v'], 4); w = 1 / (far + .002); b = (a[i] * w).sum(1) / w.sum(1)
        r['n'][:, 3] = np.round(b * 127); arrays[k + '_v'] = np.frombuffer(r.tobytes(), 'u1').reshape(-1, 32)
write_pack(PACK, meta, arrays, gz=True); print(mean)
