# PhantomMap · 8-minute poster pitch + 7-minute questions

Course guide timing: 1 min problem, 1 min prior work/baseline, 2 min method, 2 min results/failure, 2 min demo. Total 8 min. Poster is the visual; no separate slide deck is required.

## Before you start (2 minutes early)

- Phone `svin`: PhantomMap installed, charged, unlocked, rear camera clean, ARKit warmed up in the room if possible.
- Poster PDF open full-screen on the laptop (page fit). Backup video file ready on the desktop.
- Repo open in a browser tab; `out/PhantomMap_Demo.mp4` on the desktop.
- Have a tape measure or a known 1 m reference on the table if asked about ground truth.
- Know the one-line thesis: **ARKit VIO gives metric scale without LiDAR; PhantomMap turns noisy plane anchors into a clean live plan, and our simulation shows fusion removes clutter with a modest metric gain.**

## Script (say these, don't read)

### 0:00–1:00 · Problem and question (point to poster "The gap")

"Phone floor-plan apps normally need LiDAR. weScan advertises a 3.0 cm median for its video mode, but its own footnote says that test used camera tracking from LiDAR iPhones, and non-LiDAR phones were not tested. On a non-LiDAR iPhone, ARKit gives tracking and plane patches, not dense depth. Our question is whether those noisy, partial plane anchors can become a live metric floor plan on the phone alone, and whether geometric fusion improves it over the raw anchors."

### 1:00–2:00 · Prior work and baseline (point to "Related work" strip)

"Four references frame the gap. Rashid 2026 runs MoGe-2 on non-LiDAR iPhones and gets dense depth fast, but frame-to-frame scale still wobbles about 9% and ARKit wall discovery is slow. LingBot-Map is the streaming transformer from our midterm; it is excellent on a GPU but cannot run on the phone. VGGT and COLMAP are offline. weScan is the commercial claim without a non-LiDAR test. Our baseline is the raw ARKit vertical plane footprints from the same capture, with no fusion."

### 2:00–4:00 · Method (walk the pipeline diagram left to right)

"Capture is a 60 to 90 second walk. ARKit gives VIO poses in metres and vertical plane anchors. We project each anchor's boundary polygon onto the floor plane, where it collapses to a wall footprint segment. Then four steps: estimate the dominant room axis modulo 90 degrees, reject anchors that are skewed, too short or floating, cluster collinear anchors within 15 cm, merge gaps up to 35 cm, snap corners to perpendicular walls within 45 cm. The live screen redraws the fused plan as anchors arrive. Finish exports the raw baseline, fused plan, trajectory and stats as JSON, SVG, DXF and a planar OBJ. Everything runs on the phone; no cloud, no neural network."

### 4:00–6:00 · Results and failure case (point to results figure and map)

"We evaluate in a controlled simulation: 24 spaces, three runs each, 72 sessions. Rectangular and L-shaped rooms are development; narrow corridors are the held-out stress set, with 18% missing walls. Anchors are partial, with 1.6 to 2.6 degree angle jitter, 2.2 to 3.5 cm offset jitter and non-wall outliers. Fusion reduces extra segments from 4.82 to 0.79 per session and orientation error from 1.51 to 0.50 degrees. Median dimension error falls from 8.7 to 4.9 cm; mean falls 11.6 to 9.4. Coverage is the weak spot: about 60%, because fusion cannot invent walls ARKit never saw. Corridors are worst: 18.0 to 15.8 cm dimension error. In 22 of 72 sessions fusion did not improve dimension error, usually because raw clutter happened to sit near the true extent. So the hypothesis is supported for plan regularity and modestly for metric error, not for completeness."

### 6:00–7:30 · Demo (live, or backup video if ARKit misbehaves)

"Here is the phone. I start in the middle of the room, hold it upright, and walk a slow loop about 1.5 to 2 metres from the walls. Grey dashed lines are raw ARKit anchors; solid black lines are the fused plan; orange is where I have walked. [Walk 30–45 s.] I tap Finish. The app writes JSON, SVG, DXF and OBJ to its Documents folder. On the poster you see the same capture's raw and fused plan side by side, and this QR opens the repo with the evaluation script."

If live fails: "ARKit plane discovery is exactly the bottleneck we measured, so here is the recording." Play backup; narrate the two moments: first wall, and fusion snapping.

### 7:30–8:00 · Limitations and closing

"Three limits. One: the main evidence is simulation, not a multi-room phone study; the device protocol and app are ready and the real pilot is reported separately. Two: ARKit's plane discovery is slow and can miss walls. Three: our fusion assumes Manhattan rooms. The takeaway: on a non-LiDAR phone, metric planning is feasible without neural depth, and the next gain should come from better wall evidence, for example fusing a MoGe-2 depth prior on the same grid."

## Seven-minute question block

Use `docs/DEFENCE_QA.md` for full answers. Route by question type:

- **Research / hypothesis / gap** → Q1–Q8. Say "simulation" before any number.
- **Method / thresholds / fairness** → Q9–Q18. If asked why a threshold: "chosen at grid scale (0.10 m) before the held-out stress runs; not tuned on corridors."
- **Metrics / statistics / failure** → Q19–Q28. Always name the unit (session) and sample size (72).
- **Tools / systems** → Q29–Q35. Use the tool table in `docs/TOOLS.md`.
- **Demo / limitations / future work** → Q36–Q40.

### Five tricky questions, short answers

1. **"This is just ARKit plus thresholds. Where is the research?"**
   "The research is the measurement and the falsifiable claim: under controlled missing walls and clutter, the fusion reduces extra segments 4.82 to 0.79 and median dimension error 8.7 to 4.9 cm on the same anchors, and we state the 22/72 cases where it does not help."
2. **"A 3 cm commercial product exists. Why is 9 cm useful?"**
   "The 3 cm figure was measured with LiDAR camera tracking, by the vendor's own footnote. We do not claim to match it. We give a reproducible non-LiDAR baseline and show the main error is missing ARKit walls, not numerical noise."
3. **"Why is coverage 60%? Your system misses 40% of walls."**
   "The simulator removes 8–18% of walls entirely and gives partial spans for the rest. Raw anchors cover 58.6%, fusion 60.8%. Fusion is cleaning, not hallucinating. Improving wall discovery is future work."
4. **"Why didn't you run LingBot-Map or VGGT?"**
   "They need workstation/cloud GPUs and are offline or server-side; LingBot-Map 2.0's base checkpoint is 4.63 GB and the GCR checkpoint is not public. They are related work; our project asks what the phone itself can do today."
5. **"What is your personal contribution?"**
   "I built the iOS ARKit app, the 2D fusion algorithm, the Python reference/simulator, the evaluation, and all figures and documents. The only external code is Apple's ARKit and standard libraries; weScan is not copied."

## If you have 20 seconds before walking up

Remember: **0.10 m grid, 72 simulated sessions, extra segments 4.82 → 0.79, median 8.7 → 4.9 cm, coverage 58.6 → 60.8%, corridors 18.0 → 15.8 cm, no LiDAR, no cloud.**
