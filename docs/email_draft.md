# Final submission email draft

**To:** i.atadjanov@centralasian.uz  
**Subject:** CV Final Exam – CS1-23 – 230782 – Murod Olimjonov

---

Dear Professor Atadjanov,

Please find my Computer Vision final project submission below.

**Project:** PhantomMap — LiDAR-Free Metric Floor-Plan Sketching from ARKit Plane Anchors on a Non-LiDAR Phone

**GitHub repository:** https://github.com/m0vs7n3/phantommap

**Attached / linked materials**
1. Research paper (PDF): `PhantomMap_Paper_230782.pdf`
2. A1 portrait poster (single-page PDF): `PhantomMap_Poster_A1_230782.pdf`
3. Demo: `PhantomMap_Demo.mp4` (or the backup synthetic replay `PhantomMap_Demo_Backup_SyntheticReplay.mp4`; also embedded in the repo under `out/`)

**What I personally did (sole author):** I framed the research question, audited the related work and tool landscape (weScan, Rashid 2026, LingBot-Map, VGGT, DUSt3R, COLMAP and the Gaussian-splatting stack), and built the entire PhantomMap iOS app in SwiftUI + ARKit: plane-anchor capture, floor projection, the grid/Manhattan fusion algorithm, the live top-down Canvas, and the JSON/SVG/DXF/OBJ exporters. I wrote the Python reference implementation and Swift unit tests, the 72-session controlled simulation and evaluation metrics, and all figures, the paper and the poster. I did not copy weScan code or weights; weScan is cited only as a public commercial reference. AI coding and editing assistance was used and is disclosed in the paper and poster; I checked all sources, numbers and code paths against the repository and the cited pages.

**Scope note:** After the midterm proposal, the endoscope phantom track was dropped because no endoscope camera is available, and LingBot-Map was not used as the runtime because it requires a CUDA/FlashInfer GPU. The final project is the phone-only, on-device track. The main quantitative evidence is a clearly labelled controlled simulation (72 sessions); the app is built and installed on my non-LiDAR iPhone 17, and the tape-measured device pilot protocol is included separately. No real-phone numbers are mixed into the simulation results.

Thank you for the course and the feedback during the semester.

Best regards,  
Murod Olimjonov  
ID 230782 · CS1-23  
Computer Vision 4-COV-10-413
