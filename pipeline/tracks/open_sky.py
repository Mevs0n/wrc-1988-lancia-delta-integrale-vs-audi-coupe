"""Takes the painted ridge of an early road out of its sky, once the road has a real horizon (far.py): from the top of the ridge down to the level of the eye the clear sky goes on. The light of the road was baked with the ridge and stays.

    BUILD_DIR=… python3 pipeline/tracks/open_sky.py public/assets/rac 9          9 = degrees above the horizon where the sky is clean all around"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../lib"))
from pack import read_pack, write_pack
from scipy.ndimage import gaussian_filter1d

f, t = os.path.join(sys.argv[1], "sky/sky.pack"), os.path.join(os.environ["BUILD_DIR"], "sky.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f, t], check=True); m, a = read_pack(t); h, w = m["height"], m["width"]
q = np.array(a["rgb9e5"]).copy().view(np.uint32).reshape(h, w); s = 2.0 ** ((q >> 27).astype(int) - 24)[..., None]; c = np.stack([q & 511, q >> 9 & 511, q >> 18 & 511], -1) * s
top, level = int(h / 2 - float(sys.argv[2]) / 180 * h), h // 2 + 2; edge = gaussian_filter1d(c[top - 3:top].mean(0), 6, axis=0, mode="wrap"); slope = gaussian_filter1d((c[top - 3:top].mean(0) - c[top - 27:top - 24].mean(0)) / 24, 6, axis=0, mode="wrap")
k = np.arange(level - top)[:, None, None]; c[top:level] = edge + slope * 20 * (1 - np.exp(-k / 20))          # the last colours of the sky, still growing paler for a while
e = np.clip(np.floor(np.log2(np.maximum(c.max(-1), 1e-9))) + 1, -15, 16); s = 2.0 ** (e - 9); v = np.round(c / s[..., None]).astype(np.uint32); over = v.max(-1) > 511; e = e + over; v = np.where(over[..., None], np.round(c / (2 * s[..., None])).astype(np.uint32), v)
new = v[..., 0] | v[..., 1] << 9 | v[..., 2] << 18 | (e + 15).astype(np.uint32) << 27; q[top:level] = new[top:level]; m["note"] += "; ridge taken out (open_sky.py)"
write_pack(t, m, dict(rgb9e5=q, sh=np.array(a["sh"]), sh_up=np.array(a["sh_up"])), dict(rgb9e5="texture")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, f], check=True)
