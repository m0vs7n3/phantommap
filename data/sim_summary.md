Simulated sessions: 72 (24 spaces x 3 runs)

| Method | Dim err (cm, mean) | Dim err (cm, median) | Width err | Depth err | Coverage | Complete walls | Precision | Extra segs | Orient err (deg) | Pred segs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 raw ARKit anchors | 11.6 | 8.7 | 11.2 | 11.9 | 58.6% | 17.0% | 91.8% | 4.82 | 1.51 | 8.1 |
| M2 PhantomMap fusion | 9.4 | 4.9 | 8.7 | 10.1 | 60.8% | 22.9% | 100.0% | 0.79 | 0.50 | 4.1 |

- rect (n=36): dim err B0 10.0 cm -> M2 7.9 cm; coverage 61.9% -> 64.4%; extra segs 4.53 -> 0.58
- L (n=18): dim err B0 8.3 cm -> M2 5.9 cm; coverage 58.4% -> 60.1%; extra segs 6.00 -> 1.22
- corridor (n=18): dim err B0 18.0 cm -> M2 15.8 cm; coverage 52.3% -> 54.5%; extra segs 4.22 -> 0.78

Paired: M2 better dimension error in 50/72 sessions, equal in 0. Mean delta dim err -2.2 cm, coverage +2.2%, extra segments -4.03, orientation -1.01 deg.
