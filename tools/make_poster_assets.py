#!/usr/bin/env python3
"""Poster-specific assets: large plan panels and QR code."""
import json, math, sys
from pathlib import Path
import segno

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "out" / "figures"
sys.path.insert(0, str(ROOT / "tools"))
import simulate_eval as se

INK, PAPER, ORANGE, TEAL, MUTED, GRID = "#101820", "#F2EDE2", "#E86833", "#1C7C7A", "#6B7280", "#D9D2C3"
FONT = "Inter, Helvetica Neue, Arial, sans-serif"
MONO = "IBM Plex Mono, Menlo, monospace"

sessions = json.loads((ROOT / "data" / "sim_sessions.json").read_text())
rows = json.loads((ROOT / "data" / "sim_results.json").read_text())["rows"]
sess = next(s for s in sessions if s["space"] == "L03")
row = next(r for r in rows if r["space"] == "L03" and r["run"] == 2)
gt_x = [v for g in sess["gt_walls"] for v in (g["ax"], g["bx"])]
gt_z = [v for g in sess["gt_walls"] for v in (g["az"], g["bz"])]
b = (min(gt_x) - 0.45, max(gt_x) + 0.45, min(gt_z) - 0.45, max(gt_z) + 0.45)


def plan_svg(segs, solid, title, metric_key, W=1000, H=680):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
           f'<rect width="{W}" height="{H}" fill="#F7F3EA"/>']
    left, top, right, bottom = 46, 94, W - 46, H - 106
    spanx, spanz = b[1] - b[0], b[3] - b[2]
    sc = min((right - left) / spanx, (bottom - top) / spanz)
    cx = (left + right) / 2 - (b[0] + b[1]) / 2 * sc
    cy = (top + bottom) / 2 - (b[2] + b[3]) / 2 * sc
    X = lambda x: cx + x * sc
    Z = lambda z: cy + z * sc
    out.append(f'<text x="46" y="48" font-family="{MONO}" font-size="21" font-weight="700" letter-spacing="1.8" fill="{ORANGE}">{title}</text>')
    # grid
    for gx in range(int(b[0] / 0.5) - 1, int(b[1] / 0.5) + 2):
        out.append(f'<line x1="{X(gx*0.5):.1f}" y1="{top-10}" x2="{X(gx*0.5):.1f}" y2="{bottom+10}" stroke="{INK}" stroke-opacity=".06"/>')
    for gz in range(int(b[2] / 0.5) - 1, int(b[3] / 0.5) + 2):
        out.append(f'<line x1="{left-10}" y1="{Z(gz*0.5):.1f}" x2="{right+10}" y2="{Z(gz*0.5):.1f}" stroke="{INK}" stroke-opacity=".06"/>')
    for gtw in sess["gt_walls"]:
        out.append(f'<line x1="{X(gtw["ax"]):.1f}" y1="{Z(gtw["az"]):.1f}" x2="{X(gtw["bx"]):.1f}" y2="{Z(gtw["bz"]):.1f}" stroke="{TEAL}" stroke-width="4" stroke-dasharray="4 9" stroke-opacity=".85"/>')
    for s in segs:
        if solid:
            out.append(f'<line x1="{X(s["ax"]):.1f}" y1="{Z(s["az"]):.1f}" x2="{X(s["bx"]):.1f}" y2="{Z(s["bz"]):.1f}" stroke="{INK}" stroke-width="11" stroke-linecap="square"/>')
        else:
            out.append(f'<line x1="{X(s["ax"]):.1f}" y1="{Z(s["az"]):.1f}" x2="{X(s["bx"]):.1f}" y2="{Z(s["bz"]):.1f}" stroke="{MUTED}" stroke-width="10" stroke-dasharray="18 13"/>')
    p = row[metric_key]
    out.append(f'<text x="46" y="{H-54}" font-family="{MONO}" font-size="19" fill="{INK}">dim err {p["dim_err_cm"]:.1f} cm · extra segments {int(p["extra_segments"])} · cover {p["coverage"]*100:.0f}%</text>')
    out.append(f'<text x="46" y="{H-24}" font-family="{MONO}" font-size="15" fill="{MUTED}">teal dotted = ground truth · predicted = {"solid ink" if solid else "grey dashes"} · synthetic</text>')
    out.append("</svg>")
    return "".join(out)


(FIG / "poster_raw.svg").write_text(plan_svg(sess["raw"], False, "B0 · RAW ARKIT-STYLE ANCHORS", "B0"))
(FIG / "poster_fused.svg").write_text(plan_svg(sess["fused"], True, "M2 · PHANTOMMAP FUSION", "M2"))

qr = segno.make("https://github.com/m0vs7n3/phantommap", error="m")
qr.save(str(FIG / "qr_repo.svg"), kind="svg", scale=10, border=1, dark="#101820", light="#F2EDE2", xmldecl=False, svgns=True)
print("poster assets ready")
