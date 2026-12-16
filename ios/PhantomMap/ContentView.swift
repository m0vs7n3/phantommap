import SwiftUI
import UIKit

extension Color {
    init(hex: UInt32, alpha: Double = 1.0) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255.0,
                  green: Double((hex >> 8) & 0xFF) / 255.0,
                  blue: Double(hex & 0xFF) / 255.0,
                  opacity: alpha)
    }
}

enum PM {
    static let ink = Color(hex: 0x101820)
    static let paper = Color(hex: 0xF2EDE2)
    static let orange = Color(hex: 0xE86A33)
    static let teal = Color(hex: 0x1C7C7A)
    static let muted = Color(hex: 0x6B7280)
    static let night = Color(hex: 0x0B1218)
}

struct ContentView: View {
    @ObservedObject var store: ScanStore
    @State private var showShare = false

    var body: some View {
        ZStack {
            PM.night.ignoresSafeArea()
            ARCameraView(store: store).ignoresSafeArea()
            LinearGradient(colors: [Color.black.opacity(0.62), Color.black.opacity(0.05), Color.black.opacity(0.25)],
                           startPoint: .top, endPoint: .bottom)
                .ignoresSafeArea()
                .allowsHitTesting(false)
            VStack(spacing: 0) {
                header
                Spacer(minLength: 0)
                planSheet
            }
        }
        .preferredColorScheme(.dark)
        .alert("PhantomMap", isPresented: Binding(get: { store.errorMessage != nil }, set: { if !$0 { store.errorMessage = nil } })) {
            Button("OK", role: .cancel) { store.errorMessage = nil }
        } message: {
            Text(store.errorMessage ?? "")
        }
        .sheet(isPresented: $showShare) {
            ShareSheet(items: store.lastExportURLs)
        }
    }

    private var header: some View {
        HStack(alignment: .top) {
            VStack(alignment: .leading, spacing: 4) {
                Text("PHANTOMMAP")
                    .font(.system(size: 22, weight: .black, design: .monospaced))
                    .foregroundStyle(PM.paper)
                    .tracking(1.5)
                Text("LiDAR-free floor plan · 230782")
                    .font(.system(size: 11, weight: .medium, design: .monospaced))
                    .foregroundStyle(PM.paper.opacity(0.72))
            }
            Spacer()
            HStack(spacing: 7) {
                Circle()
                    .fill(store.trackingLevel == 2 ? Color(hex: 0x4ADE80) : (store.trackingLevel == 1 ? PM.orange : Color(hex: 0xEF4444)))
                    .frame(width: 8, height: 8)
                Text(store.trackingText)
                    .font(.system(size: 10, weight: .bold, design: .monospaced))
                    .foregroundStyle(PM.paper)
                    .tracking(0.8)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 8)
            .background(Color.black.opacity(0.45))
            .overlay(Rectangle().stroke(PM.paper.opacity(0.22), lineWidth: 1))
        }
        .padding(.horizontal, 18)
        .padding(.top, 10)
    }

    private var planSheet: some View {
        VStack(spacing: 0) {
            // top rule + header row
            Rectangle().fill(PM.orange).frame(height: 3)
            HStack(alignment: .firstTextBaseline) {
                Text("LIVE PLAN")
                    .font(.system(size: 12, weight: .bold, design: .monospaced))
                    .foregroundStyle(PM.orange)
                    .tracking(1.2)
                Text("·  \(store.wallsFound) WALL\(store.wallsFound == 1 ? "" : "S")  ·  GRID 0.10 m")
                    .font(.system(size: 11, weight: .medium, design: .monospaced))
                    .foregroundStyle(PM.ink.opacity(0.65))
                Spacer()
                if store.isScanning {
                    TimelineView(.periodic(from: .now, by: 0.5)) { context in
                        let e = store.startTime.map { context.date.timeIntervalSince($0) } ?? 0
                        Text(String(format: "%02d:%02d", Int(e) / 60, Int(e) % 60))
                            .font(.system(size: 13, weight: .bold, design: .monospaced))
                            .foregroundStyle(PM.ink)
                    }
                } else {
                    Text(store.sessionID.isEmpty ? "READY" : "DONE")
                        .font(.system(size: 12, weight: .bold, design: .monospaced))
                        .foregroundStyle(PM.ink.opacity(0.55))
                }
            }
            .padding(.horizontal, 16)
            .padding(.top, 12)
            .padding(.bottom, 8)

            PlanCanvasView(store: store)
                .frame(height: 235)
                .padding(.horizontal, 12)
                .overlay(alignment: .center) {
                    if store.fused.isEmpty {
                        VStack(spacing: 6) {
                            Text(store.isScanning ? "LOOKING FOR WALLS" : "NO PLAN YET")
                                .font(.system(size: 12, weight: .bold, design: .monospaced))
                                .foregroundStyle(PM.ink.opacity(0.7))
                                .tracking(1.0)
                            Text("Hold the phone upright and pan slowly\nacross the wall in front of you.")
                                .font(.system(size: 12, weight: .medium))
                                .multilineTextAlignment(.center)
                                .foregroundStyle(PM.ink.opacity(0.55))
                        }
                    }
                }

            HStack(spacing: 14) {
                legendItem(color: PM.ink, dashed: false, text: "FUSED WALL")
                legendItem(color: PM.muted, dashed: true, text: "RAW ANCHOR")
                legendItem(color: PM.orange, dashed: false, text: "WALK PATH")
                Spacer()
                Text("AR \(store.rawFeatureCount) pts")
                    .font(.system(size: 9, weight: .medium, design: .monospaced))
                    .foregroundStyle(PM.ink.opacity(0.45))
            }
            .padding(.horizontal, 16)
            .padding(.top, 6)

            Text(store.statusMessage)
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(PM.ink.opacity(0.72))
                .lineLimit(2)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 16)
                .padding(.top, 10)

            HStack(spacing: 10) {
                if store.isScanning {
                    Button(role: .destructive) {
                        store.cancel()
                    } label: {
                        Text("CANCEL")
                            .font(.system(size: 13, weight: .bold, design: .monospaced))
                            .foregroundStyle(PM.ink.opacity(0.7))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 16)
                            .background(PM.ink.opacity(0.07))
                    }
                    Button {
                        store.finish()
                    } label: {
                        HStack(spacing: 6) {
                            Image(systemName: "square.and.arrow.down")
                            Text("FINISH & EXPORT")
                        }
                        .font(.system(size: 14, weight: .bold, design: .monospaced))
                        .foregroundStyle(PM.paper)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 16)
                        .background(PM.orange)
                    }
                } else if !store.lastExportURLs.isEmpty {
                    Button {
                        showShare = true
                    } label: {
                        Label("SHARE FILES", systemImage: "square.and.arrow.up")
                            .font(.system(size: 13, weight: .bold, design: .monospaced))
                            .foregroundStyle(PM.paper)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 16)
                            .background(PM.ink)
                    }
                    Button {
                        store.start()
                    } label: {
                        Text("NEW SCAN")
                            .font(.system(size: 13, weight: .bold, design: .monospaced))
                            .foregroundStyle(PM.paper)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 16)
                            .background(PM.orange)
                    }
                } else {
                    Button {
                        store.start()
                    } label: {
                        HStack(spacing: 8) {
                            Image(systemName: "play.fill")
                            Text("START SCAN")
                        }
                        .font(.system(size: 14, weight: .bold, design: .monospaced))
                        .foregroundStyle(PM.paper)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 16)
                        .background(PM.ink)
                    }
                }
            }
            .padding(.horizontal, 12)
            .padding(.top, 12)
            .padding(.bottom, 8)
        }
        .background(PM.paper)
        .clipShape(UnevenRoundedRectangle(topLeadingRadius: 18, bottomLeadingRadius: 0, bottomTrailingRadius: 0, topTrailingRadius: 18))
    }

    private func legendItem(color: Color, dashed: Bool, text: String) -> some View {
        HStack(spacing: 5) {
            if dashed {
                Rectangle().fill(color).frame(width: 16, height: 2)
                    .overlay(Rectangle().fill(PM.paper).frame(width: 5, height: 2))
            } else {
                Rectangle().fill(color).frame(width: 16, height: 4)
            }
            Text(text)
                .font(.system(size: 9, weight: .bold, design: .monospaced))
                .foregroundStyle(PM.ink.opacity(0.6))
        }
    }
}

struct ShareSheet: UIViewControllerRepresentable {
    let items: [URL]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ uiViewController: UIActivityViewController, context: Context) {}
}

struct PlanCanvasView: View {
    @ObservedObject var store: ScanStore

    var body: some View {
        GeometryReader { geo in
            let all = store.fused + Array(store.rawAnchors.values)
            let tf = PlanTransform(segments: all, trajectory: store.trajectory, size: geo.size, padding: 26)
            ZStack(alignment: .bottomTrailing) {
                Canvas { context, size in
                    // paper + frame
                    context.fill(Path(CGRect(origin: .zero, size: size)), with: .color(PM.paper))
                    let frame = CGRect(origin: .zero, size: size).insetBy(dx: 1, dy: 1)
                    context.stroke(Path(frame), with: .color(PM.ink.opacity(0.16)), lineWidth: 1)

                    // 0.5 m grid in world coordinates
                    let worldMin = tf.screenToWorld(CGPoint(x: 0, y: 0))
                    let worldMax = tf.screenToWorld(CGPoint(x: size.width, y: size.height))
                    var gx = floor(worldMin.x / 0.5) * 0.5
                    while gx <= worldMax.x + 0.001 {
                        var p = Path()
                        let sx = tf.worldToScreen(gx, 0).x
                        p.move(to: CGPoint(x: sx, y: 0)); p.addLine(to: CGPoint(x: sx, y: size.height))
                        context.stroke(p, with: .color(PM.ink.opacity(0.06)), lineWidth: 1)
                        gx += 0.5
                    }
                    var gz = floor(worldMin.z / 0.5) * 0.5
                    while gz <= worldMax.z + 0.001 {
                        var p = Path()
                        let sy = tf.worldToScreen(0, gz).y
                        p.move(to: CGPoint(x: 0, y: sy)); p.addLine(to: CGPoint(x: size.width, y: sy))
                        context.stroke(p, with: .color(PM.ink.opacity(0.06)), lineWidth: 1)
                        gz += 0.5
                    }

                    // observed corridor halo along trajectory (single soft stroke, free-space cue)
                    if store.trajectory.count > 1 {
                        var halo = Path()
                        halo.move(to: tf.worldToScreen(store.trajectory[0].x, store.trajectory[0].z))
                        for pt in store.trajectory.dropFirst() {
                            halo.addLine(to: tf.worldToScreen(pt.x, pt.z))
                        }
                        context.stroke(halo, with: .color(PM.teal.opacity(0.055)),
                                       style: StrokeStyle(lineWidth: 4.0 * tf.scale, lineCap: .round, lineJoin: .round))
                    }

                    // raw anchors
                    for seg in store.rawAnchors.values {
                        var p = Path()
                        p.move(to: tf.worldToScreen(seg.ax, seg.az))
                        p.addLine(to: tf.worldToScreen(seg.bx, seg.bz))
                        context.stroke(p, with: .color(PM.muted.opacity(0.75)),
                                       style: StrokeStyle(lineWidth: 2, lineCap: .butt, dash: [5, 4]))
                    }

                    // walking path
                    if store.trajectory.count > 1 {
                        var p = Path()
                        let first = tf.worldToScreen(store.trajectory[0].x, store.trajectory[0].z)
                        p.move(to: first)
                        for pt in store.trajectory.dropFirst() {
                            p.addLine(to: tf.worldToScreen(pt.x, pt.z))
                        }
                        context.stroke(p, with: .color(PM.orange.opacity(0.75)), style: StrokeStyle(lineWidth: 2, lineJoin: .round))
                    }

                    // fused walls
                    for seg in store.fused {
                        var p = Path()
                        p.move(to: tf.worldToScreen(seg.ax, seg.az))
                        p.addLine(to: tf.worldToScreen(seg.bx, seg.bz))
                        context.stroke(p, with: .color(PM.ink), style: StrokeStyle(lineWidth: 6, lineCap: .square))
                    }

                    // current camera arrow
                    if let last = store.trajectory.last {
                        let c = tf.worldToScreen(last.x, last.z)
                        let dir = CGVector(dx: sin(last.yaw), dy: cos(last.yaw))
                        let perp = CGVector(dx: -dir.dy, dy: dir.dx)
                        let tip = CGPoint(x: c.x + dir.dx * 13, y: c.y + dir.dy * 13)
                        let left = CGPoint(x: c.x - dir.dx * 7 + perp.dx * 6, y: c.y - dir.dy * 7 + perp.dy * 6)
                        let right = CGPoint(x: c.x - dir.dx * 7 - perp.dx * 6, y: c.y - dir.dy * 7 - perp.dy * 6)
                        var tri = Path()
                        tri.move(to: tip); tri.addLine(to: left); tri.addLine(to: right); tri.closeSubpath()
                        context.fill(tri, with: .color(PM.orange))
                        context.stroke(tri, with: .color(PM.paper), lineWidth: 1.5)
                    }
                }
                // scale bar
                VStack(alignment: .trailing, spacing: 2) {
                    Text("1 m")
                        .font(.system(size: 9, weight: .bold, design: .monospaced))
                        .foregroundStyle(PM.ink.opacity(0.55))
                    Rectangle().fill(PM.ink.opacity(0.65)).frame(width: max(tf.scale, 18), height: 2)
                }
                .padding(10)
            }
            .clipShape(RoundedRectangle(cornerRadius: 4))
        }
    }
}

struct PlanTransform {
    let scale: CGFloat
    let midX: CGFloat
    let midZ: CGFloat
    let size: CGSize

    init(segments: [PlaneSegment], trajectory: [TrajectoryPoint], size: CGSize, padding: CGFloat) {
        self.size = size
        var minX = 0.0, maxX = 0.0, minZ = 0.0, maxZ = 0.0
        var any = false
        func add(_ x: Double, _ z: Double) {
            if !any { minX = x; maxX = x; minZ = z; maxZ = z; any = true }
            else { minX = min(minX, x); maxX = max(maxX, x); minZ = min(minZ, z); maxZ = max(maxZ, z) }
        }
        for s in segments { add(s.ax, s.az); add(s.bx, s.bz) }
        for p in trajectory { add(p.x, p.z) }
        let spanX = max(maxX - minX, 1.5)
        let spanZ = max(maxZ - minZ, 1.5)
        let sx = (size.width - 2 * padding) / CGFloat(spanX)
        let sz = (size.height - 2 * padding) / CGFloat(spanZ)
        // Cap the scale so a single wall does not fill the whole sheet at absurd zoom.
        let raw = max(8.0, min(sx, sz))
        let capped = min(raw, 110.0)
        self.scale = capped
        self.midX = CGFloat(minX + maxX) / 2.0
        self.midZ = CGFloat(minZ + maxZ) / 2.0
        _ = size
    }

    func worldToScreen(_ x: Double, _ z: Double) -> CGPoint {
        CGPoint(x: size.width / 2 + (CGFloat(x) - midX) * scale,
                y: size.height / 2 + (CGFloat(z) - midZ) * scale)
    }

    func screenToWorld(_ p: CGPoint) -> (x: Double, z: Double) {
        (Double((p.x - size.width / 2) / scale) + Double(midX),
         Double((p.y - size.height / 2) / scale) + Double(midZ))
    }
}
