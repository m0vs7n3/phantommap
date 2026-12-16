#!/usr/bin/env python3
"""Build a synthetic replay timeline for the web replay and poster figures."""
import json
import math
from pathlib import Path
from phantommap_core import fuse

ROOT = Path(__file__).resolve().parent.parent
ss = json.loads((ROOT / "data" / "sim_sessions.json").read_text())
space_id = "R03"
s = next(x for x in ss if x["space"] == space_id)
w, d = s["bbox"]

# walking loop, inset from the walls
inset = 0.65
corners = [(inset, inset), (w - inset, inset), (w - inset, d - inset), (inset, d - inset), (inset, inset)]
# resample loop at 0.10 m spacing
pts = []
for i in range(len(corners) - 1):
    ax, az = corners[i]
    bx, bz = corners[i + 1]
    L = math.hypot(bx - ax, bz - az)
    n = max(2, int(L / 0.10))
    for j in range(n):
        t = j / n
        pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
pts.append(corners[-1])
duration = 44.0
raw = s["raw"]
# order anchors around the room so the sketch fills in like a walk
cx, cz = w / 2, d / 2
raw_sorted = sorted(raw, key=lambda a: math.atan2((a["az"] + a["bz"]) / 2 - cz, (a["ax"] + a["bx"]) / 2 - cx))
times = [5.0 + i * (30.0 / max(1, len(raw_sorted) - 1)) for i in range(len(raw_sorted))]
timed = [dict(a, t=round(t, 2)) for a, t in zip(raw_sorted, times)]

steps = []
N = 88
for k in range(N + 1):
    t = duration * k / N
    idx = min(len(pts) - 1, int(k * (len(pts) - 1) / N))
    path = [{"x": round(pts[i][0], 3), "z": round(pts[i][1], 3)} for i in range(idx + 1)]
    raw_now = [a for a in timed if a["t"] <= t]
    fused_now = fuse(raw_now)["segments"] if raw_now else []
    steps.append({
        "t": round(t, 2),
        "path": path,
        "raw": [{"ax": a["ax"], "az": a["az"], "bx": a["bx"], "bz": a["bz"]} for a in raw_now],
        "fused": [{"ax": a["ax"], "az": a["az"], "bx": a["bx"], "bz": a["bz"]} for a in fused_now],
    })

out = {
    "label": "SYNTHETIC REPLAY · Room R03",
    "space": space_id, "bbox": [w, d], "duration": duration,
    "gt": [{"ax": x["ax"], "az": x["az"], "bx": x["bx"], "bz": x["bz"]} for x in [g for g in s["gt_walls"]]],
    "timed_anchors": sorted([{k: v for k, v in a.items() if k in ("ax", "az", "bx", "bz", "t")} for a in timed], key=lambda a: a["t"]),
    "steps": steps,
    "final_axis_deg": fuse(raw)["axis_deg"],
}
(ROOT / "web" / "demo_session.json").write_text(json.dumps(out))
print("wrote web/demo_session.json", space_id, "raw", len(raw), "fused", len(fuse(raw)["segments"]), "steps", len(steps))
