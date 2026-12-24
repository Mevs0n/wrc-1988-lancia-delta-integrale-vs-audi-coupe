"""Lays the low plants of a finished road on its slopes (plants.lie) without throwing the dice again: only their tilt in scatter.pack changes.   STAGE=… DEM=… BUILD_DIR=… OUT=public/assets/… python3 pipeline/tracks/relie.py"""
import os, subprocess
import numpy as np
from plants import BUILD, HERE, LIE, OUT, TAU, lie
from pack import read_pack, write_pack

f, t = os.path.join(OUT, "scatter.pack"), os.path.join(BUILD, "relie.raw"); subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f, t], check=True); m, a = read_pack(t); W = np.array(a["inst"]).reshape(-1, 16).copy().view(np.uint32); tilt = m["tilt"]
for q in m["classes"]:
    if q["name"] not in LIE or q.get("lies"): continue
    k = slice(q["first"], q["first"] + q["count"]); w = W[k]; p = w[:, :3].copy().view(np.float32).astype(float); old = q["tilt"]; rot = np.stack([((w[:, 3] >> 16 & 15).astype(float) - 8) * old, ((w[:, 3] >> 20 & 15).astype(float) - 8) * old, (w[:, 3] & 255) / 256 * TAU], 1)
    rot = lie(q["name"], p, rot); u = round(float(max(np.percentile(np.abs(rot[:, :2]), 99.5) / 7.4, .008)), 4); tx, ty = (np.clip(np.round(rot[:, i] / u) + 8, 0, 15).astype(np.uint32) for i in (0, 1)); w[:, 3] = w[:, 3] & 0xff00ffff | tx << 16 | ty << 20; q["tilt"] = u; q["lies"] = True
    for v in q["variants"]: tilt[v] = u
    print(f"{q['name']:12s}{q['count']:8d}  step {old} -> {u}")
write_pack(t, m, dict(inst=W.view(np.uint8).reshape(-1, 16), sd=np.array(a["sd"])), dict(inst="vertex", sd="vertex")); subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), t, f], check=True)
