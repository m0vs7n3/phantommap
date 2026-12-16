"""PhantomMap reference fusion. Mirrors ios/PhantomMap/PlanFusion.swift.

Input: raw vertical-wall anchor footprints in floor coordinates (x, z) in metres.
Output: orthogonal, gap-closed, corner-snapped wall segments.
Standard library only so the evaluation is easy to reproduce.
"""
from __future__ import annotations

import math
from typing import Iterable


def _wrap_pi(a: float) -> float:
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def _length(s: dict) -> float:
    return math.hypot(s["bx"] - s["ax"], s["bz"] - s["az"])


def _dominant_axis(segs: list[dict], step_deg: float = 0.5) -> float:
    angles = [math.atan2(s["bz"] - s["az"], s["bx"] - s["ax"]) for s in segs]
    lengths = [_length(s) for s in segs]
    best_theta, best_score = 0.0, -1e30
    n = int(round(90.0 / step_deg))
    for i in range(n):
        theta = math.radians(i * step_deg)
        score = sum(w * math.cos(4.0 * (a - theta)) for a, w in zip(angles, lengths))
        if score > best_score:
            best_score, best_theta = score, theta
    return best_theta


def _extract(items: list[dict], is_u: bool, gap: float, offset_tol: float, min_len: float) -> list[dict]:
    if not items:
        return []
    items = sorted(items, key=lambda it: it["normal"])
    clusters: list[list[dict]] = []
    current: list[dict] = []
    mean = 0.0
    for it in items:
        w = max(it["t1"] - it["t0"], 0.05)
        if not current:
            current, mean = [it], it["normal"]
        elif abs(it["normal"] - mean) <= offset_tol:
            current.append(it)
            total = sum(max(x["t1"] - x["t0"], 0.05) for x in current)
            mean = sum(x["normal"] * max(x["t1"] - x["t0"], 0.05) for x in current) / total
        else:
            clusters.append(current)
            current, mean = [it], it["normal"]
    if current:
        clusters.append(current)

    out: list[dict] = []
    for cluster in clusters:
        total = sum(max(x["t1"] - x["t0"], 0.05) for x in cluster)
        line = sum(x["normal"] * max(x["t1"] - x["t0"], 0.05) for x in cluster) / total
        by_start = sorted(cluster, key=lambda x: x["t0"])
        runs: list[list[float]] = []
        for it in by_start:
            if runs and it["t0"] <= runs[-1][1] + gap:
                runs[-1][1] = max(runs[-1][1], it["t1"])
            else:
                runs.append([it["t0"], it["t1"]])
        for r0, r1 in runs:
            if r1 - r0 < min_len:
                continue
            overlap = [x for x in cluster if x["t0"] < r1 + 0.02 and x["t1"] > r0 - 0.02]
            out.append({
                "is_u": is_u,
                "line": line,
                "t0": r0,
                "t1": r1,
                "minY": min(x["minY"] for x in overlap),
                "maxY": max(x["maxY"] for x in overlap),
                "support": max(len(overlap), 1),
            })
    return out


def _snap_endpoint(t: float, line: float, want_u: bool, all_cands: list[dict], tol: float) -> float:
    best, best_d = None, 0.0
    for cand in all_cands:
        if cand["is_u"] != want_u:
            continue
        d = abs(cand["line"] - t)
        if d > tol:
            continue
        if cand["t0"] - tol <= line <= cand["t1"] + tol:
            if best is None or d < best_d:
                best, best_d = cand["line"], d
    return t if best is None else best


def fuse(
    raw: Iterable[dict],
    gap: float = 0.35,
    offset_tol: float = 0.15,
    min_len: float = 0.45,
    snap_tol: float = 0.45,
    snap: bool = True,
    reject_skew_deg: float = 15.0,
    reject_short_height: float = 0.80,
    reject_floating: float = 0.60,
) -> dict:
    """Fuse raw anchor footprints.

    Returns {"segments": [...], "axis_deg": float, "dropped": int}.
    Each segment has ax, az, bx, bz, minY, maxY, support.
    """
    raw = [dict(s) for s in raw if _length(s) >= 0.10]
    if not raw:
        return {"segments": [], "axis_deg": 0.0, "dropped": 0}

    theta = _dominant_axis(raw)
    c, s = math.cos(theta), math.sin(theta)

    kept = []
    dropped = 0
    for seg in raw:
        phi = math.atan2(seg["bz"] - seg["az"], seg["bx"] - seg["ax"])
        dev = _wrap_pi(4.0 * (phi - theta)) / 4.0  # deviation from nearest orthogonal axis, [-45, 45] deg
        h = seg.get("maxY", 2.4) - seg.get("minY", 0.0)
        bottom = seg.get("minY", 0.0)
        if abs(math.degrees(dev)) > reject_skew_deg:
            dropped += 1
            continue
        if h < reject_short_height or bottom > reject_floating:
            dropped += 1
            continue
        kept.append(seg)

    if not kept:
        return {"segments": [], "axis_deg": math.degrees(theta), "dropped": dropped}

    # Re-estimate axis on wall-like anchors only so diagonal furniture cannot pull the room axis.
    theta = _dominant_axis(kept)
    c, s = math.cos(theta), math.sin(theta)

    u_items, v_items = [], []
    for seg in kept:
        u0, v0 = seg["ax"] * c + seg["az"] * s, -seg["ax"] * s + seg["az"] * c
        u1, v1 = seg["bx"] * c + seg["bz"] * s, -seg["bx"] * s + seg["bz"] * c
        item = {"normal": 0.0, "t0": 0.0, "t1": 0.0, "minY": seg.get("minY", 0.0), "maxY": seg.get("maxY", 2.4)}
        if abs(u1 - u0) >= abs(v1 - v0):
            item.update(normal=(v0 + v1) / 2, t0=min(u0, u1), t1=max(u0, u1))
            u_items.append(item)
        else:
            item.update(normal=(u0 + u1) / 2, t0=min(v0, v1), t1=max(v0, v1))
            v_items.append(item)

    cands = _extract(u_items, True, gap, offset_tol, min_len) + _extract(v_items, False, gap, offset_tol, min_len)

    if snap and len(cands) > 1:
        for _ in range(2):
            snapshot = [dict(c) for c in cands]
            for cand in cands:
                a, b = cand["t0"], cand["t1"]
                if cand["is_u"]:
                    lo = _snap_endpoint(a, cand["line"], False, snapshot, snap_tol)
                    hi = _snap_endpoint(b, cand["line"], False, snapshot, snap_tol)
                else:
                    lo = _snap_endpoint(a, cand["line"], True, snapshot, snap_tol)
                    hi = _snap_endpoint(b, cand["line"], True, snapshot, snap_tol)
                cand["t0"], cand["t1"] = min(lo, hi), max(lo, hi)

    segments = []
    for cand in cands:
        if cand["t1"] - cand["t0"] < min_len:
            continue
        if cand["is_u"]:
            (u0, v0), (u1, v1) = (cand["t0"], cand["line"]), (cand["t1"], cand["line"])
        else:
            (u0, v0), (u1, v1) = (cand["line"], cand["t0"]), (cand["line"], cand["t1"])
        segments.append({
            "ax": u0 * c - v0 * s,
            "az": u0 * s + v0 * c,
            "bx": u1 * c - v1 * s,
            "bz": u1 * s + v1 * c,
            "minY": cand["minY"],
            "maxY": cand["maxY"],
            "support": cand["support"],
        })
    segments.sort(key=lambda x: -math.hypot(x["bx"] - x["ax"], x["bz"] - x["az"]))
    return {"segments": segments, "axis_deg": math.degrees(theta), "dropped": dropped}
