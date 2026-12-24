"""Takes the engraved name and the places of the buttons off the spokes of the steering wheel: they are in the normals and in the baked light. Used by cabin.py; alone: python spokes.py"""
import numpy as np
from scipy import ndimage as nd
BOXES = [(982, 1436, 1036, 1546), (708, 776, 830, 852), (1240, 776, 1360, 852)]                         # x0, y0, x1, y1 in the picture of 2048


def engraved(picture, save):
    n = picture("wheel_nrm"); area = np.zeros(n.shape[:2], bool)
    for x0, y0, x1, y1 in BOXES: area[y0:y1, x0:x1] = True
    ink = nd.binary_dilation(area & (nd.minimum_filter(n[..., 2], 3) < 238), iterations=5) & nd.binary_dilation(area, iterations=3)
    y, x = np.mgrid[:n.shape[0], :n.shape[1]]
    for cx, cy in ((748, 813), (1319, 813)): ink |= np.hypot(x - cx, y - cy) < 48                       # the shade that lay under the two buttons
    for name in ["wheel_nrm", "wheel_fill"] + ["wheel_prt%d" % k for k in range(8)]:
        a = picture(name); k = a.shape[0] / 2048; m = ink if k == 1 else nd.zoom(ink.astype(np.uint8), k, order=0, grid_mode=True, mode="nearest") > 0
        q = nd.distance_transform_edt(m, return_distances=False, return_indices=True); b = a[q[0], q[1]].astype(np.float32); b = nd.uniform_filter(b, (5, 5, 0)); a[m] = np.round(b[m]).astype(np.uint8); save(name, a, 92)


if __name__ == "__main__":
    import os; from PIL import Image; SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/assets/car")
    def save(n, a, q): Image.fromarray(a).save(os.path.join(SRC, "period", n + ".avif"), quality=q, subsampling="4:4:4", speed=7)
    engraved(lambda n: np.array(Image.open(os.path.join(SRC, n + ".avif")).convert("RGB")), save)
