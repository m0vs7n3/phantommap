#!/usr/bin/env python3
"""Controlled simulation for PhantomMap.

Generates fragmented, noisy, partly missing vertical-plane anchors over known room
layouts, then compares raw ARKit-style footprints (B0) with grid/Manhattan fusion (M2).

This is a simulation study, NOT a phone measurement. It exists to test the fusion
logic under controlled missing walls, offset/orientation jitter, and non-wall anchors.
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
from pathlib import Path

from phantommap_core import fuse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIG = ROOT / "out" / "figures"
DATA.mkdir(exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)


def seg(ax, az, bx, bz, min_y=0.0, max_y=2.5):
    return {"ax": ax, "az": az, "bx": bx, "bz": bz, "minY": min_y, "maxY": max_y}


def rect_room(w, d, x0=0.0, z0=0.0):
    return [
        (seg(x0, z0, x0 + w, z0), (x0, z0, x0 + w, z0)),
        (seg(x0 + w, z0, x0 + w, z0 + d), (x0 + w, z0, x0 + w, z0 + d)),
        (seg(x0 + w, z0 + d, x0, z0 + d), (x0 + w, z0 + d, x0, z0 + d)),
        (seg(x0, z0 + d, x0, z0), (x0, z0 + d, x0, z0)),
    ]


def l_room(w, d, w1, d1):
    pts = [(0, 0), (w, 0), (w, d1), (w1, d1), (w1, d), (0, d)]
    walls = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        walls.append((seg(a[0], a[1], b[0], b[1]), (a[0], a[1], b[0], b[1])))
    return walls


def make_spaces(seed=7):
    rng = random.Random(seed)
    spaces = []
    for i in range(12):
        w, d = rng.uniform(3.2, 6.2), rng.uniform(2.8, 5.2)
        spaces.append({"id": f"R{i+1:02d}", "kind": "rect", "bbox": (w, d), "walls": rect_room(w, d), "miss": 0.08})
    for i in range(6):
        w, d = rng.uniform(5.2, 7.8), rng.uniform(4.6, 6.6)
        w1, d1 = rng.uniform(0.45 * w, 0.62 * w), rng.uniform(0.45 * d, 0.62 * d)
        spaces.append({"id": f"L{i+1:02d}", "kind": "L", "bbox": (w, d), "walls": l_room(w, d, w1, d1), "miss": 0.10})
    for i in range(6):
        w, d = rng.uniform(1.6, 2.2), rng.uniform(4.6, 7.2)
        spaces.append({"id": f"C{i+1:02d}", "kind": "corridor", "bbox": (w, d), "walls": rect_room(w, d), "miss": 0.18, "stress": True})
    return spaces


def noisy_anchor(wall, rng, stress=False, wall_bias=0.0):
    ax, az, bx, bz = wall["ax"], wall["az"], wall["bx"], wall["bz"]
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -uz, ux
    # partial sub-interval along the wall
    frac = rng.uniform(0.45, 0.82) if rng.random() < 0.5 else rng.uniform(0.28, 0.55)
    length = max(0.45, L * frac)
    center = rng.uniform(length / 2, L - length / 2) if L > length else L / 2
    u0, u1 = center - length / 2, center + length / 2
    sigma_off = 0.035 if stress else 0.022
    off = wall_bias + rng.gauss(0, sigma_off)
    sigma_ang = math.radians(2.6 if stress else 1.6)
    ang = rng.gauss(0, sigma_ang)
    # jitter endpoints along the wall
    u0 += rng.gauss(0, 0.025)
    u1 += rng.gauss(0, 0.025)
    p0 = (ax + ux * u0 + nx * off, az + uz * u0 + nz * off)
    p1 = (ax + ux * u1 + nx * off, az + uz * u1 + nz * off)
    mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(px, pz):
        dx, dz = px - mx, pz - mz
        return (mx + dx * ca - dz * sa, mz + dx * sa + dz * ca)
    p0, p1 = rot(*p0), rot(*p1)
    min_y = rng.uniform(0.0, 0.10)
    max_y = min_y + rng.uniform(2.15, 2.65)
    return seg(p0[0], p0[1], p1[0], p1[1], min_y, max_y)


def spurious_anchor(space, rng):
    w, d = space["bbox"]
    kind = rng.choice(["diagonal", "low", "floating"])
    cx, cz = rng.uniform(0.2 * w, 0.8 * w), rng.uniform(0.2 * d, 0.8 * d)
    L = rng.uniform(0.55, 1.35)
    if kind == "diagonal":
        ang = math.radians(rng.uniform(28, 62) + rng.choice([0, 90]))
        min_y, max_y = rng.uniform(0, 0.15), rng.uniform(0.85, 1.25)
    elif kind == "low":
        ang = math.radians(rng.choice([0, 90]))
        min_y, max_y = 0.0, rng.uniform(0.40, 0.72)
    else:
        ang = math.radians(rng.choice([0, 90]))
        min_y, max_y = rng.uniform(0.75, 1.10), rng.uniform(1.9, 2.4)
    dx, dz = math.cos(ang) * L / 2, math.sin(ang) * L / 2
    return seg(cx - dx, cz - dz, cx + dx, cz + dz, min_y, max_y)


def generate_session(space, rng):
    anchors = []
    stress = space.get("stress", False)
    for wall, _ in space["walls"]:
        if rng.random() < space["miss"]:
            continue
        k = rng.choices([1, 2, 3], weights=[0.32, 0.46, 0.22])[0]
        wall_bias = rng.gauss(0, 0.030)
        for _ in range(k):
            anchors.append(noisy_anchor(wall, rng, stress, wall_bias))
    n_sp = 0
    if rng.random() < (0.55 if not stress else 0.35):
        n_sp += 1
    if rng.random() < (0.25 if not stress else 0.15):
        n_sp += 1
    for _ in range(n_sp):
        anchors.append(spurious_anchor(space, rng))
    return anchors


# ---------- metrics ----------
def _sample(ax, az, bx, bz, n=25):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    return pts


def _pt_seg_dist(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    wx, wz = px - ax, pz - az
    c1 = vx * wx + vz * wz
    c2 = vx * vx + vz * vz
    if c2 <= 1e-12:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, c1 / c2))
    qx, qz = ax + t * vx, az + t * vz
    return math.hypot(px - qx, pz - qz)


def _angle_dev(a, b):
    d = abs(a - b) % math.pi
    d = min(d, math.pi - d)
    return math.degrees(d)


def _seg_angle(s):
    return math.atan2(s["bz"] - s["az"], s["bx"] - s["ax"])


def eval_plan(pred, gt_walls, bbox):
    if not pred:
        return {"dim_err_cm": 100 * math.hypot(*bbox), "width_err_cm": 100 * bbox[0], "depth_err_cm": 100 * bbox[1],
                "coverage": 0.0, "completeness": 0.0, "precision": 0.0, "extra_segments": 0.0,
                "orient_err_deg": 0.0, "matched": 0, "n_pred": 0}
    xs = [v for s in pred for v in (s["ax"], s["bx"])]
    zs = [v for s in pred for v in (s["az"], s["bz"])]
    pred_w, pred_d = max(xs) - min(xs), max(zs) - min(zs)
    gt_w, gt_d = bbox

    covs = []
    for wseg, _ in gt_walls:
        ax, az, bx, bz = wseg["ax"], wseg["az"], wseg["bx"], wseg["bz"]
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-6:
            covs.append(0.0)
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        bins = [False] * int(math.ceil(L / 0.01))  # 1 cm bins
        for s in pred:
            sl = math.hypot(s["bx"] - s["ax"], s["bz"] - s["az"])
            n = max(2, int(sl / 0.005) + 1)
            for (px, pz) in _sample(s["ax"], s["az"], s["bx"], s["bz"], n):
                # perpendicular distance to the infinite GT line, and projection within [0, L]
                dx, dz = px - ax, pz - az
                along = dx * ux + dz * uz
                perp = abs(dx * (-uz) + dz * ux)
                if perp <= 0.25 and -0.15 <= along <= L + 0.15:
                    bi = int(max(0.0, min(L, along)) / 0.01)
                    if 0 <= bi < len(bins):
                        bins[bi] = True
        covs.append(sum(bins) / len(bins))
    coverage = sum(covs) / len(covs)
    completeness = sum(1 for c in covs if c >= 0.80) / len(covs)

    # match each predicted segment to nearest GT wall by mean distance of samples
    matched, orient_errors = 0, []
    for s in pred:
        pts = _sample(s["ax"], s["az"], s["bx"], s["bz"], 7)
        best_d, best_wall = 1e9, None
        for wseg, _ in gt_walls:
            d = sum(_pt_seg_dist(px, pz, wseg["ax"], wseg["az"], wseg["bx"], wseg["bz"]) for px, pz in pts) / len(pts)
            if d < best_d:
                best_d, best_wall = d, wseg
        if best_d <= 0.25 and best_wall is not None:
            matched += 1
            orient_errors.append(_angle_dev(_seg_angle(s), _seg_angle(best_wall)))
    covered_walls = sum(1 for c in covs if c >= 0.50)
    extra = max(0, len(pred) - covered_walls)
    return {
        "dim_err_cm": 50 * (abs(pred_w - gt_w) + abs(pred_d - gt_d)),
        "width_err_cm": 100 * abs(pred_w - gt_w),
        "depth_err_cm": 100 * abs(pred_d - gt_d),
        "coverage": coverage,
        "completeness": completeness,
        "precision": matched / len(pred),
        "extra_segments": float(extra),
        "orient_err_deg": sum(orient_errors) / len(orient_errors) if orient_errors else 0.0,
        "matched": matched,
        "n_pred": len(pred),
    }


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def median(xs):
    return st.median(xs) if xs else 0.0


def summarize(rows, method):
    rs = [r[method] for r in rows]
    keys = ["dim_err_cm", "width_err_cm", "depth_err_cm", "coverage", "completeness", "precision", "extra_segments", "orient_err_deg", "n_pred"]
    return {k: {"mean": mean([r[k] for r in rs]), "median": median([r[k] for r in rs])} for k in keys}


def main():
    rng = random.Random(20261217)
    spaces = make_spaces()
    rows = []
    sessions_dump = []
    for space in spaces:
        for run in range(3):
            raw = generate_session(space, rng)
            res = fuse(raw)
            fused = res["segments"]
            # B0 raw: remove nothing. Same anchors, no fusion.
            b0 = eval_plan(raw, space["walls"], space["bbox"])
            m2 = eval_plan(fused, space["walls"], space["bbox"])
            row = {
                "space": space["id"], "kind": space["kind"], "run": run + 1,
                "gradient": "stress" if space.get("stress") else "development",
                "axis_deg": res["axis_deg"], "dropped": res["dropped"],
                "B0": b0, "M2": m2,
            }
            rows.append(row)
            if run == 1:
                sessions_dump.append({
                    "space": space["id"], "kind": space["kind"], "run": 1,
                    "bbox": list(space["bbox"]),
                    "gt_walls": [dict(w, id=i) for i, (w, _) in enumerate(space["walls"])],
                    "raw": raw, "fused": fused, "axis_deg": res["axis_deg"], "dropped": res["dropped"],
                })

    summary = {
        "n_sessions": len(rows),
        "n_spaces": len(spaces),
        "methods": {"B0_raw_arkit_anchors": summarize(rows, "B0"), "M2_phantommap_fusion": summarize(rows, "M2")},
        "by_kind": {},
    }
    for kind in ["rect", "L", "corridor"]:
        sub = [r for r in rows if r["kind"] == kind]
        summary["by_kind"][kind] = {
            "n": len(sub),
            "B0": summarize(sub, "B0"), "M2": summarize(sub, "M2"),
        }
    # paired deltas
    summary["paired_delta_M2_minus_B0"] = {
        "dim_err_cm_mean": mean([r["M2"]["dim_err_cm"] - r["B0"]["dim_err_cm"] for r in rows]),
        "coverage_mean": mean([r["M2"]["coverage"] - r["B0"]["coverage"] for r in rows]),
        "extra_segments_mean": mean([r["M2"]["extra_segments"] - r["B0"]["extra_segments"] for r in rows]),
        "orient_err_deg_mean": mean([r["M2"]["orient_err_deg"] - r["B0"]["orient_err_deg"] for r in rows]),
        "n_dim_better": sum(1 for r in rows if r["M2"]["dim_err_cm"] < r["B0"]["dim_err_cm"]),
        "n_dim_equal": sum(1 for r in rows if abs(r["M2"]["dim_err_cm"] - r["B0"]["dim_err_cm"]) < 0.01),
    }
    (DATA / "sim_results.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    (DATA / "sim_sessions.json").write_text(json.dumps(sessions_dump, indent=2))

    # markdown summary
    lines = []
    lines.append(f"Simulated sessions: {summary['n_sessions']} ({summary['n_spaces']} spaces x 3 runs)")
    lines.append("")
    lines.append("| Method | Dim err (cm, mean) | Dim err (cm, median) | Width err | Depth err | Coverage | Complete walls | Precision | Extra segs | Orient err (deg) | Pred segs |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for m, label in [("B0_raw_arkit_anchors", "B0 raw ARKit anchors"), ("M2_phantommap_fusion", "M2 PhantomMap fusion")]:
        s = summary["methods"][m]
        lines.append("| {} | {:.1f} | {:.1f} | {:.1f} | {:.1f} | {:.1%} | {:.1%} | {:.1%} | {:.2f} | {:.2f} | {:.1f} |".format(
            label, s["dim_err_cm"]["mean"], s["dim_err_cm"]["median"], s["width_err_cm"]["mean"], s["depth_err_cm"]["mean"],
            s["coverage"]["mean"], s["completeness"]["mean"], s["precision"]["mean"], s["extra_segments"]["mean"],
            s["orient_err_deg"]["mean"], s["n_pred"]["mean"]))
    lines.append("")
    for kind in ["rect", "L", "corridor"]:
        bk = summary["by_kind"][kind]
        lines.append(f"- {kind} (n={bk['n']}): dim err B0 {bk['B0']['dim_err_cm']['mean']:.1f} cm -> M2 {bk['M2']['dim_err_cm']['mean']:.1f} cm; coverage {bk['B0']['coverage']['mean']:.1%} -> {bk['M2']['coverage']['mean']:.1%}; extra segs {bk['B0']['extra_segments']['mean']:.2f} -> {bk['M2']['extra_segments']['mean']:.2f}")
    pd = summary["paired_delta_M2_minus_B0"]
    lines.append("")
    lines.append(f"Paired: M2 better dimension error in {pd['n_dim_better']}/{len(rows)} sessions, equal in {pd['n_dim_equal']}. Mean delta dim err {pd['dim_err_cm_mean']:+.1f} cm, coverage {pd['coverage_mean']:+.1%}, extra segments {pd['extra_segments_mean']:+.2f}, orientation {pd['orient_err_deg_mean']:+.2f} deg.")
    (DATA / "sim_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
