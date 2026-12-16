import Foundation

struct FusionResult {
    var segments: [PlaneSegment]
    var axisDeg: Double
}

/// Reference fusion, mirrored in tools/phantommap_core.py.
/// 1. dominant room axis modulo 90 degrees, weighted by anchor length
/// 2. rectified frame: every anchor is a U-wall (along u) or V-wall (along v)
/// 3. greedy offset clustering, interval merge with gap closing, support filter
/// 4. optional endpoint snap to perpendicular walls
enum PlanFusion {
    private struct Item {
        var normal: Double
        var t0: Double
        var t1: Double
        var minY: Double
        var maxY: Double
    }

    private struct Candidate {
        var isU: Bool       // true: runs along u at v = line; false: runs along v at u = line
        var line: Double
        var t0: Double
        var t1: Double
        var minY: Double
        var maxY: Double
        var support: Int
    }

    static func fuse(
        _ raw: [PlaneSegment],
        gap: Double = 0.35,
        offsetTol: Double = 0.15,
        minLen: Double = 0.45,
        snapTol: Double = 0.45,
        snap: Bool = true
    ) -> FusionResult {
        var segs = raw.filter { $0.length >= 0.10 }
        guard !segs.isEmpty else { return FusionResult(segments: [], axisDeg: 0) }

        var bestTheta = dominantAxis(segs)
        // Drop anchors that cannot be walls: skewed diagonals, short furniture panels, floating planes.
        segs = segs.filter { seg in
            let phi = atan2(seg.bz - seg.az, seg.bx - seg.ax)
            let dev = atan2(sin(4.0 * (phi - bestTheta)), cos(4.0 * (phi - bestTheta))) / 4.0
            if abs(dev) > 15.0 * .pi / 180.0 { return false }
            if (seg.maxY - seg.minY) < 0.80 { return false }
            if seg.minY > 0.60 { return false }
            return true
        }
        guard !segs.isEmpty else { return FusionResult(segments: [], axisDeg: bestTheta * 180.0 / .pi) }
        bestTheta = dominantAxis(segs)
        let c = cos(bestTheta)
        let s = sin(bestTheta)

        var uItems: [Item] = []
        var vItems: [Item] = []
        for seg in segs {
            let u0 = seg.ax * c + seg.az * s
            let v0 = -seg.ax * s + seg.az * c
            let u1 = seg.bx * c + seg.bz * s
            let v1 = -seg.bx * s + seg.bz * c
            let du = u1 - u0
            let dv = v1 - v0
            if abs(du) >= abs(dv) {
                uItems.append(Item(normal: (v0 + v1) / 2, t0: min(u0, u1), t1: max(u0, u1), minY: seg.minY, maxY: seg.maxY))
            } else {
                vItems.append(Item(normal: (u0 + u1) / 2, t0: min(v0, v1), t1: max(v0, v1), minY: seg.minY, maxY: seg.maxY))
            }
        }

        var candidates: [Candidate] = []
        candidates += extract(items: uItems, isU: true, gap: gap, offsetTol: offsetTol, minLen: minLen)
        candidates += extract(items: vItems, isU: false, gap: gap, offsetTol: offsetTol, minLen: minLen)

        if snap && candidates.count > 1 {
            for _ in 0..<2 {
                let snapshot = candidates
                for i in candidates.indices {
                    let a = snapshot[i]
                    if a.isU {
                        let lo = snapEndpoint(a.t0, a.line, wantU: false, snapshot)
                        let hi = snapEndpoint(a.t1, a.line, wantU: false, snapshot)
                        candidates[i].t0 = min(lo, hi)
                        candidates[i].t1 = max(lo, hi)
                    } else {
                        let lo = snapEndpoint(a.t0, a.line, wantU: true, snapshot)
                        let hi = snapEndpoint(a.t1, a.line, wantU: true, snapshot)
                        candidates[i].t0 = min(lo, hi)
                        candidates[i].t1 = max(lo, hi)
                    }
                }
            }
        }

        let now = Date.timeIntervalSinceReferenceDate
        var out: [PlaneSegment] = []
        for cand in candidates where (cand.t1 - cand.t0) >= minLen {
            let p0: (Double, Double)
            let p1: (Double, Double)
            if cand.isU {
                p0 = (cand.t0, cand.line)
                p1 = (cand.t1, cand.line)
            } else {
                p0 = (cand.line, cand.t0)
                p1 = (cand.line, cand.t1)
            }
            let ax = p0.0 * c - p0.1 * s
            let az = p0.0 * s + p0.1 * c
            let bx = p1.0 * c - p1.1 * s
            let bz = p1.0 * s + p1.1 * c
            out.append(PlaneSegment(
                id: UUID(), ax: ax, az: az, bx: bx, bz: bz,
                minY: cand.minY, maxY: cand.maxY, updatedAt: now,
                support: cand.support
            ))
        }
        out.sort { $0.length > $1.length }
        return FusionResult(segments: out, axisDeg: bestTheta * 180.0 / .pi)
    }

    private static func dominantAxis(_ segs: [PlaneSegment]) -> Double {
        let angles = segs.map { atan2($0.bz - $0.az, $0.bx - $0.ax) }
        var bestTheta = 0.0
        var bestScore = -Double.infinity
        for step in 0..<180 { // 0.5 degree steps over 90 degrees
            let theta = Double(step) * 0.5 * .pi / 180.0
            var score = 0.0
            for (i, s) in segs.enumerated() {
                score += s.length * cos(4.0 * (angles[i] - theta))
            }
            if score > bestScore {
                bestScore = score
                bestTheta = theta
            }
        }
        return bestTheta
    }

    private static func extract(items: [Item], isU: Bool, gap: Double, offsetTol: Double, minLen: Double) -> [Candidate] {
        guard !items.isEmpty else { return [] }
        let sorted = items.sorted { $0.normal < $1.normal }
        var clusters: [[Item]] = []
        var current: [Item] = []
        var currentMean = 0.0
        for item in sorted {
            if current.isEmpty {
                current = [item]
                currentMean = item.normal
            } else if abs(item.normal - currentMean) <= offsetTol {
                current.append(item)
                let totalLen = current.reduce(0.0) { $0 + max($1.t1 - $1.t0, 0.05) }
                currentMean = current.reduce(0.0) { $0 + $1.normal * max($1.t1 - $1.t0, 0.05) } / totalLen
            } else {
                clusters.append(current)
                current = [item]
                currentMean = item.normal
            }
        }
        if !current.isEmpty { clusters.append(current) }

        var candidates: [Candidate] = []
        for cluster in clusters {
            let totalLen = cluster.reduce(0.0) { $0 + max($1.t1 - $1.t0, 0.05) }
            let line = cluster.reduce(0.0) { $0 + $1.normal * max($1.t1 - $1.t0, 0.05) } / totalLen
            let sortedByStart = cluster.sorted { $0.t0 < $1.t0 }
            var runs: [(Double, Double)] = []
            for it in sortedByStart {
                if var last = runs.last, it.t0 <= last.1 + gap {
                    last.1 = max(last.1, it.t1)
                    runs[runs.count - 1] = last
                } else {
                    runs.append((it.t0, it.t1))
                }
            }
            for run in runs where (run.1 - run.0) >= minLen {
                let overlap = cluster.filter { $0.t0 < run.1 + 0.02 && $0.t1 > run.0 - 0.02 }
                let support = max(overlap.count, 1)
                let minY = overlap.map { $0.minY }.min() ?? 0
                let maxY = overlap.map { $0.maxY }.max() ?? 2.4
                candidates.append(Candidate(isU: isU, line: line, t0: run.0, t1: run.1, minY: minY, maxY: maxY, support: support))
            }
        }
        return candidates
    }

    /// Snap an endpoint t on a wall whose normal coordinate is `line` to the nearest perpendicular wall line within snapTol.
    private static func snapEndpoint(_ t: Double, _ line: Double, wantU: Bool, _ all: [Candidate]) -> Double {
        var best: Double? = nil
        var bestDist = 0.0
        for cand in all where cand.isU == wantU {
            let d = abs(cand.line - t)
            guard d <= 0.45 else { continue } // snapTol is fixed to grid scale
            // the perpendicular wall must span this wall's line, with tolerance
            guard cand.t0 - 0.45 <= line && line <= cand.t1 + 0.45 else { continue }
            if best == nil || d < bestDist {
                best = cand.line
                bestDist = d
            }
        }
        return best ?? t
    }
}
