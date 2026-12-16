# PhantomMap

**LiDAR-free metric floor-plan sketching on a non-LiDAR iPhone.**  
Murod Olimjonov · 230782 · CS1-23 · 4-COV-10-413 · Fall 2026–2027.

PhantomMap uses Apple ARKit visual-inertial tracking and vertical plane anchors. It projects each anchor to the floor, fuses partial and noisy footprints on a 0.10 m evidence grid, snaps them to the room's dominant orthogonal axes, and draws a live top-down plan while you walk. It exports JSON, SVG, DXF and a planar OBJ. Everything runs on the phone, with no LiDAR, no neural depth model and no cloud.

> **Evidence status (17 Dec 2026).** The quantitative table in this repo is from a **controlled simulation** (`tools/simulate_eval.py`), clearly labelled synthetic. It is not a phone capture. The real-device pilot protocol is in `docs/CAPTURE_GUIDE.md`; device results are reported separately when collected and are never merged into the simulation numbers.

## What is in this repo

```
ios/                      SwiftUI + ARKit app (XcodeGen project)
  PhantomMap/             AR capture, fusion, live Canvas, exporters
  PhantomMapTests/        3 unit tests for fusion
tools/
  phantommap_core.py      Reference fusion, mirrors PlanFusion.swift
  simulate_eval.py        Controlled simulation + metrics
  make_demo.py            Builds web/demo_session.json
  make_figures.py         Paper/poster SVG figures
web/replay.html           Animated synthetic session replay (backup demo)
data/                     Simulation outputs and sessions
out/                      Figures, paper PDF, A1 poster PDF, demo video
docs/                     Tools, defence Q&A, pitch, capture guide, paper/poster source
```

## Key results (simulation only)

24 synthetic spaces × 3 runs = 72 sessions. 12 rectangular rooms, 6 L-shaped rooms, 6 narrow corridors (held-out stress set with 18% missing walls). Anchors are partial, with 8–18% missing walls, 1.6–2.6° angle jitter, 2.2–3.5 cm offset jitter and non-wall anchors.

| Metric (mean per session) | B0 raw ARKit anchors | M2 PhantomMap fusion |
|---|---:|---:|
| Dimension error, mean (cm) | 11.6 | **9.4** |
| Dimension error, median (cm) | 8.7 | **4.9** |
| Extra segments / session | 4.82 | **0.79** |
| Orientation error (deg) | 1.51 | **0.50** |
| Wall coverage | 58.6% | **60.8%** |
| Complete walls (≥80% covered) | 17.0% | **22.9%** |
| Segment precision | 91.8% | **100%** |

M2 had lower dimension error in 50/72 sessions, equal in 0. Corridors are the weak spot: 18.0 → 15.8 cm dimension error. See `data/sim_summary.md` and `out/figures/`.

## Build and run the app

Requirements: macOS with Xcode (built on Xcode 27.3), XcodeGen, an iPhone with ARKit (built for iPhone 17, iOS 27, no LiDAR), and a free or paid Apple developer team set in `ios/project.yml`.

**Bundle ID note.** The free team had already reached Apple's 10-App-ID / 7-day limit, so the project reuses the spare registered App ID `com.cvfinals.stream3dcapture` (display name `PhantomMap`, team `QZF79SD4UY`, profile valid to 23 Dec 2026). No code or data from the earlier experiment that registered that ID is used. The old app container may contain a `Documents/captures/` folder; PhantomMap writes only to `Documents/scans/`. The app was built and installed on `svin` on 17 Dec 2026 at 01:12.

```bash
cd ios
xcodegen generate
# Simulator compile check (ARKit is unsupported in the simulator, so the UI shows an ARKit alert):
xcodebuild -project PhantomMap.xcodeproj -scheme PhantomMap \
  -sdk iphonesimulator -destination 'platform=iOS Simulator,name=iPhone 18 Pro' \
  -configuration Debug build CODE_SIGNING_ALLOWED=NO

# Unit tests:
xcodebuild test -project PhantomMap.xcodeproj -scheme PhantomMap \
  -destination 'platform=iOS Simulator,name=iPhone 18 Pro'

# Device build + install (phone unlocked, trusted computer):
xcodebuild -project PhantomMap.xcodeproj -scheme PhantomMap \
  -destination 'platform=iOS,id=00008150-000915863428C01C' \
  -allowProvisioningUpdates -configuration Debug build
xcrun devicectl device install app --device svin \
  "$(ls -d ~/Library/Developer/Xcode/DerivedData/PhantomMap-*/Build/Products/Debug-iphoneos/PhantomMap.app | head -1)"
xcrun devicectl device process launch --terminate-existing --device svin com.cvfinals.stream3dcapture
```

## Use the app

1. Open PhantomMap, stand near the middle of the room, phone upright.
2. Tap **START SCAN**.
3. Walk a slow loop 1.5–2 m from the walls, panning across walls and corners for 60–90 s. Raw ARKit anchors are grey dashed; the fused plan is solid ink; the orange line is where you walked. The status line tells you if ARKit needs slower motion or more visual detail.
4. Tap **FINISH & EXPORT**. Files are written to the app's `Documents/scans/<session-id>/`:
   - `session.json` — raw anchors, fused segments, trajectory, stats
   - `plan.svg` — vector floor plan with legend and scale bar
   - `plan.dxf` — `LINE` entities in metres on layer `WALLS`
   - `model.obj` + `model.mtl` — planar wall quads from fused segments
5. Pull files to the Mac without any cloud service:

```bash
mkdir -p ~/Documents/phantommap-finals/device_scans
xcrun devicectl device copy from --device svin \
  --domain-type appDataContainer --domain-identifier com.cvfinals.stream3dcapture \
  --source Documents/scans --destination ~/Documents/phantommap-finals/device_scans
```

`UIFileSharingEnabled` is on, so the same files are visible in the Files app under **On My iPhone → PhantomMap**.

## Reproduce the simulation

```bash
python3 tools/simulate_eval.py    # writes data/sim_results.json, data/sim_summary.md, data/sim_sessions.json
python3 tools/make_demo.py        # writes web/demo_session.json
python3 tools/make_figures.py     # writes out/figures/*.svg
python3 -m http.server 8137 -d web
# open http://127.0.0.1:8137/replay.html
```

Core library is Python standard library only. Figures are SVG generated with the standard library. PDFs are rendered from HTML with Chromium; the source HTML is in `docs/paper.html` and `docs/poster.html`.

## Real-device pilot (morning capture)

The full protocol is in `docs/CAPTURE_GUIDE.md`. Short version:

- 3 spaces: two rectangular rooms plus one corridor or low-texture space (held-out stress).
- 2 runs per space, same route, 60–90 s each.
- Tape-measure width, depth and height in cm per space; record wall lengths if easy.
- Export sessions, pull them to the Mac, fill `data/templates/ground_truth.template.json` and `labels.template.json`, and run `python3 tools/device_eval.py <scans-dir> <ground_truth.json> <labels.json>`. The scans directory is searched recursively for `session.json`. Simulation metrics are computed by `simulate_eval.py`.

## Licences and credits

- PhantomMap code: MIT (see `LICENSE`).
- ARKit: Apple proprietary framework, used through the iOS SDK.
- No weScan code, weights, assets or branding are used. weScan is discussed only as a public commercial reference.
- Tool facts and licences checked 17 Dec 2026; see `docs/TOOLS.md`.
- AI assistance was used to help build and document the project; all sources, code and results remain the author's responsibility. The course assistance disclosure should be updated to match the final submission.
