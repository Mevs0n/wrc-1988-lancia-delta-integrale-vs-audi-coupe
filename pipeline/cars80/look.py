"""What the driver sees below the windscreen, in the bare colours of the paint: a picture, and the number of its points where a loose piece of trim shows on the scuttle.
    python pipeline/cars80/look.py folder-with-cabins exterior.pack-after-hero.py folder-of-build.py picture.png
test/holes.test.ts finds holes; black scraps on the grey sheet are no holes, so they are looked for here."""
import sys
import hero, pack, numpy as np
from mathutils import Vector
from PIL import Image

EYES = ((-.365, -.20, 1.17), (0, -.55, 1.22)); W, H = 960, 250; LIMIT = 260

if __name__ == "__main__":
    assets, f, built, out = sys.argv[1:5]; meta, a = pack.read_pack(f); b = next(n for n in meta["nodes"] if n["name"] == "body"); read = lambda n: np.asarray(Image.open(f"{built}/exterior_{n}.avif").convert("RGB")); base, orm = read("base"), read("orm"); T, U, F, ALL = [], [], [], []
    for d in b["draws"]:
        if d["lod"] or d["kind"] == "glass": continue
        v = a["vb"][a["ib"][d["first"]:d["first"] + d["count"]]]; ALL.append((v[:, :6].copy().view("<u2").reshape(-1, 3) / 65535 * np.array(b["size"]) + b["lo"]).reshape(-1, 3, 3))
        if not d.get("hero") or d["name"] == "wipers": continue
        T.append(ALL[-1]); U.append((v[:, 16:20].copy().view("<u2") / 65535).reshape(-1, 3, 2)); F.append(v[::3, 7])
    T, U, F = map(np.concatenate, (T, U, F)); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); dash = hero.tree(hero.dashboard(assets, meta["car"])); pictures, bad = [], 0
    side = np.abs(n[:, 0]) > .30 * np.linalg.norm(n, axis=1); wing = (F == hero.SCUTTLE) & side & (n[:, 0] * T[:, :, 0].mean(1) > 0) & (np.abs(T[:, :, 0]).max(1) > .62); every = hero.tree(np.concatenate(ALL)); free = [i for i in np.nonzero(wing)[0] if every.ray_cast(Vector(T[i].mean(0)) + Vector(n[i]).normalized() * .002, Vector((np.sign(T[i, :, 0].mean()), 0, 0)), 2)[0] is None]; shown = np.linalg.norm(n[free], axis=1).sum() / 2 * 1e4
    if shown > 5: print(meta["car"], "SCUTTLE ON THE OUTSIDE: %.0f square centimetres of door or wing" % shown); bad += 1000
    for e in EYES:
        e = np.array(e); k = ((e - T[:, 0]) * n).sum(1) > 0; t, u, flag, B, eye = T[k], U[k], F[k], hero.tree(T[k]), Vector(e); im = np.full((H, W, 3), (90, 130, 170), np.uint8); loose = np.zeros((H, W), bool)
        for j in range(H):
            for i in range(W):
                d = Vector(np.array((-.95 + 1.9 * i / W, 1.0, 1.10 - .50 * j / H)) - e); h, g = B.ray_cast(eye, d, 6), dash.ray_cast(eye, d, 6)
                if g[0] is not None and (h[0] is None or g[3] < h[3]): im[j, i] = (60, 60, 75); continue
                if h[0] is None: continue
                r = h[2]
                if flag[r] == hero.SCUTTLE: im[j, i] = (105, 105, 105); continue
                w = np.linalg.lstsq(np.r_[t[r].T, np.ones((1, 3))], np.r_[np.array(h[0]), 1], rcond=None)[0] @ u[r]; at = lambda p: p[min(int(w[1] * len(p)), len(p) - 1), min(int(w[0] * len(p)), len(p) - 1)]; im[j, i] = at(base)
                loose[j, i] = at(orm)[0] < 90 and h[0].y < .97 and abs(h[0].x) < .66
        for i, j in np.argwhere(loose.T):      # only what has the scuttle over it: the joint behind the bonnet is dark as well
            while j and loose[j, i]: j -= 1
            bad += (im[j, i] == 105).all()
        pictures.append(im)
    Image.fromarray(np.vstack(pictures)).save(out); print(meta["car"], "clean" if bad <= LIMIT else "SCRAPS", bad); sys.exit(int(bad > LIMIT))
