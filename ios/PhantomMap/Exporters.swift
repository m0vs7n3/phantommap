import Foundation
import UIKit

enum SessionExporter {
    static func export(_ session: ScanSession) throws -> [URL] {
        let fm = FileManager.default
        let docs = try fm.url(for: .documentDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        let folder = docs.appendingPathComponent("scans", isDirectory: true).appendingPathComponent(session.sessionID, isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)

        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let jsonURL = folder.appendingPathComponent("session.json")
        try encoder.encode(session).write(to: jsonURL)
        let svgURL = folder.appendingPathComponent("plan.svg")
        try svg(session).write(to: svgURL, atomically: true, encoding: .utf8)
        let dxfURL = folder.appendingPathComponent("plan.dxf")
        try dxf(session).write(to: dxfURL, atomically: true, encoding: .utf8)
        let objURL = folder.appendingPathComponent("model.obj")
        let mtlURL = folder.appendingPathComponent("model.mtl")
        try mtl().write(to: mtlURL, atomically: true, encoding: .utf8)
        try obj(session).write(to: objURL, atomically: true, encoding: .utf8)
        return [jsonURL, svgURL, dxfURL, objURL, mtlURL]
    }

    private static func f(_ v: Double, _ digits: Int = 3) -> String {
        String(format: "%.\(digits)f", v)
    }

    private static func bounds(_ session: ScanSession) -> (minX: Double, maxX: Double, minZ: Double, maxZ: Double) {
        var xs: [Double] = [0]
        var zs: [Double] = [0]
        for s in session.fusedSegments { xs += [s.ax, s.bx]; zs += [s.az, s.bz] }
        for s in session.rawAnchors { xs += [s.ax, s.bx]; zs += [s.az, s.bz] }
        for p in session.trajectory { xs.append(p.x); zs.append(p.z) }
        return (xs.min() ?? -2, xs.max() ?? 2, zs.min() ?? -2, zs.max() ?? 2)
    }

    private static func svg(_ session: ScanSession) -> String {
        let b = bounds(session)
        let pad = 0.6
        let minX = b.minX - pad, minZ = b.minZ - pad
        let w = max(b.maxX - b.minX + 2 * pad, 1.0)
        let h = max(b.maxZ - b.minZ + 2 * pad, 1.0)
        let scale = 100.0
        func px(_ x: Double) -> Double { (x - minX) * scale }
        func pz(_ z: Double) -> Double { (z - minZ) * scale }
        let W = w * scale
        let H = h * scale + 78
        var s = """
        <svg xmlns="http://www.w3.org/2000/svg" width="\(f(W, 1))" height="\(f(H, 1))" viewBox="0 0 \(f(W, 1)) \(f(H, 1))">
        <rect width="100%" height="100%" fill="#F2EDE2"/>
        <g font-family="ui-monospace, Menlo, monospace" fill="#101820">
        <text x="24" y="34" font-size="20" font-weight="700">PHANTOMMAP / FLOOR PLAN</text>
        <text x="24" y="56" font-size="11">session \(session.sessionID) · \(f(session.stats.durationSec, 1)) s · axis \(f(session.stats.axisDeg, 1))° · fused \(session.fusedSegments.count) walls · raw \(session.rawAnchors.count) anchors</text>
        </g>
        """
        s += "\n<g transform=\"translate(0,78)\" fill=\"none\">\n"
        // 0.5 m grid
        var gx = floor(minX / 0.5) * 0.5
        while gx <= minX + w + 0.001 {
            s += "<line x1=\"\(f(px(gx),1))\" y1=\"0\" x2=\"\(f(px(gx),1))\" y2=\"\(f(h*scale,1))\" stroke=\"#101820\" stroke-opacity=\"0.07\" stroke-width=\"1\"/>\n"
            gx += 0.5
        }
        var gz = floor(minZ / 0.5) * 0.5
        while gz <= minZ + h + 0.001 {
            s += "<line x1=\"0\" y1=\"\(f(pz(gz),1))\" x2=\"\(f(W,1))\" y2=\"\(f(pz(gz),1))\" stroke=\"#101820\" stroke-opacity=\"0.07\" stroke-width=\"1\"/>\n"
            gz += 0.5
        }
        // trajectory
        if session.trajectory.count > 1 {
            let pts = session.trajectory.map { "\(f(px($0.x),1)),\(f(pz($0.z),1))" }.joined(separator: " ")
            s += "<polyline points=\"\(pts)\" stroke=\"#E86A33\" stroke-width=\"2\" stroke-opacity=\"0.65\" stroke-linejoin=\"round\"/>\n"
        }
        // raw anchors
        for seg in session.rawAnchors {
            s += "<line x1=\"\(f(px(seg.ax),1))\" y1=\"\(f(pz(seg.az),1))\" x2=\"\(f(px(seg.bx),1))\" y2=\"\(f(pz(seg.bz),1))\" stroke=\"#6B7280\" stroke-width=\"3\" stroke-dasharray=\"7 6\" stroke-opacity=\"0.75\"/>\n"
        }
        // fused walls
        for seg in session.fusedSegments {
            s += "<line x1=\"\(f(px(seg.ax),1))\" y1=\"\(f(pz(seg.az),1))\" x2=\"\(f(px(seg.bx),1))\" y2=\"\(f(pz(seg.bz),1))\" stroke=\"#101820\" stroke-width=\"7\" stroke-linecap=\"square\"/>\n"
        }
        s += "</g>\n"
        // legend + scale bar
        let ly = H - 26
        s += "<g font-family=\"ui-monospace, Menlo, monospace\" font-size=\"11\" fill=\"#101820\">"
        s += "<line x1=\"24\" y1=\"\(f(ly,1))\" x2=\"54\" y2=\"\(f(ly,1))\" stroke=\"#101820\" stroke-width=\"6\"/><text x=\"62\" y=\"\(f(ly+4,1))\">fused wall</text>"
        s += "<line x1=\"152\" y1=\"\(f(ly,1))\" x2=\"182\" y2=\"\(f(ly,1))\" stroke=\"#6B7280\" stroke-width=\"2\" stroke-dasharray=\"5 4\"/><text x=\"190\" y=\"\(f(ly+4,1))\">raw ARKit anchor</text>"
        s += "<line x1=\"330\" y1=\"\(f(ly,1))\" x2=\"360\" y2=\"\(f(ly,1))\" stroke=\"#E86A33\" stroke-width=\"2\"/><text x=\"368\" y=\"\(f(ly+4,1))\">walk path</text>"
        s += "<line x1=\"\(f(W-124,1))\" y1=\"\(f(ly,1))\" x2=\"\(f(W-24,1))\" y2=\"\(f(ly,1))\" stroke=\"#101820\" stroke-width=\"2\"/><text x=\"\(f(W-124,1))\" y=\"\(f(ly-6,1))\">1 m</text>"
        s += "</g>\n</svg>\n"
        return s
    }

    private static func dxf(_ session: ScanSession) -> String {
        var out = "0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n6\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n"
        for (i, seg) in session.fusedSegments.enumerated() {
            out += "0\nLINE\n8\nWALLS\n5\n\(String(format: "%X", i + 1))\n10\n\(f(seg.ax, 4))\n20\n\(f(seg.az, 4))\n30\n0.0\n11\n\(f(seg.bx, 4))\n21\n\(f(seg.bz, 4))\n31\n0.0\n"
        }
        out += "0\nENDSEC\n0\nEOF\n"
        return out
    }

    private static func mtl() -> String {
        return """
        newmtl wall
        Ka 0.30 0.29 0.26
        Kd 0.78 0.76 0.70
        Ks 0.05 0.05 0.05
        d 1.0
        illum 2
        newmtl floor
        Ka 0.20 0.20 0.20
        Kd 0.55 0.53 0.49
        Ks 0.0 0.0 0.0
        d 1.0
        illum 2
        """
    }

    private static func obj(_ session: ScanSession) -> String {
        var out = "mtllib model.mtl\no PhantomMap_Walls\n"
        var idx = 1
        let floorY: Double = 0.0
        let walls = session.fusedSegments.filter { $0.length > 0.1 }
        for seg in walls {
            let y0 = seg.minY
            let y1 = max(seg.maxY, y0 + 1.0)
            out += "v \(f(seg.ax)) \(f(y0)) \(f(seg.az))\n"
            out += "v \(f(seg.bx)) \(f(y0)) \(f(seg.bz))\n"
            out += "v \(f(seg.bx)) \(f(y1)) \(f(seg.bz))\n"
            out += "v \(f(seg.ax)) \(f(y1)) \(f(seg.az))\n"
            out += "usemtl wall\nf \(idx) \(idx + 1) \(idx + 2) \(idx + 3)\n"
            idx += 4
        }
        if walls.isEmpty {
            out += "# No fused walls were found in this session.\n"
        }
        return out
    }
}
