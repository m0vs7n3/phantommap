# Morning phone-capture guide (10 minutes)

Use the iPhone 17 (`svin`, no LiDAR). All processing stays on the phone.

**Status at 01:12:** PhantomMap is already built and installed on `svin` as bundle `com.cvfinals.stream3dcapture` (display name PhantomMap). Launch it from the home screen or with the command in section 1. The bundle ID is a spare already-registered App ID because the free team hit its 10-ID / 7-day limit. The same app container has an old `Documents/captures/` folder from an earlier experiment; ignore it. PhantomMap writes to `Documents/scans/` only. If you reinstall or the phone was rebooted/locked, rerun the build and install below.

## 1. Install and open

```bash
cd ~/projects/phantommap/ios
xcodegen generate
xcodebuild -project PhantomMap.xcodeproj -scheme PhantomMap \
  -destination 'platform=iOS,id=00008150-000915863428C01C' \
  -allowProvisioningUpdates -configuration Debug build
xcrun devicectl device install app --device svin \
  "$(ls -d ~/Library/Developer/Xcode/DerivedData/PhantomMap-*/Build/Products/Debug-iphoneos/PhantomMap.app | head -1)"
xcrun devicectl device process launch --terminate-existing --device svin com.cvfinals.stream3dcapture
```

Phone unlocked, trusted, good light. Hold it upright in portrait.

## 2. Measure first (ground truth)

Pick 3 spaces:

- `roomA`: rectangular room with some texture (posters, furniture edges, windows).
- `roomB`: a second rectangular room or kitchen/living room.
- `corridor`: hallway or low-texture space (held-out stress).

For each space write down on paper:

- width (m), depth (m), height (m)
- optional: each wall length (m)
- condition: normal / low light / low texture / clutter
- note any mirrors, glass, curtains, open doors

Tape accuracy ±0.5 cm is fine. If a wall is mostly glass/curtain, note it.

## 3. Record 2 runs per space

For each run:

1. Stand near the centre, phone upright, away from walls.
2. Open PhantomMap. Wait until chip says **TRACKING OK**.
3. Tap **START SCAN**.
4. Walk a slow loop, 1.5–2 m from the walls, panning across each wall and corner. Slow steady turn, not fast sweeps. Spend about 20 s per wall. Total 60–90 s.
5. Watch: grey dashed = raw ARKit anchors; solid black = fused walls; orange = walk path.
6. Tap **FINISH & EXPORT**.
7. Tap **CANCEL** is wrong here — use **NEW SCAN** for the next run.

Run 1 and run 2 use the same route. If ARKit loses tracking, press CANCEL, then START SCAN again.

Recommended walk pattern: start at centre, walk to one corner area, move clockwise around the room along the walls, then back toward the centre. Keep every wall on screen for several seconds; corners help ARKit.

## 4. Pull files to the Mac

```bash
mkdir -p ~/Documents/phantommap-finals/device_scans
xcrun devicectl device copy from --device svin \
  --domain-type appDataContainer --domain-identifier com.cvfinals.stream3dcapture \
  --source Documents/scans --destination ~/Documents/phantommap-finals/device_scans
```

Each session folder is `Documents/scans/<session-id>/` containing `session.json`, `plan.svg`, `plan.dxf`, `model.obj`, `model.mtl`.

Rename/map sessions to spaces for evaluation. Easiest: create `labels.json`:

```json
{
  "20261217-081530": {"room": "roomA", "run": 1},
  "20261217-081700": {"room": "roomA", "run": 2},
  "20261217-081900": {"room": "roomB", "run": 1}
}
```

and `ground_truth.json`:

```json
{
  "rooms": [
    {"id": "roomA", "width_m": 3.42, "depth_m": 4.18, "height_m": 2.70, "condition": "normal"},
    {"id": "roomB", "width_m": 4.05, "depth_m": 3.60, "height_m": 2.70, "condition": "normal"},
    {"id": "corridor", "width_m": 1.90, "depth_m": 5.40, "height_m": 2.70, "condition": "low texture"}
  ]
}
```

Then:

```bash
python3 tools/device_eval.py ~/Documents/phantommap-finals/device_scans/scans \
  ~/Documents/phantommap-finals/ground_truth.json \
  ~/Documents/phantommap-finals/labels.json
```

## 5. Optional 45–60 s demo recording

On the phone: Control Center → Screen Recording, record one run, tap Finish at the end so the export message shows. AirDrop the video to the Mac, or record with QuickTime (File → New Movie Recording → select iPhone) and save to `out/PhantomMap_Demo.mp4`. Keep the first 45–60 s; the synthetic replay in `web/replay.html` is the backup.

## Send back

- the three tape measurements
- the `device_scans` folder (or zip)
- optional screen recording

With those, replace the "device pilot pending" note with a real table and re-export the paper/poster.
