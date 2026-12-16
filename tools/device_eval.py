#!/usr/bin/env python3
"""Evaluate real PhantomMap device sessions against tape measurements.

Usage:
  python3 tools/device_eval.py <scans_dir> <ground_truth.json> [labels.json] [--out results.md]

<scans_dir>        directory containing <session-id>/session.json folders
<ground_truth.json> {"rooms": [{"id": "roomA", "width_m": 3.42, "depth_m": 4.18, "height_m": 2.70, "condition": "..."}]}
labels.json        optional {"<session-id>": {"room": "roomA", "run": 1, "space": "..."}}
                   If omitted, a session folder named roomA_run1 is matched by prefix before "_".

For each session the room's width/depth are compared to the plan extents in the room's
dominant axes.  The axis is estimated from the fused plan (and reused for raw), because
ARKit world axes are arbitrary.  This is a small pilot evaluator, not a benchmark suite.
"""
from __future__ import annotations

import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phantommap_core import fuse


def load_sessions(root: Path):
    out = []
    for p in sorted(root.rglob("session.json")):
        try:
            d = json.loads(p.read_text())
        except Exception as e:
            print("skip", p, e)
            continue
        if "rawAnchors" in d and "fusedSegments" in d:
            out.append((p.parent.name, d))
    return out


def extents(segs, axis_deg):
    if not segs:
        return 0.0, 0.0
    th = math.radians(axis_deg)
    c, s = math.cos(th), math.sin(th)
    us, vs = [], []
    for seg in segs:
        for x, z in ((seg["ax"], seg["az"]), (seg["bx"], seg["bz"])):
            us.append(x * c + z * s)
            vs.append(-x * s + z * c)
    return max(us) - min(us), max(vs) - min(vs)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    scans = Path(sys.argv[1])
    gt = json.loads(Path(sys.argv[2]).read_text())
    rooms = {r["id"]: r for r in gt.get("rooms", [])}
    labels = {}
    if len(sys.argv) > 3 and not sys.argv[3].startswith("--") and Path(sys.argv[3]).exists():
        labels = json.loads(Path(sys.argv[3]).read_text())
    sessions = load_sessions(scans)
    if not sessions:
        print("No session.json found under", scans)
        sys.exit(2)

    rows = []
    for name, d in sessions:
        lab = labels.get(d.get("sessionID", ""), {}) or labels.get(name, {})
        room_id = lab.get("room")
        if not room_id:
            for rid in rooms:
                if name.startswith(rid + "_") or name == rid:
                    room_id = rid
                    break
        if room_id not in rooms:
            print("skip (no room label):", name)
            continue
        room = rooms[room_id]
        fused = d["fusedSegments"]
        raw = d["rawAnchors"]
        axis = d.get("stats", {}).get("axisDeg", 0.0)
        if fused:
            # use the fusion's reported axis; recompute if stats missing
            axis = d.get("stats", {}).get("axisDeg", axis)
        fw, fd = extents(fused, axis)
        rw, rd = extents(raw, axis)
        # axis is mod 90 deg; width/depth orientation may be swapped relative to tape labels.
        # Match the assignment (fw->width, fd->depth) or swapped, whichever is closer.
        def err(w, dd):
            return abs(w - room["width_m"]) * 100.0, abs(dd - room["depth_m"]) * 100.0
        f1, f2 = err(fw, fd), err(fd, fw)
        r1, r2 = err(rw, rd), err(rd, rw)
        if sum(f2) < sum(f1):
            f1 = f2
            r1 = r2
        for method, (we, de), segs in (("B0_raw", r1, raw), ("M2_fused", f1, fused)):
            rows.append({
                "session": name, "room": room_id, "run": lab.get("run", ""),
                "method": method, "width_err_cm": we, "depth_err_cm": de,
                "dim_err_cm": (we + de) / 2.0, "n_segments": len(segs),
                "axis_deg": axis, "duration_s": d.get("stats", {}).get("durationSec", 0.0),
            })

    if not rows:
        print("No labelled sessions matched ground truth.")
        sys.exit(2)

    def agg(method):
        rs = [r for r in rows if r["method"] == method]
        return {
            "n": len(rs),
            "dim_err_mean": sum(r["dim_err_cm"] for r in rs) / len(rs),
            "dim_err_median": st.median([r["dim_err_cm"] for r in rs]),
            "width_err_mean": sum(r["width_err_cm"] for r in rs) / len(rs),
            "depth_err_mean": sum(r["depth_err_cm"] for r in rs) / len(rs),
            "segments_mean": sum(r["n_segments"] for r in rs) / len(rs),
        }

    out = {"n_sessions": len({r["session"] for r in rows}), "B0_raw": agg("B0_raw"), "M2_fused": agg("M2_fused"), "rows": rows}
    md = ["# Device pilot results", "", f"Sessions evaluated: {out['n_sessions']}", "",
          "| Method | n | Dim err mean (cm) | Dim err median (cm) | Width err (cm) | Depth err (cm) | Segments |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for m, lab in (("B0_raw", "B0 raw ARKit anchors"), ("M2_fused", "M2 PhantomMap fusion")):
        a = out[m]
        md.append(f"| {lab} | {a['n']} | {a['dim_err_mean']:.1f} | {a['dim_err_median']:.1f} | {a['width_err_mean']:.1f} | {a['depth_err_mean']:.1f} | {a['segments_mean']:.1f} |")
    md += ["", "Real-device pilot against tape measurements. Small n; descriptive only. Raw and fused plans come from the same capture.", ""]
    (scans / "device_results.json").write_text(json.dumps(out, indent=2))
    text = "\n".join(md)
    (scans / "device_results.md").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
