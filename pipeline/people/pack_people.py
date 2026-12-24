"""Packs the people for the game: public/assets/people/{geometry,clips}.pack and the pictures of clothes, faces and hair.
   python3 pack_people.py <avatars> <work folder of parts.py> <folder with c_*.npz of clips.py>"""
import glob, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../lib']
from bones import BONES, PARENTS
from pack import write_pack
import caps

SRC, PART, CLIP = sys.argv[1:4]; OUT = HERE + '/../../public/assets/people'; os.makedirs(OUT, exist_ok=True); SIZE = 1024
#: name in the game -> avatar. Clothes that did not exist in 1988 are left out.
BODIES = dict(tweed='Male_Adult_03', vest='Male_Adult_05', blazer='Male_Adult_07', track='Male_Adult_10', denim='Male_Adult_12', shirt='Male_Adult_14', jumper='Male_Adult_02', waxed='Gardener_Male_01', quilt='Gardener_Male_01', coat='Medical_Male_01', wind='Male_Adult_17', bomber='Male_Adult_04', plaid='Delivery_Male_01',
              marshal='Construction_Male_07', leather='Female_Adult_04', belted='Female_Adult_07', cardigan='Female_Adult_09',
              # short sleeves for Greece and Africa
              polo='Male_Adult_11', brown='Male_Adult_20', tee='Male_Adult_09', blue='Male_Adult_16', shorts='Male_Adult_01', blouse='Female_Adult_01', green='Female_Adult_17')
SHORT = ('polo', 'tee', 'blue', 'green', 'blouse')
HEADS = dict(m02='Male_Adult_02', m03='Male_Adult_03', m05='Male_Adult_05', m06='Male_Adult_06', m07='Male_Adult_07', m10='Male_Adult_10', m04='Male_Adult_04', m12='Male_Adult_12', m13='Male_Adult_13', m14='Male_Adult_14', garden='Gardener_Male_01', beard='Delivery_Male_01', site='Construction_Male_07',
             f04='Female_Adult_04', f07='Female_Adult_07', f09='Female_Adult_09', f13='Female_Adult_13')


def picture(avatar, part, what='color'):
    f = [q for q in glob.glob(f'{SRC}/{avatar}/*_{part}_{what}*.tga') if 'wrinkle' not in q]; return np.asarray(Image.open(f[0])).astype('f4') / 255 if f else None


def hsv(a): return np.asarray(Image.fromarray((a[..., :3] * 255).astype('u1')).convert('HSV')).astype('f4') / 255
def tone(a, where, colour):
    """other cloth, the same folds: the brightness of the picture in another colour (sRGB hex)"""
    c = np.array([colour >> 16, colour >> 8 & 255, colour & 255], 'f4') / 255; l = a @ [.3, .59, .11]; m = np.median(l[where > .5]) or 1; b = np.clip(c * (l / m)[..., None] ** .9, 0, 1); w = where[..., None]; return a * (1 - w) + b * w


def soft(m, r=1.5):
    from PIL import ImageFilter
    return np.asarray(Image.fromarray((m * 255).astype('u1')).filter(ImageFilter.GaussianBlur(r))).astype('f4') / 255




def dress(name, a):
    """what the clothes need to belong into 1988"""
    h = hsv(a); H, S, V = h[..., 0], h[..., 1], h[..., 2]; y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0]
    if name in ('waxed', 'quilt'):
        n = a.shape[0]; a = a.copy()      # labels away: cloth from beside them
        for x0, x1, y0, y1, dx in ((.825, .865, .115, .160, -.05), (.615, .655, .555, .595, -.045)): p = slice(int(y0 * n), int(y1 * n)); a[p, int(x0 * n):int(x1 * n)] = a[p, int(x0 * n) + int(dx * n):int(x0 * n) + int(dx * n) + int(x1 * n) - int(x0 * n)]
        h = hsv(a); H, S, V = h[..., 0], h[..., 1], h[..., 2]
             # brown overalls become an olive waxed jacket and dark trousers, yellow boots green wellingtons, garden gloves leather ones
        boots = soft(((H > .09) & (H < .17) & (S > .55) & (V > .35)).astype('f4'), 2); gloves = ((y > .79) & ((x < .23) | (x > .77))).astype('f4'); legs = ((y < .34) & ((x < .30) | (x > .70)) & (V > .02)).astype('f4') * (1 - boots); rest = (1 - boots) * (1 - gloves) * (1 - legs) * (V > .02)
        a = tone(a, rest * (S > .12), 0x4d4f33); a = tone(a, legs, 0x34353a if name == 'waxed' else 0x3a4660); a = tone(a, boots, 0x2c3d28 if name == 'waxed' else 0x2a2420); a = tone(a, gloves, 0x4b3524)
    if name == 'denim':      # the hands of anybody: brown skin becomes light, blue cloth stays
        from scipy.ndimage import gaussian_filter
        l = a[..., :3].mean(-1); on = ((y > .828) & ((x < .245) | (x > .765)) & (V > .02) & (S > .15)).astype('f4'); near = gaussian_filter(l * on, a.shape[0] * .012) / np.maximum(gaussian_filter(on, a.shape[0] * .012), 1e-3); fine = np.clip(l / np.maximum(near, .02), .72, 1.25) * (.80 + .35 * near); a[..., :3] = a[..., :3] * (1 - soft(on, 1.5)[..., None]) + np.array([.74, .55, .45]) * fine[..., None] * soft(on, 1.5)[..., None]
    if name == 'track':      # hands less yellow, like the face that belongs to them
        r, g, b = a[..., 0], a[..., 1], a[..., 2]; skin = soft(((r > .3) & (r > 1.15 * g) & (g > 1.1 * b) & (r < 4 * b)).astype('f4'), 2)[..., None]; a = a * (1 - skin + skin * np.array([.93, .92, 1.16]))
    if name == 'marshal':    # a plain orange tabard without the reflecting bands of later years, over a dark green jacket
        orange = ((H < .09) & (S > .6) & (V > .4)); inside = (x > .27) & (x < .73) & (y > .06) & (y < .74); band = inside & (S < .30) & (V > .35) & ~((x > .43) & (x < .57) & (y > .36) & (y < .52)) & ~((x > .42) & (x < .58) & (y > .72)); a = tone(a, soft(band.astype('f4'), 2.5), 0xf0581c); blue = soft(((H > .52) & (H < .68) & (S > .35)).astype('f4'), 1.5)
        # worn cloth: duller, dirt towards the hem, darker where the folds turn away
        h2 = hsv(a); vest = soft(((h2[..., 0] < .09) & (h2[..., 1] > .6) & (h2[..., 2] > .3) & inside).astype('f4'), 1.5); g = np.random.default_rng(5); dirt = np.asarray(Image.fromarray((g.random((24, 24)) * 255).astype('u1')).resize((a.shape[1], a.shape[0]), Image.BICUBIC)).astype('f4') / 255; fold = picture('Construction_Male_07', 'body', 'normal')[..., :2]; fold = fold if fold.shape[:2] == a.shape[:2] else np.asarray(Image.fromarray((fold[..., 0] * 255).astype('u1')).resize((a.shape[1], a.shape[0]))).astype('f4')[..., None].repeat(2, 2) / 255
        turn = soft(np.clip(((fold[..., 1] - .5) * 1.6 + (fold[..., 0] - .5) * .8) + .5, 0, 1), 2) - .5; a = a * (1 - vest[..., None] * (1 - np.clip(.74 - .20 * dirt + .75 * turn, .3, 1.0)[..., None] * np.array([1, .96, 1.1])))
        legs = (y < .435) & ((x < .30) | (x > .70)); a = tone(a, blue * legs, 0x33415a); a = tone(a, blue * ~legs, 0x3a4330)
    box = lambda x0, x1, y0, y1: soft(((x > x0) & (x < x1) & (y > y0) & (y < y1)).astype('f4'), 1.5)
    if name == 'coat':       # the overall of a doctor becomes a winter coat over a grey jumper
        a = tone(a, ((y < .455) & ((x < .285) | (x > .715)) & (V > .05)).astype('f4'), 0x33353c); a = tone(a, box(.455, .555, .47, .82), 0x5a5d62); a = tone(a, ((y > .84) & (((x > .2) & (x < .335)) | ((x > .665) & (x < .8))) & (V > .05)).astype('f4'), 0x2a211b); a = tone(a, box(.565, .60, .565, .60), 0xd9d7d2)
    if name == 'wind': m = box(.515, .60, .485, .53); a = tone(a, m * (V > .3) * (S < .5), 0x18191c); a = a * (1 - m[..., None] * (V > .45)[..., None]) + m[..., None] * (V > .45)[..., None] * np.array([.10, .10, .11])
    if name == 'bomber': a = tone(a, soft((((H > .45) & (H < .56) & (S > .4)) | ((H > .8) & (H < .95) & (S > .25))).astype('f4'), 1.5), 0x55585c)
    return np.clip(a, 0, 1)


def eyes(a):
    """the white of an eye lies in the shadow of the lid and the iris has a dark edge"""
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0]; d = np.hypot(x - .263, y - .932); m = np.clip((.075 - d) / .02, 0, 1); lid = np.clip((.935 - y) / .03, 0, 1); k = 1 - m * (.16 + .34 * lid) - .35 * np.exp(-((d - .0165) / .0035) ** 2); return a * k[..., None]


#: colour of the iris: brown, hazel, grey-blue; the rest keeps the grey-green of its photograph
IRIS = dict(m02=0x5a3a22, m05=0x6c7680, m10=0x3c2616, m04=0x4a3018, m12=0x6a5230, m13=0x5a3a22, beard=0x3c2616, site=0x74808c, f04=0x7a8590, f07=0x4a2f1a, f09=0x6a5230, garden=0x6c7680)
def iris(name, a):
    if name not in IRIS: return a
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0]; d = np.hypot(x - .263, y - .932); m = np.clip((.0205 - d) / .003, 0, 1)[..., None]; l = np.minimum(a[..., :3].mean(-1, keepdims=True), .55); c = np.array([(IRIS[name] >> k & 255) / 255 for k in (16, 8, 0)]); return a * (1 - m) + m * l * 1.15 * (.25 + .75 * c / c.mean())


def rested(name, a):
    """women: no light paint under the eyes. Everybody: the hollow under the eye is a little darker and bluer, the weather reddens nose, cheeks and ears"""
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0]; e = np.abs(x - .5); spot = lambda u, v, w, h: np.exp(-((e - u) / w) ** 2 - ((y - v) / h) ** 2)
    hollow = spot(.066, .312, .034, .012); red = (.35 if name[0] == 'f' else .7) * spot(.100, .352, .055, .036) + (.7 if name[0] == 'f' else 1) * spot(0, .345, .022, .022) + .8 * spot(.235, .345, .030, .05); r = np.random.default_rng(len(name) + ord(name[-1])); k = .5 + .7 * r.random(); a = a.copy()
    skin = np.clip((a[..., 0] - a[..., 2] - .10) / .12, 0, 1); hollow = hollow * skin * (.15 if name[0] == 'f' else .12); red = red * skin * k; a[..., :3] *= 1 - hollow[..., None] * np.array([1.05, 1, .8]) - red[..., None] * np.array([.02, .15, .13]); return a


def temples(name, a):
    """the fair woman always wears a woollen hat: the hair that comes out under it, combed back over the ears"""
    if name != 'f04': return a
    from scipy.ndimage import gaussian_filter
    n = a.shape[0]; y, x = np.mgrid[0:n, 0:n] / n; e = np.abs(x - .5); r = np.random.default_rng(8); hair = gaussian_filter(r.standard_normal((n, n)), (n * .012, n * .0006)); hair /= hair.std(); wave = gaussian_filter(r.standard_normal((n, n)), n * .012); wave /= np.abs(wave).max()
    edge = .172 + .035 * np.clip((y - .20) / .12, 0, 1) + .012 * wave; m = np.clip((e - edge) / .030 + .35 * hair - .1, 0, 1) * np.clip((.300 - y) / .05 + .4 * hair, 0, 1) * np.clip((.31 - e) / .05 + .35 * hair, 0, 1); c = np.array([.60, .47, .31]) * (.74 + .10 * hair[..., None] + .1 * wave[..., None]); a = a.copy(); a[..., :3] = a[..., :3] * (1 - m[..., None]) + np.clip(c, .08, .95) * m[..., None]; return a


def clean(name, a):
    """one half of the bearded face is smeared with dirt: the clean half of brow, temple and cheek takes its place"""
    if name != 'beard': return a
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / a.shape[0]; m = np.clip((x - .5) / .012, 0, 1) * np.clip((.205 - (x - .5)) / .02, 0, 1) * np.clip((y - .175) / .02, 0, 1) * np.clip((.41 - y) / .03, 0, 1); return a * (1 - m[..., None]) + a[:, ::-1] * m[..., None]


def lashes(name, a):
    """lashes are thin brown hairs, no black paint; strands on the head begin raggedly, not with a cut"""
    from scipy.ndimage import label, find_objects, binary_dilation
    if name[0] != 'f': return a
    a = a.copy(); n = a.shape[0]; k = 1024 / n; l, _ = label(binary_dilation(a[..., 3] > .24, iterations=max(1, round(4 / k)))); r = np.random.default_rng(3)
    for i, s in enumerate(find_objects(l)):
        w, h = (s[1].stop - s[1].start) * k, (s[0].stop - s[0].start) * k; own = l[s] == i + 1
        if 90 < max(w, h) < 115 and min(w, h) > 30: a[s][own, 3] *= .60; a[s][own, :3] = .10 + a[s][own, :3] * .9
        elif name == 'f09' and s[0].stop * k < 440 and s[1].start * k > 280:
            q = a[s]; H, W = q.shape[:2]; grow = np.repeat(r.random(W // max(1, round(5 / k)) + 1), max(1, round(5 / k)))[:W]
            for y in (np.arange(H)[:, None], np.arange(H)[::-1, None]):
                hard = (q[..., 3] > .5); first = np.where(hard.any(0), (hard if y[0, 0] == 0 else hard[::-1]).argmax(0), 0); q[..., 3] *= np.where(own, np.clip((y - first - grow * 60 / k) * k / 14 + .3, 0, 1), 1)
    return a


def crisp(a, size=1024):
    """brows, beard and pores get back what the smaller picture takes away; the parting between skin and hair stays"""
    from PIL import ImageFilter
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).resize((size, size), Image.LANCZOS); fine = im.filter(ImageFilter.UnsharpMask(1.2, 70, 0)); return np.asarray(fine.filter(ImageFilter.UnsharpMask(7, 28, 0))).astype('f4') / 255


def shawl(name, d, layer):
    """woollen scarf, once around the neck of a body, one end hangs down the chest. It takes the colour of the hat."""
    from scipy.spatial import cKDTree
    B, neck = {q: k for k, q in enumerate(BONES)}, None; neck = d['rest_p'][B['Neck']]
    for lod in range(3):
        body, own = d[f'body{lod}_v'], d[f'body{lod}_bi']; near = cKDTree(d['body0_v']); V, N, T, W, C, I = [], [], [], [], [], []
        def grid(P, U, close, weights):
            a, b = P.shape[:2]; o = len(V); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
            if close: du = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
            dv[:, 0] = dv[:, -1] = (P[:, 1] - P[:, -2]) / 2 if close is not None and np.allclose(P[:, 0], P[:, -1]) else dv[:, 0]; n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); mid = P.mean(1, keepdims=True); n *= np.where((n * (P - mid)).sum(-1, keepdims=True).mean() < 0, -1, 1)
            for i in range(a):
                for j in range(b): V.append(P[i, j]); N.append(n[i, j]); T.append(U[i, j]); W.append(weights(P[i, j]))
            flip = (np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ n[0, 0]) < 0
            for i in range(a if close else a - 1):
                for j in range(b - 1): p, q, r_, t = o + i * b + j, o + (i + 1) % a * b + j, o + (i + 1) % a * b + j + 1, o + i * b + j + 1; I.extend([(p, t, r_), (p, r_, q)] if flip else [(p, q, r_), (p, r_, t)])
        ring, tube = [(40, 12), (20, 7), (10, 5)][lod]; wool = lambda u, v: [.125 + .17 * (1 - abs(u * 6 % 2 - 1)), 1 - (.200 + .085 * v)]
        for turn, (drop, wide, thick) in enumerate([(-.012, .0, .027), (.020, -.008, .023)]):
            P, U = np.zeros((ring, tube, 3)), np.zeros((ring, tube, 2))
            for i in range(ring):
                a = i / ring * 2 * np.pi; k = thick * (1 + .16 * np.sin(3 * a + turn * 2) + .09 * np.sin(7 * a + 1)); c = neck + [np.cos(a) * (.079 + wide), np.sin(a) * (.083 + wide) - .012, .030 + drop + .034 * np.sin(a) + .005 * np.sin(5 * a + turn)]
                for j in range(tube): b = j / (tube - 1) * 2 * np.pi; h = k * (1 + .10 * np.sin(4 * b + 3 * a)); P[i, j] = c + [np.cos(a) * np.cos(b) * h, np.sin(a) * np.cos(b) * h, np.sin(b) * h * 1.25]; U[i, j] = wool(i / ring, abs(j / (tube - 1) * 2 - 1))
            grid(P, U, True, lambda p: (B['Neck'], B['Spine2'], .45, .55))
        rows, cols = [(14, 7), (8, 5), (4, 3)][lod]; P, U = np.zeros((rows, cols, 3)), np.zeros((rows, cols, 2)); full = d['body0_v']
        for i in range(rows):
            z = neck[2] + .005 - i / (rows - 1) * .30; x = .035 + .018 * i / rows; at = full[(abs(full[:, 2] - z) < .03) & (abs(full[:, 0] - x) < .05)]; y = min(at[:, 1].min() if len(at) else -.1, -.085 + neck[1]) - .010
            P[i, :, 1] = y; P[i, :, 2] = z
            for j in range(cols): e = j / (cols - 1) * 2 - 1; P[i, j, 0] = x + e * (.036 + .010 * i / rows); P[i, j, 1] -= .012 * (1 - e * e) + .004 * np.sin(e * 5 + i * .7); U[i, j] = wool(i / (rows - 1) * .5, (e + 1) / 2)
        P[1:-1, :, 1] = (P[:-2, :, 1] + P[1:-1, :, 1] + P[2:, :, 1]) / 3
        grid(P, U, None, lambda p: (B['Spine2'], B['Spine1'], min(1, max(.3, 1 - (neck[2] - .18 - p[2]) * 4)), 1 - min(1, max(.3, 1 - (neck[2] - .18 - p[2]) * 4))))
        n = len(V); b = np.zeros(n, np.dtype([('v', '3<f4'), ('n', '4i1'), ('uv', '2<u2'), ('bi', '4u1'), ('bw', '4u1'), ('x', '4u1')])); b['v'] = V; N = np.array(N); N[-rows * cols:] *= np.where(N[-rows * cols:, 1:2].mean() > 0, -1, 1); b['n'][:, :3] = np.round(np.clip(N, -1, 1) * 127); b['uv'] = np.round(np.clip(np.array(T) * [1, -1] + [0, 1], 0, 1) * 65535)
        w = np.array(W); b['bi'][:, 0] = w[:, 0]; b['bi'][:, 1] = w[:, 1]; b['bw'][:, 0] = np.round(w[:, 2] * 255); b['bw'][:, 1] = 255 - b['bw'][:, 0]; b['x'][:, 0] = layer; b['x'][:, 2] = 3
        arrays[f'scarf_{name}{lod}_v'] = np.frombuffer(b.tobytes(), 'u1').reshape(n, 32); arrays[f'scarf_{name}{lod}_i'] = np.array(I, '<u2').ravel()


def save(a, f, size, q):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')); im = im.resize((size, size), Image.LANCZOS) if im.width != size else im; im.save(f'{OUT}/{f}.avif', quality=q, subsampling='4:4:4' if q > 70 else '4:2:0', speed=4)


def bleed(a, alpha):
    """colour of the hair under the holes, so that small sizes have no white edge"""
    from scipy.ndimage import distance_transform_edt as edt
    i = edt(alpha < .5, return_distances=False, return_indices=True); return a[i[0], i[1]]


meta = dict(bones=BONES, parents=PARENTS, bodies=[], heads=[], hats=[], colour=[], hair=[]); arrays = {}
def geometry(key, d, prefix, layer, hair, pick=None):
    for lod in range(3):
        g = {k: d[f'{prefix}{lod}_{k}'] for k in ('v', 'n', 'uv', 'k', 'bi', 'bw', 't')}; t = g['t']
        if key == 'body_marshal':      # two loose straps in front of the vest
            c = g['uv'][t]; t = t[~((c[..., 0] > .473) & (c[..., 0] < .526) & (c[..., 1] > .521) & (c[..., 1] < .571)).all(1)]
        if key == 'body_coat': c = g['uv'][t]; t = t[~((c[..., 0] > .40) & (c[..., 0] < .62) & (c[..., 1] < .118)).all(1)]      # badge and pens
        if prefix == 'head' and key.startswith('hat_'): g['v'] = g['v'] - [0, 0, .014]      # down to the eyebrows
        if key == 'body_quilt': arm = ~np.isin(g['bi'][:, 0], [i for i, q in enumerate(BONES) if any(k in q for k in ('Hand', 'Finger', 'Thigh', 'Calf', 'Foot', 'Toe'))]); g['v'] = g['v'] + g['n'] * (arm * .013)[:, None]
        if pick is not None:
            t = t[pick(g['uv'][t].mean(1), g['k'][t[:, 0]])]; u, inv = np.unique(t, return_inverse=True); t = inv.reshape(-1, 3); g = {k: (a if k == 't' else a[u]) for k, a in g.items()}
        if pick is not None: g['uv'] = np.stack([g['uv'][:, 0], np.maximum(g['uv'][:, 1], edge(g['uv'][:, 0]) + .008)], 1)      # wool up to the rim, no forehead
        n = len(g['v']); b = np.zeros(n, np.dtype([('v', '3<f4'), ('n', '4i1'), ('uv', '2<u2'), ('bi', '4u1'), ('bw', '4u1'), ('x', '4u1')])); b['v'] = g['v']; b['n'][:, :3] = np.round(np.clip(g['n'], -1, 1) * 127); b['uv'] = np.round(np.clip(g['uv'] * [1, -1] + [0, 1], 0, 1) * 65535); b['bi'] = g['bi']
        w = np.round(g['bw'] * 255).astype(int); w[:, 0] += 255 - w.sum(1); b['bw'] = w
        # layer of the picture, 1 = hair with holes, part of the clothes that can take another colour: 1 above, 2 below the belt
        cloth = np.zeros(n, 'u1')
        if prefix == 'head': cloth[np.hypot(g['uv'][:, 0] - .263, 1 - g['uv'][:, 1] - .932) < .085] = 5      # eyes: wet
        if prefix == 'body':
            on = lambda *w: np.isin(g['bi'][:, 0], [i for i, q in enumerate(BONES) if any(k in q for k in w)]); u = g['uv']; low = (u[:, 1] > .5) & ((u[:, 0] < .32) | (u[:, 0] > .68)); cloth[:] = 1; cloth[on('Calf')] = 0; cloth[low & on('Pelvis', 'Spine', 'Thigh', 'Calf')] = 2; cloth[on('Foot', 'Toe')] = 0; cloth[(u[:, 1] < .172) & ((u[:, 0] < .26) | (u[:, 0] > .74)) & on('Hand', 'Finger', 'Forearm')] = 4      # hands lie in the lower corners
            if lod == 0:      # how bright the cloth is, so that it can take another colour
                a = np.asarray(Image.open(f'{OUT}/{key}.avif').convert('RGB')).astype('f4') / 255; l = (a ** 2.2) @ [.2126, .7152, .0722]; h, e = l.shape; at = l[np.clip(((1 - u[:, 1]) * h).astype(int), 0, h - 1), np.clip((u[:, 0] * e).astype(int), 0, e - 1)]; meta['bodies'][-1]['bright'] = [round(float(at[cloth == k].mean()), 4) if (cloth == k).any() else .2 for k in (1, 2, 4)]
                if key[5:] in SHORT: c = a[np.clip(((1 - u[:, 1]) * h).astype(int), 0, h - 1), np.clip((u[:, 0] * e).astype(int), 0, e - 1)] ** 2.2; meta['bodies'][-1]['bright'][0] = round(float(np.median(at[(cloth == 1) & (c[:, 0] < 1.4 * c[:, 1])])), 4)      # without the bare arms
        if pick is not None: cloth[:] = 3
        cloth[(cloth == 2) & (g['v'][:, 2] > 1.12) & (np.abs(g['uv'][:, 0] - .5) > .22)] = 1      # beside the armpit two pictures meet: that is still the coat, not the trousers
        b['x'][:, 0] = np.where(g['k'] == 2, hair, layer); b['x'][:, 1] = g['k'] == 2; b['x'][:, 2] = cloth
        arrays[f'{key}{lod}_v'] = np.frombuffer(b.tobytes(), 'u1').reshape(n, 32); arrays[f'{key}{lod}_i'] = t.astype('<u2').ravel()


shawls = []
for name, av in BODIES.items():
    d = np.load(f'{PART}/{av}.npz'); layer = len(meta['colour']); meta['colour'].append('body_' + name); save(dress(name, picture(av, 'body')), f'body_{name}', SIZE, 62); save(picture(av, 'body', 'normal'), f'body_{name}_n', SIZE, 72); meta['bodies'].append(dict(name=name, q=np.round(d['rest_q'].astype(float), 6).tolist(), p=np.round(d['rest_p'].astype(float), 5).tolist()))
    geometry('body_' + name, d, 'body', layer, 0); shawls.append((name, d))
for name, av in HEADS.items():
    d = np.load(f'{PART}/{av}.npz'); layer = len(meta['colour']); meta['colour'].append('head_' + name); save(crisp(temples(name, rested(name, iris(name, eyes(clean(name, picture(av, 'head'))))))), f'head_{name}', SIZE, 72); save(picture(av, 'head', 'normal'), f'head_{name}_n', SIZE, 72); o = picture(av, 'opacity'); o = None if o is None else lashes(name, o); hair = 0
    if o is not None: hair = len(meta['hair']); meta['hair'].append('hair_' + name); save(np.dstack([bleed(o[..., :3], o[..., 3]), o[..., 3]]), f'hair_{name}', SIZE, 60)
    geometry('head_' + name, d, 'head', layer, hair); meta['heads'].append(dict(name=name, hair=o is not None, q=np.round(d['rest_q'].astype(float), 6).tolist(), p=np.round(d['rest_p'].astype(float), 5).tolist()))
    if name == 'beard':
        def edge(u): return np.interp(np.abs(u - .5), [0, .08, .14, .165, .21, .23], [.826, .800, .776, .744, .684, .634])
        def knit(uv, k): return uv[:, 1] > edge(uv[:, 0])
        geometry('hat_beanie', d, 'head', layer, 0, knit); meta['hats'].append(dict(name='beanie', head='beard'))
for name, d in shawls: shawl(name, d, meta['colour'].index('head_beard'))
caps.snug(arrays); caps.add(meta, arrays); write_pack(f'{OUT}/geometry.pack', meta, arrays, gz=True)

#: movements: name -> clip, seconds that it takes at least
LIST = ['m_idle_neutral_01', 'm_idle_neutral_03', 'm_idle_neutral_05', 'm_idle_neutral_07', 'm_idle_look_around_01', 'm_idle_look_around_03', 'm_idle_nervous_01', 'm_idle_waiting_01', 'm_idle_waiting_02', 'm_idle_breathe_01', 'm_cheer_01', 'm_cheer_03', 'm_claphands_01', 'm_claphands_02', 'm_wave_01', 'm_wave_02', 'm_take_picture', 'm_drink_idle', 'm_documents_idle',
        'm_gestic_talk_neutral_01', 'm_gestic_listen_relaxed_01', 'm_gestic_thoughtful_01', 'm_gestic_talk_relaxed_01', 'm_gestic_talk_relaxed_02', 'm_gestic_listen_neutral_03', 'm_idle_touch_face_01', 'm_idle_look_around_02', 'm_gestic_laugh_low', 'm_walk_neutral', 'm_run_neutral', 'f_idle_neutral_01', 'f_idle_neutral_02', 'f_idle_look_around_01', 'f_idle_waiting_01', 'f_cheer_01', 'f_claphands_01', 'f_wave_01', 'f_gestic_talk_neutral_01', 'f_idle_neutral_06', 'f_gestic_listen_neutral_03', 'f_idle_look_around_02', 'f_walk_neutral', 'f_run_neutral', 'm_run_fast_01', 'm_run_fast_02', 'f_run_fast_01', 'm_crouch_in', 'f_crouch_in']
Q, P, table, at = [], [], [], 0
for c in LIST:
    d = np.load(f'{CLIP}/c_{c}.npz'); q = d['q'].astype('f8'); p = d['p'].astype('f8'); n = len(q); walk = '_walk_' in c or '_run_' in c; speed = 0
    if walk: go = p[-1, :2] - p[0, :2]; speed = np.hypot(*go) / ((n - 1) / 15); p[:, :2] -= p[0, :2] + go * np.linspace(0, 1, n)[:, None]
    else: p[:, :2] -= p[:, :2].mean(0)
    for f in range(1, n): q[f] *= np.where((q[f] * q[f - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    if not walk:      # the end flows into the beginning
        m = min(12, n // 4); w = (np.arange(1, m + 1) / (m + 1))[:, None, None]; w = w * w * (3 - 2 * w); s = np.where((q[-m:] * q[:1]).sum(-1, keepdims=True) < 0, -1, 1); q[-m:] = q[-m:] * (1 - w) + q[:1] * s * w; p[-m:] = p[-m:] * (1 - w[:, 0]) + p[:1] * w[:, 0]
    q /= np.linalg.norm(q, axis=-1, keepdims=True); Q.append(np.round(q * 32767).astype('<i2')); P.append(p.astype('<f4')); table.append(dict(name=c, first=at, frames=n, speed=round(float(speed), 3))); at += n
write_pack(f'{OUT}/clips.pack', dict(fps=15, clips=table), dict(q=np.concatenate(Q), p=np.concatenate(P)), gz=True)
print(len(meta['colour']), 'pictures,', len(meta['hair']), 'with hair,', at, 'frames,', sum(os.path.getsize(f) for f in glob.glob(OUT + '/*')) / 1e6, 'MB', {c['name']: c['speed'] for c in table if c['speed']})
