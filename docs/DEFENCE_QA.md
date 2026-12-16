# PhantomMap defence Q&A (7-minute question block)

One-line rule for every answer: say what was measured, what was simulated, and what was not tested.

## A. Research question and positioning

**1. What is your research question in one sentence?**
Can a non-LiDAR iPhone turn ARKit visual-inertial poses and vertical plane anchors into a live metric floor plan, and does occupancy-grid Manhattan fusion make that plan cleaner than raw ARKit plane footprints?

**2. What is the gap? Why not just use weScan?**
weScan is proprietary, and its public 3.0 cm "video, no LiDAR depth" figure was tested with camera tracking from LiDAR iPhones; its own footnote says non-LiDAR phones were not tested. App Store text says non-LiDAR devices get a floor plan only. So there is no public, reproducible evidence for a live metric plan from a genuinely non-LiDAR phone. We test the geometric path and report what it can and cannot do.

**3. What is your hypothesis?**
Grid fusion plus dominant-axis snapping should reduce duplicate/non-wall segments and orientation error compared with raw ARKit anchors, while keeping or improving wall-dimension error. That is falsifiable: we pre-defined support (M2 dimension error no worse than B0, or within 2 cm, with lower clutter) and refutation (M2 worse by more than 5 cm or coverage below 80% of B0).

**4. What is the proposed change? It sounds like an app.**
The scientific change is the 2D vectorisation step: a 0.10 m grid, dominant room axis modulo 90 degrees, offset clustering (±0.15 m), gap closing (≤0.35 m), wall-likeness rejection (skewed, too short, floating anchors), and corner snapping (≤0.45 m). It converts fragmented metric anchors into a compact orthogonal wall graph, and the same capture gives both the baseline and the proposed output.

**5. Why is this category D and not a software demo?**
Category D (3D Vision, Geometry and Reconstruction): the input is RGB video plus VIO, the output is metric 2D/3D geometry, and the evaluation is geometric error, coverage, orientation and clutter against ground truth. The app is the instrument, not the contribution.

**6. What is the contribution?**
(1) A clean-room on-device prototype for non-LiDAR iPhones. (2) A fusion rule that improves plan regularity over raw ARKit footprints. (3) A reproducible simulation protocol and evaluation script. (4) A transparent comparison with the closest commercial claim and the closest 2026 preprint.

**7. What did you drop from the midterm proposal and why?**
The endoscope phantom track is out because no endoscope camera is available. LingBot-Map is out as a runtime because it needs a CUDA/FlashInfer GPU and cannot run live on the phone; the final project is the phone-only track. That is a scope revision, recorded rather than hidden.

**8. Why not compare with LingBot-Map or VGGT directly?**
Both need workstation/cloud PyTorch; VGGT is 1B parameters and offline; LingBot-Map Map 2.0 weights are 4.63 GB, CC BY-NC, BF16 CUDA, and its headline GCR checkpoint is not public. Running either would not give a phone-only scanner. They are related work and future offline refinement, not baselines we can run fairly under the same on-device conditions.

## B. Method

**9. How does ARKit get metric scale without LiDAR?**
Visual-inertial odometry fuses camera feature tracking with the IMU. Accelerometer and gyroscope constrain gravity and motion, so the trajectory and detected planes are expressed in metres. LiDAR is a depth sensor; VIO is the odometry and scale source.

**10. What exactly is a plane anchor on a non-LiDAR phone?**
ARKit fits planar patches to tracked feature points and returns an `ARPlaneAnchor` with a transform, alignment (horizontal/vertical), boundary polygon and extent. It is an estimated geometric patch, not a dense depth map. It can be partial, duplicated, delayed or attached to furniture.

**11. Why wall footprints are segments?**
A vertical plane's boundary polygon projected to the floor collapses to a line segment (the wall's footprint). We keep the segment and its height range in world coordinates.

**12. What does the fusion do step by step?**
(1) Drop anchors shorter than 0.10 m. (2) Estimate the dominant room axis by maximising the length-weighted sum of cos(4(φ−θ)) over 0.5° steps; the factor 4 folds parallel and perpendicular walls together. (3) Reject anchors more than 15° from the nearest room axis, shorter than 0.80 m, or floating with bottom above 0.60 m. (4) Re-estimate the axis on kept anchors. (5) Rectify to (u, v), classify each anchor as a U-wall or V-wall. (6) Greedily cluster by wall-line offset within ±0.15 m. (7) Merge intervals on each cluster when the gap is ≤0.35 m. (8) Snap endpoints to nearby perpendicular wall lines within 0.45 m, twice. (9) Discard walls shorter than 0.45 m and return world coordinates.

**13. Why is it called an occupancy grid if you use interval clusters?**
The 0.10 m grid sets the scale of evidence, tolerances and gap closing; the implementation stores the same evidence as intervals along rectified axes to keep sub-cell precision. We can describe it as a 1D/2D occupancy evidence representation.

**14. Why snap to Manhattan axes? What if the room is not orthogonal?**
We assume Manhattan-like rooms, which is the dominant indoor case and matches ARKit's plane walls. On curved or strongly diagonal rooms, the 15° rejection or snap can hurt; that is an explicit limitation. A non-orthogonal mode would skip snapping and keep per-wall orientations; we did not evaluate that.

**15. What is the baseline?**
B0: the raw vertical-plane footprints from the same capture, with no grid clustering, merging, rejection or snapping. It is intentionally the direct ARKit output.

**16. Why is that a fair comparison?**
Both use the same anchors, same trajectory, same frame, same units and no extra data. Only the post-processing changes. It isolates the contribution of the vectorisation, though B0 is not a commercial baseline like weScan.

**17. Is there an ablation?**
The simulation uses raw anchors (B0) versus full fusion (M2). The code also exposes `snap`, `gap`, `offset_tol`, `detect` parameters; a clean B0→merge-only→snap ablation is the obvious next experiment. We did not run a full ablation grid, so we do not claim each threshold is individually optimal.

**18. Why no neural depth, e.g. MoGe-2?**
MoGe-2 is the closest research route and now has CoreML ports, so it is feasible next. We deliberately started with geometry-only to measure what ARKit alone gives; Rashid 2026 shows MoGe-2 on non-LiDAR iPhones is fast but frame-to-frame scale changes by a median 9%, spreading walls. Adding a drifting neural prior before the geometric baseline is measured would confound the comparison.

## C. Evaluation and results

**19. What data did you evaluate on?**
The current results are a controlled simulation: 24 synthetic spaces × 3 runs = 72 sessions. Twelve rectangular rooms, six L-shaped rooms and six narrow corridors as a low-texture stress set. Anchors are generated with partial wall coverage, 8–18% missing walls, 1.6–2.6° orientation jitter, 2.2–3.5 cm offset jitter, and non-wall anchors (diagonal, low, floating). A real-device pilot is a separate protocol and is not mixed into the simulation numbers.

**20. Why simulation?**
It gives exact ground truth and lets us vary missing walls and clutter independently, which a single morning of phone scans cannot. It tests the fusion logic at a scale we could not collect in one day. It does not replace a real-phone study.

**21. What are the main numbers?**
Over 72 simulated sessions: dimension error mean 11.6 → 9.4 cm, median 8.7 → 4.9 cm; extra segments per session 4.82 → 0.79; orientation error 1.51° → 0.50°; wall coverage 58.6% → 60.8%; wall completeness 17.0% → 22.9%; M2 had lower dimension error in 50/72 sessions, equal in 0.

**22. How do you define each metric?**
Dimension error = mean absolute error of the plan's x/z bounding extents against ground truth, in cm. Coverage = for each ground-truth wall, the fraction of its length within 0.25 m of a predicted segment (1 cm bins). Complete wall = coverage ≥80%. Extra segments = predicted segments minus ground-truth walls covered to at least 50%. Orientation error = mean angle deviation of matched predicted segments from their ground-truth wall. Precision = predicted segments matched to a wall within 0.25 m mean distance.

**23. Why is coverage only around 60% and complete walls only about 20%?**
Because anchors are generated partial and 8–18% of walls are missing entirely; the fusion cannot invent walls it never observed. Raw gets 58.6%, fusion 60.8%. This is the honest weak spot: the bottleneck on non-LiDAR phones is plane discovery, not vectorisation. Rashid 2026 reports ARKit showed a vertical wall in only 25% of non-LiDAR sessions by 10 s and 67% by 60 s, which is consistent with slow plane discovery.

**24. Corridors are worse. What happened?**
Dimension error is 18.0 cm raw and 15.8 cm fused in corridors versus 10.0→7.9 cm in rectangular rooms and 8.3→5.9 cm in L-rooms. Corridors had a higher missing-wall rate (18%), more orientation jitter and a long thin geometry where one missing short wall distorts the extent. That is our named failure case. Note also that session-level coverage was lower for fusion in 40/72 sessions, equal in 14, higher in 18; mean coverage rose only because gap closing repairs some walls. Raw clutter near a wall inflates coverage, so our coverage metric favours raw slightly.

**25. Did fusion ever make dimension error worse?**
Yes, in 22/72 sessions. Usually because raw clutter happened to sit near the true extent while the fused plan was made mostly of partial walls, or because a dropped non-wall anchor was accidentally helping the bounding box. Mean improvement is modest (−2.2 cm); the large gain is structural clutter (−4.03 extra segments) and orientation (−1.01°).

**26. What statistical test did you use?**
No significance claim. The 72 sessions are three seeded runs per space, not independent rooms; a space-clustered bootstrap would be the next step. We report means, medians and paired win counts only.

**27. What would refute the hypothesis?**
If M2 dimension error were more than 5 cm worse than B0 on average, or coverage dropped below 80% of B0. Neither happened in simulation: dimension error improved on average and coverage rose 2.2 percentage points. So the simulation supports the hypothesis, with the corridor/high-missing-wall limitation.

**28. What is the unit of evaluation?**
One session = one room × one run. Ground truth is the room layout used to generate the anchors. Training split does not exist because there is no learned model.

## D. Systems, tools and engineering

**29. Why not use 3D Gaussian Splatting (Brush, gsplat, Nerfstudio)?**
3DGS is a radiance-field representation for rendering; it is trained offline from posed images and does not directly produce a metric floor plan or walls. Brush is a great WebGPU viewer/trainer, but it needs COLMAP/Nerfstudio data and does not capture; the web build targets Chrome/Edge, not phones. SuGaR/2DGS extract meshes offline. Our output is CAD-friendly vector geometry (SVG/DXF/OBJ).

**30. What is the difference between VGGT, DUSt3R and LingBot-Map?**
VGGT predicts all cameras, depths and point maps feed-forward from a photo set, CVPR 2025, offline GPU. DUSt3R predicts point maps for pairs with no intrinsics and aligns them globally, CVPR 2024, offline GPU. LingBot-Map makes a causal streaming version using anchor, local window and trajectory memory, ~20 FPS on a GPU, but no explicit loop closure and no phone runtime.

**31. Why is ARKit not enough by itself for CAD/BIM?**
ARKit gives stochastic, partial, unlabelled plane patches with duplicates and outliers. A CAD plan needs a clean wall graph with consistent axis and closed corners. Fusion supplies that. Full BIM (doors, windows, rooms, semantics) is not attempted.

**32. What runs on the phone?**
All of it: ARKit capture, plane projection, grid/interval fusion, SwiftUI live Canvas, and JSON/SVG/DXF/OBJ export. No cloud call, no network, no neural network.

**33. How do you know the Swift code matches the Python evaluation?**
The Swift fusion mirrors `tools/phantommap_core.py`. Swift unit tests cover fragment collapse to four walls, rejection of diagonal/low/floating anchors and empty input; the Python simulation runs the same algorithm across 72 sessions. Both use the same default tolerances.

**34. What are the output files?**
`session.json` (raw anchors, fused segments, trajectory, stats), `plan.svg`, `plan.dxf` (line entities in metres on layer WALLS), `model.obj` + `model.mtl` (planar wall quads per fused wall). No dense textured mesh.

**35. What about privacy and safety?**
All processing is local on the phone. No images are uploaded or stored by the app; only segment endpoints, trajectory positions and numeric metadata are exported. For captures, use your own rooms, avoid faces and personal documents. No human or clinical data is involved.

## E. Demo and closing

**36. Show me the live demo path in 60 seconds.**
Open app, tap Start Scan, hold phone upright at about 1.6 m, walk a loop 1.5–2 m from each wall at a slow steady pace (60–90 s), watch raw dashed anchors appear and solid fused walls snap. Tap Finish & Export. Pull files from the app's Documents/scans folder or use Share. If ARKit fails in the defence room, switch to the 60–90 s recording / synthetic replay backup immediately.

**37. What should I say if the live demo shows only one or two walls?**
That is a real non-LiDAR ARKit failure mode, not a crash: plane discovery depends on texture and motion. Point at corners and window edges, move slowly, or restart. The recording lets us show the full plan without risking the 8-minute slot.

**38. What is the biggest limitation?**
No real-phone ground-truth evaluation yet in the current package; the evidence is a controlled simulation plus the prototype. The simulator cannot capture ARKit's real plane delays, drift, lighting and texture failures. The device pilot protocol is ready for the morning capture; those results will be reported separately and not merged into the simulation table.

**39. What is the one-slide takeaway?**
On a non-LiDAR phone, ARKit anchors are enough to draw a live metric plan, and a small geometric fusion step cuts clutter dramatically (extra segments 4.8 → 0.8, median dimension error 8.7 → 4.9 cm in simulation) without neural depth. The hard problem is getting complete walls from ARKit, not cleaning them afterwards.

**40. What would you do with two more weeks?**
(1) Run the device pilot across more rooms and conditions. (2) Add MoGe-2 CoreML as a second, dense depth source and fuse it on the same grid. (3) Run VGGT offline on exported keyframes as a high-quality reference. (4) Add room segmentation, door detection and a manual corner-tap fallback. (5) Add a proper ablation over snap/gap/offset thresholds and a space-clustered bootstrap.
