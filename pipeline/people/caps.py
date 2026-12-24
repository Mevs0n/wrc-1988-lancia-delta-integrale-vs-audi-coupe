"""Caps of 1988, made from numbers: a flat cap, a cap with a long peak, the cap of a policeman. They sit on the head "beard", like the woollen hat, and take one colour.
   python3 caps.py      puts them into public/assets/people/geometry.pack (pack_people.py does the same)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../lib']
from bones import BONES
ROW = np.dtype([('v', '3<f4'), ('n', '4i1'), ('uv', '2<u2'), ('bi', '4u1'), ('bw', '4u1'), ('x', '4u1')]); MID = -.020
#: rings from the rim to the top: height above the rim as a share of the whole, half width, forwards, backwards (metres); then height of the top, how much lower the front is, peak: length, half its angle, drop
KINDS = dict(
    flat=([(0, .102, .118, .122), (.16, .108, .140, .131), (.40, .108, .142, .132), (.68, .094, .116, .112), (.88, .064, .074, .076), (1, .0, .0, .0)], 1.812, .46, (.046, .92, .014)),
    peak=([(0, .102, .117, .122), (.25, .103, .117, .121), (.50, .098, .110, .114), (.74, .084, .092, .097), (.91, .054, .059, .064), (1, .0, .0, .0)], 1.834, .0, (.074, .80, .022)),
    service=([(0, .102, .117, .122), (.34, .102, .117, .122), (.42, .108, .124, .126), (.66, .132, .152, .142), (.76, .132, .152, .142), (.86, .118, .136, .128), (.93, .070, .080, .076), (1, .0, .0, .0)], 1.814, -.06, (.052, .92, .046)))


#: close to the skull; the game adds 6 mm
SNUG = .95
#: a piece of plain cloth: picture, corner
CLOTH = [('body_coat', .10, .20), ('body_tweed', .384, .758)]
def line(c): return 1.713 + .011 * c      # height of the rim, c = 1 at the forehead


def cap(kind, lod, colour):
    rings, top, low, (long, wide, drop) = KINDS[kind]; pic, u0, v0 = CLOTH[kind == 'flat']; n = [36, 18, 10][lod]; V, U, I = [], [], []
    rings = np.array(rings); rings[:, 1:] *= SNUG; t = np.linspace(0, 1, [21, 9, 6][lod]); at = np.linspace(0, 1, len(rings)); R = np.stack([np.interp(t, at, rings[:, k]) for k in range(4)], 1)
    if lod < 2 and kind != 'service': R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    a = np.arange(n + 1) / n * 2 * np.pi; s, c = np.sin(a), np.cos(a); front = np.maximum(c, 0); rim = line(c); tuck = np.abs(np.sin(a * 3)) ** .25 if kind == 'peak' else 1 + .10 * np.sin(a * 5 + 1) * np.sin(a * 2)      # a = 0 is the forehead, −y; seams or folds
    for q, (h, rx, rf, rb) in enumerate([R[0], R[0], *R]):      # the hem is turned in
        z = rim + [.007, -.001][q] if q < 2 else rim + .002 + (top - rim) * h * (1 - low * front * (1 - h * .35)); g = [.90, .97][q] if q < 2 else 1 - .022 * (1 - tuck) * np.sin(np.pi * h); rx, r = rx * g, np.where(c > 0, rf, rb) * g; V.append(np.stack([s * rx, MID - c * r, z], 1)); U.append(np.stack([u0 + .08 * np.abs(a / np.pi * 3 % 2 - 1), np.full(n + 1, v0 + .08 * h)], 1))
    P = np.array(V); m = len(R) + 2; q = lambda i, j: i * (n + 1) + j; I += [f for i in range(m - 1) for j in range(n) for f in ((q(i, j), q(i, j + 1), q(i + 1, j + 1)), (q(i, j), q(i + 1, j + 1), q(i + 1, j)))]
    V, U = P.reshape(-1, 3), np.array(U).reshape(-1, 2); N = normals(V, I, P.shape[:2]); k, w = [14, 8, 4][lod], [4, 2, 1][lod]; e = np.linspace(-wide, wide, k + 1); parts = [(V, N, U, np.array(I))]
    for up in (1, -1):      # the peak from above and from below
        B = np.zeros((k + 1, w + 1, 3))
        for j in range(w + 1): g = j / w; out = long * g * np.sqrt(np.clip(1 - (e / wide) ** 2, 0, 1)); B[:, j] = np.stack([np.sin(e) * (.102 * SNUG + .005 + out * .45), MID - np.cos(e) * (.117 * SNUG + .005) - out, line(np.cos(e)) + .006 + .006 * np.cos(e * 1.6) * g - drop * g * (.6 + .4 * g) * (1 - (e / wide) ** 2) ** .5 - .004 * (np.sin(e) / np.sin(wide)) ** 2 * g * (1 - (e / wide) ** 2) ** .5 + up * .0026], 1)
        J = [f for i in range(k) for j in range(w) for f in ((i * (w + 1) + j, i * (w + 1) + j + 1, (i + 1) * (w + 1) + j + 1), (i * (w + 1) + j, (i + 1) * (w + 1) + j + 1, (i + 1) * (w + 1) + j))]; B_ = B.reshape(-1, 3); M = normals(B_, J, None)
        if M[:, 2].mean() * up < 0: J = [(x, z, y) for x, y, z in J]; M = -M
        parts.append((B_, M, np.stack([u0 + .04 + .04 * B_[:, 0] / .1, v0 + .04 - (B_[:, 1] + .12) * .4], 1), np.array(J)))
    # outwards
    v, nn, u, i = parts[0]; mid = np.array([0, MID, 1.70])
    if ((v - mid) * nn).sum(1).mean() < 0: parts[0] = (v, -nn, u, i[:, [0, 2, 1]])
    o, out, idx = 0, [], []
    for v, nn, u, i in parts:
        b = np.zeros(len(v), ROW); b['v'] = v; b['n'][:, :3] = np.round(np.clip(nn, -1, 1) * 127); b['uv'] = np.round(np.clip(u, 0, 1) * 65535); b['bi'][:, 0] = BONES.index('Head'); b['bw'][:, 0] = 255; b['x'][:, 0] = colour.index(pic); b['x'][:, 2] = 3
        if kind == 'service' and out: b['uv'] = [0x0a0a, 0x0b00]; b['x'][:, 1] = 2      # the peak is black and shines
        out.append(b); idx.append(i + o); o += len(v)
    if kind == 'service' and lod < 2:      # a silver badge on the front of the band
        t = np.arange(13) / 12 * 2 * np.pi; r = .0125 + .0035 * (np.arange(13) % 2); b = np.zeros(14, ROW); b['v'][1:] = np.stack([np.sin(t) * r, np.full(13, MID - .117 * SNUG - .0025), 1.752 + np.cos(t) * r * 1.2], 1); b['v'][0] = [0, MID - .117 * SNUG - .0060, 1.752]; b['n'][:, 1] = -127; b['uv'] = [0xb4b2, 0xa800]; b['bi'][:, 0] = BONES.index('Head'); b['bw'][:, 0] = 255; b['x'][:, 1] = 2; b['x'][:, 2] = 3
        out.append(b); idx.append(np.array([(0, k + 1, k + 2) for k in range(12)] + [(0, k + 2, k + 1) for k in range(12)]) + o)
    return np.concatenate(out), np.concatenate(idx).astype('<u2').ravel()


#: hood of an anorak, drawn up in the rain: height, half width, forwards, backwards
HOOD = np.array([(1.435, .066, .058, .084), (1.480, .084, .078, .094), (1.530, .092, .100, .100), (1.590, .094, .112, .110), (1.660, .099, .118, .121), (1.730, .101, .121, .125), (1.775, .092, .113, .114), (1.808, .071, .087, .089), (1.830, .040, .049, .051), (1.838, .0, .0, .0)])


def hood(lod, colour):
    """one piece of cloth over head and neck, open at the face, its edge turned in"""
    n, m = [(40, 18), (22, 10), (12, 6)][lod]; a = np.arange(n + 1) / n * 2 * np.pi; off = np.degrees(np.minimum(a, 2 * np.pi - a)); s, c = np.sin(a), np.cos(a)
    low = np.interp(off, [0, 26, 40, 50, 58, 180], [1.728, 1.724, 1.694, 1.600, 1.450, 1.435]); at = lambda z, k: np.interp(z, HOOD[:, 0], HOOD[:, k]); V, U = [], []
    for q in range(-2, m + 1):
        v = max(q, 0) / m; z = low + (1.838 - low) * (1 - (1 - v) ** 1.35); fold = 1 + (.018 * np.sin(a * 7 + 1) * np.sin(z * 60) + .012 * np.sin(z * 95 + a * 2)) * np.clip((1.80 - z) / .1, 0, 1); g = fold * [.86, .95, 1][min(q, 0) + 2]
        V.append(np.stack([s * at(z, 1) * g, MID - c * np.where(c > 0, at(z, 2), at(z, 3)) * g, z + [.010, .002, 0][min(q, 0) + 2]], 1)); U.append(np.stack([CLOTH[0][1] + .08 * np.abs(a / np.pi * 3 % 2 - 1), CLOTH[0][2] + (z - 1.49) * .35], 1))
    P = np.array(V); k = lambda i, j: i * (n + 1) + j; I = np.array([f for i in range(len(P) - 1) for j in range(n) for f in ((k(i, j), k(i, j + 1), k(i + 1, j + 1)), (k(i, j), k(i + 1, j + 1), k(i + 1, j)))]); V = P.reshape(-1, 3); N = normals(V, I, P.shape[:2])
    if ((V - [0, MID, 1.66]) * N).sum(1).mean() < 0: N, I = -N, I[:, [0, 2, 1]]
    b = np.zeros(len(V), ROW); b['v'] = V; b['n'][:, :3] = np.round(np.clip(N, -1, 1) * 127); b['uv'] = np.round(np.clip(np.array(U).reshape(-1, 2), 0, 1) * 65535); b['bi'][:, 0] = BONES.index('Head'); b['bw'][:, 0] = 255; b['x'][:, 0] = colour.index(CLOTH[0][0]); b['x'][:, 2] = 3; q = np.repeat(np.arange(-2, m + 1), n + 1); turn = np.tile(off, m + 3); b['n'][:, 3] = np.where(q < 0, 50, np.where(q == 0, 74, np.where((turn > 176) | (turn < 4), 84, 122))); return b, I.astype('<u2').ravel()


def normals(V, I, grid):
    I = np.array(I); f = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); n = np.zeros_like(V)
    for k in range(3): np.add.at(n, I[:, k], f)
    if grid: g = n.reshape(*grid, 3); g[:, 0] = g[:, -1] = g[:, 0] + g[:, -1]; g[-1] = g[-1].sum(0)      # the seam and the top
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def snug(arrays):
    """The woollen hat sits closer to the head, and its rim does not hang so deep at the back. Once, right after it was packed."""
    for lod in range(3):
        k = f'hat_beanie{lod}_v'; b = np.frombuffer(arrays[k].tobytes(), ROW).copy(); v = b['v']; low = np.clip((1.80 - v[:, 2]) / .12, 0, 1); back = np.clip((v[:, 1] - v[:, 1].min()) / np.ptp(v[:, 1]), 0, 1)
        v[:, 0] *= 1 - .045 * low; v[:, 2] += .016 * low * back; v[:, 1] -= .003 * low * back; b['v'] = v; arrays[k] = np.frombuffer(b.tobytes(), 'u1').reshape(-1, 32)


def add(meta, arrays):
    meta['hats'] = [h for h in meta['hats'] if h['name'] not in KINDS and h['name'] != 'hood']
    for name in [*KINDS, 'hood']:
        meta['hats'].append(dict(name=name, head='beard'))
        for lod in range(3): b, i = hood(lod, meta['colour']) if name == 'hood' else cap(name, lod, meta['colour']); arrays[f'hat_{name}{lod}_v'] = np.frombuffer(b.tobytes(), 'u1').reshape(-1, 32); arrays[f'hat_{name}{lod}_i'] = i


if __name__ == '__main__':
    from pack import read_pack, write_pack
    f = HERE + '/../../public/assets/people/geometry.pack'; meta, arrays = read_pack(f); arrays = dict(arrays); add(meta, arrays); write_pack(f, meta, arrays, gz=True); print([h['name'] for h in meta['hats']], os.path.getsize(f))
