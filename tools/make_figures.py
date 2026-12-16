#!/usr/bin/env python3
"""Generate paper/poster SVG figures from the simulation outputs."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simulate_eval as se

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "out" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
res = json.loads((ROOT / "data" / "sim_results.json").read_text())
summary, rows = res["summary"], res["rows"]
sessions = json.loads((ROOT / "data" / "sim_sessions.json").read_text())

INK = "#101820"
PAPER = "#F2EDE2"
ORANGE = "#E86A33"
TEAL = "#1C7C7A"
MUTED = "#6B7280"
GRID = "#D9D2C3"
FONT = "Inter, Helvetica Neue, Arial, sans-serif"
MONO = "IBM Plex Mono, Menlo, monospace"


def svg_open(w, h, bg=PAPER, extra=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}"><rect width="{w}" height="{h}" fill="{bg}"/>{extra}'


def panel_bars(x, y, w, h, title, b0, m2, unit="", maxv=None, fmt="{:.1f}", higher_better=False):
    out = []
    out.append(f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="11" font-weight="700" fill="{INK}" letter-spacing="1.2">{title}</text>')
    mx = maxv if maxv is not None else max(b0, m2) * 1.25
    mx = mx or 1
    base_y = y + 30 + h
    # grid
    for i in range(4):
        gy = base_y - h * i / 3
        out.append(f'<line x1="{x}" y1="{gy:.1f}" x2="{x+w}" y2="{gy:.1f}" stroke="{GRID}" stroke-width="1"/>')
    bw = w * 0.26
    for j, (val, col, lbl) in enumerate([(b0, "#A8A29A", "B0 raw"), (m2, INK, "M2 fused")]):
        bh = h * min(val / mx, 1.0)
        bx = x + w * (0.18 + j * 0.42)
        out.append(f'<rect x="{bx:.1f}" y="{base_y-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
        out.append(f'<text x="{bx+bw/2:.1f}" y="{base_y-bh-8:.1f}" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{INK}">{fmt.format(val)}{unit}</text>')
    out.append(f'<text x="{x+w*0.18+bw/2:.1f}" y="{base_y+18}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{MUTED}">B0 RAW</text>')
    out.append(f'<text x="{x+w*0.60+bw/2:.1f}" y="{base_y+18}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{MUTED}">M2 FUSED</text>')
    return "".join(out)


# ---------- results figure ----------
sB, sM = summary["methods"]["B0_raw_arkit_anchors"], summary["methods"]["M2_phantommap_fusion"]
w, h = 1320, 520
g = [svg_open(w, h)]
g.append(f'<text x="44" y="42" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.6" fill="{ORANGE}">CONTROLLED SIMULATION · 24 SPACES × 3 RUNS = 72 SESSIONS</text>')
g.append(f'<text x="44" y="78" font-size="27" font-weight="700" fill="{INK}" letter-spacing="-0.3">Fusion removes fragment clutter; metric gain is modest and stress-limited</text>')
panels = [
    ("DIMENSION ERROR · MEAN / MEDIAN", sB["dim_err_cm"]["mean"], sM["dim_err_cm"]["mean"], " cm", 20, "{:.1f}"),
    ("EXTRA SEGMENTS / SESSION", sB["extra_segments"]["mean"], sM["extra_segments"]["mean"], "", 7, "{:.2f}"),
    ("ORIENTATION ERROR", sB["orient_err_deg"]["mean"], sM["orient_err_deg"]["mean"], "°", 2.5, "{:.2f}"),
    ("WALL COVERAGE", sB["coverage"]["mean"] * 100, sM["coverage"]["mean"] * 100, "%", 100, "{:.1f}"),
]
for i, (title, b0, m2, unit, maxv, fmt) in enumerate(panels):
    g.append(panel_bars(44 + i * 318, 122, 270, 240, title, b0, m2, unit, maxv, fmt))
g.append(f'<line x1="44" y1="438" x2="{w-44}" y2="438" stroke="{INK}" stroke-opacity=".18"/>')
g.append(f'<text x="44" y="466" font-family="{MONO}" font-size="11" fill="{MUTED}">Median dimension error falls from {sB["dim_err_cm"]["median"]:.1f} cm to {sM["dim_err_cm"]["median"]:.1f} cm. M2 improves dimension error in {summary["paired_delta_M2_minus_B0"]["n_dim_better"]}/{summary["n_sessions"]} sessions.</text>')
g.append(f'<text x="44" y="490" font-family="{MONO}" font-size="10.5" fill="{MUTED}">Simulation only; not a phone capture. Ground truth is synthetic; anchors carry partial coverage, 8–18% missing walls, 1.6–2.6° angle jitter, 2.2–3.5 cm offset jitter and non-wall anchors.</text>')
g.append("</svg>")
(FIG / "fig_results.svg").write_text("".join(g))

# ---------- by kind ----------
kinds = [("rect", "Rectangular rooms (dev)"), ("L", "L-shaped rooms (dev)"), ("corridor", "Corridors (held-out stress)")]
w, h = 1080, 390
g = [svg_open(w, h)]
g.append(f'<text x="44" y="40" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.6" fill="{ORANGE}">WHERE IT HOLDS AND WHERE IT BREAKS</text>')
g.append(f'<text x="44" y="74" font-size="25" font-weight="700" fill="{INK}">Corridors remain the weak spot: missing walls dominate geometry error</text>')
maxv = 20
for i, (k, label) in enumerate(kinds):
    bk = summary["by_kind"][k]
    g.append(panel_bars(44 + i * 340, 118, 295, 190, label.upper(), bk["B0"]["dim_err_cm"]["mean"], bk["M2"]["dim_err_cm"]["mean"], " cm", maxv, "{:.1f}"))
    g.append(f'<text x="{44+i*340}" y="364" font-family="{MONO}" font-size="10" fill="{MUTED}">n={bk["n"]} · coverage {bk["M2"]["coverage"]["mean"]*100:.0f}% · extra segs {bk["B0"]["extra_segments"]["mean"]:.1f}→{bk["M2"]["extra_segments"]["mean"]:.1f}</text>')
g.append("</svg>")
(FIG / "fig_by_kind.svg").write_text("".join(g))

# ---------- plan example (L03 run 2) ----------
sid = "L03"
sess = next(s for s in sessions if s["space"] == sid)
row = next(r for r in rows if r["space"] == sid and r["run"] == 2)
gt_walls = [(g, None) for g in sess["gt_walls"]]
gt_x = [v for g in sess["gt_walls"] for v in (g["ax"], g["bx"])]
gt_z = [v for g in sess["gt_walls"] for v in (g["az"], g["bz"])]
b = (min(gt_x) - 0.45, max(gt_x) + 0.45, min(gt_z) - 0.45, max(gt_z) + 0.45)


def plan_panel(ox, oy, pw, ph, segs, title, metrics, solid=False):
    out = []
    spanx, spanz = b[1] - b[0], b[3] - b[2]
    sc = min((pw - 40) / spanx, (ph - 86) / spanz)
    cx = ox + pw / 2 - (b[0] + b[1]) / 2 * sc
    cy = oy + 46 + (ph - 86) / 2 - (b[2] + b[3]) / 2 * sc
    X = lambda x: cx + x * sc
    Z = lambda z: cy + z * sc
    out.append(f'<rect x="{ox}" y="{oy}" width="{pw}" height="{ph}" fill="#F7F3EA" stroke="{INK}" stroke-opacity=".14"/>')
    out.append(f'<text x="{ox+18}" y="{oy+28}" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.2" fill="{INK}">{title}</text>')
    # grid
    for gx in range(int(b[0] / 0.5) - 1, int(b[1] / 0.5) + 2):
        out.append(f'<line x1="{X(gx*0.5):.1f}" y1="{oy+40}" x2="{X(gx*0.5):.1f}" y2="{oy+ph-34}" stroke="{INK}" stroke-opacity=".055"/>')
    for gz in range(int(b[2] / 0.5) - 1, int(b[3] / 0.5) + 2):
        out.append(f'<line x1="{ox+10}" y1="{Z(gz*0.5):.1f}" x2="{ox+pw-10}" y2="{Z(gz*0.5):.1f}" stroke="{INK}" stroke-opacity=".055"/>')
    # ground truth
    for gtw in sess["gt_walls"]:
        out.append(f'<line x1="{X(gtw["ax"]):.1f}" y1="{Z(gtw["az"]):.1f}" x2="{X(gtw["bx"]):.1f}" y2="{Z(gtw["bz"]):.1f}" stroke="{TEAL}" stroke-width="3" stroke-dasharray="3 7" stroke-opacity=".8"/>')
    # predicted
    for s in segs:
        if solid:
            out.append(f'<line x1="{X(s["ax"]):.1f}" y1="{Z(s["az"]):.1f}" x2="{X(s["bx"]):.1f}" y2="{Z(s["bz"]):.1f}" stroke="{INK}" stroke-width="6" stroke-linecap="square"/>')
        else:
            out.append(f'<line x1="{X(s["ax"]):.1f}" y1="{Z(s["az"]):.1f}" x2="{X(s["bx"]):.1f}" y2="{Z(s["bz"]):.1f}" stroke="{MUTED}" stroke-width="6" stroke-dasharray="12 9" stroke-opacity=".85"/>')
    # annotations
    out.append(f'<text x="{ox+18}" y="{oy+ph-12}" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{metrics}</text>')
    return "".join(out)


w, h = 1320, 600
g = [svg_open(w, h)]
g.append(f'<text x="44" y="40" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.6" fill="{ORANGE}">EXAMPLE · L-SHAPED ROOM L03 · SAME {len(sess["raw"])} RAW ANCHORS</text>')
g.append(f'<text x="44" y="74" font-size="25" font-weight="700" fill="{INK}">{len(sess["raw"])} fragmented, skewed anchors become {len(sess["fused"])} orthogonal walls</text>')
pB = row["B0"]; pM = row["M2"]
g.append(plan_panel(44, 100, 600, 436, sess["raw"], "B0 · RAW ARKIT-STYLE FOOTPRINTS", f"dim err {pB['dim_err_cm']:.1f} cm · extra segments {int(pB['extra_segments'])} · coverage {pB['coverage']*100:.0f}% · orient err {pB['orient_err_deg']:.2f}°"))
g.append(plan_panel(676, 100, 600, 436, sess["fused"], "M2 · PHANTOMMAP FUSION", f"dim err {pM['dim_err_cm']:.1f} cm · extra segments {int(pM['extra_segments'])} · coverage {pM['coverage']*100:.0f}% · orient err {pM['orient_err_deg']:.2f}°", solid=True))
# legend
g.append(f'<line x1="44" y1="566" x2="84" y2="566" stroke="{TEAL}" stroke-width="3" stroke-dasharray="3 7"/><text x="92" y="570" font-family="{MONO}" font-size="10" fill="{MUTED}">GROUND-TRUTH WALL</text>')
g.append(f'<line x1="270" y1="566" x2="310" y2="566" stroke="{MUTED}" stroke-width="6" stroke-dasharray="12 9"/><text x="318" y="570" font-family="{MONO}" font-size="10" fill="{MUTED}">PREDICTED SEGMENTS</text>')
g.append(f'<text x="1276" y="570" text-anchor="end" font-family="{MONO}" font-size="10" fill="{MUTED}">SIMULATION · NOT A PHONE CAPTURE</text>')
g.append("</svg>")
(FIG / "fig_example.svg").write_text("".join(g))

# ---------- system diagram ----------
w, h = 1320, 350
g = [svg_open(w, h, "#F7F3EA")]
g.append(f'<text x="44" y="38" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.6" fill="{ORANGE}">PHANTOMMAP PIPELINE · ON-DEVICE, NO LIDAR, NO CLOUD</text>')
stages = [
    ("01", "CAPTURE", ["ARKit world tracking", "VIO pose + intrinsics", "vertical plane anchors", "60–90 s walk"]),
    ("02", "EVIDENCE", ["project anchors to XZ", "0.10 m occupancy grid", "free-space corridor", "unknown = hatched"]),
    ("03", "VECTOR PLAN", ["dominant axis mod 90°", "offset clusters ±0.15 m", "merge gaps ≤0.35 m", "snap corners ≤0.45 m"]),
    ("04", "OUTPUT", ["live 2D sketch", "JSON + SVG + DXF", "planar OBJ/MTL", "all local on phone"]),
]
for i, (num, name, lines) in enumerate(stages):
    x = 44 + i * 316
    g.append(f'<rect x="{x}" y="72" width="276" height="208" fill="{PAPER}" stroke="{INK}" stroke-opacity=".22"/>')
    g.append(f'<text x="{x+18}" y="104" font-family="{MONO}" font-size="11" font-weight="700" fill="{ORANGE}" letter-spacing="1.5">{num} / {name}</text>')
    for j, ln in enumerate(lines):
        g.append(f'<text x="{x+18}" y="{136+j*28}" font-size="15" fill="{INK}">{ln}</text>')
    if i < 3:
        g.append(f'<path d="M {x+282} 176 L {x+307} 176" stroke="{ORANGE}" stroke-width="2"/><path d="M {x+300} 170 L {x+308} 176 L {x+300} 182" fill="none" stroke="{ORANGE}" stroke-width="2"/>')
g.append(f'<text x="44" y="320" font-family="{MONO}" font-size="11" fill="{MUTED}">Scale comes from ARKit visual-inertial odometry. No neural depth model is used, so every wall in the plan is traceable to an observed plane plus geometry.</text>')
g.append("</svg>")
(FIG / "fig_system.svg").write_text("".join(g))
print("figures written")
