"""Width of the pillar beside the windscreen, along its whole length: from the edge of the windscreen to the edge of the door window, over the skin.
    python pipeline/cars80/pillar.py out/golf/n.pack ...        # not squeezed; prints the widths from the foot to the head in mm and says NO where the pillar pinches.
The pillar of a real car is a bar that grows wide only where it runs into the roof. 32 mm of the width lie under the seal and the frame: at 45 mm hardly any paint was left, and it looked pinched."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")); import pack

EVEN = .80          # narrowest against widest place of the bar
NARROW = dict(delta=.035, hf4wd=.035)          # metres from glass to glass; 65 mm for the rest: photos of the real cars give 80 to 90, the finished model of the M3 has 71, the pinched ones had 34 to 50. The Lancias: thin black pillar, laid over a photo of 1987


def edge(meta, a, name):
    """Open edges of the outside of a pane of the right side: (n, 2, 3)."""
    n = next(n for n in meta["nodes"] if n["name"] == "body"); d = next(d for d in n["draws"] if d.get("name") == name and d["lod"] == 0); i = a["ib"][d["first"]:d["first"] + d["count"]]
    P = a["vb"][i][:, :6].copy().view("<u2").reshape(-1, 3) / 65535 * np.array(n["size"]) + n["lo"]; key, at = np.unique(P.round(4), axis=0, return_inverse=True); F = at.reshape(-1, 3); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); return key[u[c == 1]]


def near(p, E):
    """Distance from each point to the nearest of the edges."""
    a, d = E[:, 0], E[:, 1] - E[:, 0]; t = np.clip(((p[:, None] - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1); return np.linalg.norm(p[:, None] - a - d * t[..., None], axis=-1).min(1)


def widths(path, n=15):
    meta, a = pack.read_pack(path); names = [d.get("name") for q in meta["nodes"] if q["name"] == "body" for d in q["draws"]]; W = edge(meta, a, "glass_front"); D = edge(meta, a, "glass_door_r")
    # along the edge of the windscreen at the side, evenly over its height
    m = W.mean(1); lo, hi = W[..., 2].min(), W[..., 2].max(); z = np.linspace(lo + .10 * (hi - lo), hi - .06 * (hi - lo), n); p = []
    for v in z:
        k = (W[:, 0, 2] - v) * (W[:, 1, 2] - v) <= 0; q = W[k]; t = (v - q[:, 0, 2]) / np.where(q[:, 1, 2] == q[:, 0, 2], 1, q[:, 1, 2] - q[:, 0, 2]); q = q[:, 0] + (q[:, 1] - q[:, 0]) * t[:, None]; p.append(q[q[:, 0].argmax()])
    return z, near(np.array(p), D)


def judge(car, w):
    """→ (narrowest, widest place of the bar, whether it is right). The lowest part, where the black corner with the mirror stands between the panes, does not count. At the head, by the round corners, it may be wider than the bar but nowhere narrower."""
    i = next((k for k in range(len(w) - 1) if w[k] - w[k + 1] < .004), 0); b = w[i:int(len(w) * .8)]; return w[i:].min(), b.max(), w[i:].min() >= NARROW.get(car, .065) and b.min() >= EVEN * b.max()


if __name__ == "__main__":
    bad = 0
    for f in sys.argv[1:]: c = os.path.basename(os.path.dirname(f)); z, w = widths(f); lo, hi, ok = judge(c, w); bad += not ok; print(f"{c:9s}", "ok " if ok else "NO ", f"bar {1000 * lo:.0f} to {1000 * hi:.0f} mm |", " ".join(f"{1000 * v:.0f}" for v in w))
    print("all pillars straight" if not bad else f"{bad} cars with a pinched pillar"); sys.exit(bad > 0)
