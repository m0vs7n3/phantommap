import Foundation
import SwiftUI
import ARKit

final class ScanStore: ObservableObject {
    @Published var rawAnchors: [UUID: PlaneSegment] = [:]
    @Published var fused: [PlaneSegment] = []
    @Published var trajectory: [TrajectoryPoint] = []
    @Published var trackingText: String = "INITIALIZING"
    @Published var trackingLevel: Int = 0 // 0 waiting, 1 limited, 2 normal
    @Published var isScanning: Bool = false
    @Published var sessionID: String = ""
    @Published var startTime: Date?
    @Published var firstWallSec: Double?
    @Published var frameCount: Int = 0
    @Published var normalFrames: Int = 0
    @Published var rawFeatureCount: Int = 0
    @Published var axisDeg: Double = 0
    @Published var lastExportURLs: [URL] = []
    @Published var lastExportFolder: URL?
    @Published var statusMessage: String = "Point at a wall and move slowly. Walls appear as ARKit finds planes."
    @Published var errorMessage: String?
    @Published var sessionEpoch: Int = 0

    private var lastFusionAt: TimeInterval = 0
    private var fusionDirty = false
    private var lastTrajectoryX: Double?
    private var lastTrajectoryZ: Double?

    var elapsed: TimeInterval {
        guard let startTime else { return 0 }
        return Date().timeIntervalSince(startTime)
    }

    var wallsFound: Int { fused.count }

    func start() {
        rawAnchors.removeAll()
        fused.removeAll()
        trajectory.removeAll()
        lastExportURLs.removeAll()
        lastExportFolder = nil
        firstWallSec = nil
        frameCount = 0
        normalFrames = 0
        axisDeg = 0
        errorMessage = nil
        lastTrajectoryX = nil
        lastTrajectoryZ = nil
        lastFusionAt = 0
        fusionDirty = false
        let fmt = DateFormatter()
        fmt.dateFormat = "yyyyMMdd-HHmmss"
        fmt.locale = Locale(identifier: "en_US_POSIX")
        sessionID = fmt.string(from: Date())
        startTime = Date()
        isScanning = true
        statusMessage = "Walk the walls slowly at 1.5 to 2 m. Watch the plan fill in."
        sessionEpoch += 1
    }

    func cancel() {
        isScanning = false
        startTime = nil
        statusMessage = "Scan stopped. Press Start scan to begin again."
        sessionEpoch += 1
    }

    func finish() {
        guard isScanning else { return }
        isScanning = false
        recomputeFusion()
        let session = makeSession()
        do {
            let urls = try SessionExporter.export(session)
            lastExportURLs = urls
            lastExportFolder = urls.first?.deletingLastPathComponent()
            statusMessage = "Exported \(session.fusedSegments.count) walls, \(session.rawAnchors.count) raw anchors. Files are in Documents/scans/\(sessionID)."
        } catch {
            errorMessage = "Export failed: \(error.localizedDescription)"
        }
    }

    func updateCamera(x: Double, z: Double, yaw: Double, trackingNormal: Bool, trackingLimited: Bool, rawPoints: Int) {
        if trackingNormal {
            trackingText = "TRACKING OK"
            trackingLevel = 2
        } else if trackingLimited {
            trackingText = "TRACKING LIMITED"
            trackingLevel = 1
        } else {
            trackingText = "NOT READY"
            trackingLevel = 0
        }
        rawFeatureCount = rawPoints
        guard isScanning else { return }
        frameCount += 1
        if trackingNormal { normalFrames += 1 }
        let moved = lastTrajectoryX.map { hypot(x - $0, z - (lastTrajectoryZ ?? 0)) } ?? .infinity
        if moved > 0.08 || trajectory.isEmpty {
            trajectory.append(TrajectoryPoint(x: x, z: z, yaw: yaw, t: elapsed))
            lastTrajectoryX = x
            lastTrajectoryZ = z
            if trajectory.count > 2500 { trajectory.removeFirst(trajectory.count - 2500) }
        }
        if fusionDirty && (CACurrentMediaTime() - lastFusionAt) > 0.20 {
            recomputeFusion()
        }
    }

    func upsertPlane(id: UUID, ax: Double, az: Double, bx: Double, bz: Double, minY: Double, maxY: Double) {
        guard isScanning else { return }
        let existing = rawAnchors[id]
        let seg = PlaneSegment(
            id: id, ax: ax, az: az, bx: bx, bz: bz, minY: minY, maxY: maxY,
            updatedAt: Date.timeIntervalSinceReferenceDate, support: 1
        )
        if existing == nil {
            if firstWallSec == nil { firstWallSec = elapsed }
            statusMessage = "Wall anchors: \(rawAnchors.count + 1). Keep turning slowly along the walls."
        }
        rawAnchors[id] = seg
        fusionDirty = true
        if (CACurrentMediaTime() - lastFusionAt) > 0.20 || rawAnchors.count <= 2 {
            recomputeFusion()
        }
    }

    func removePlane(id: UUID) {
        guard isScanning else { return }
        rawAnchors.removeValue(forKey: id)
        fusionDirty = true
    }

    func recomputeFusion() {
        let result = PlanFusion.fuse(Array(rawAnchors.values))
        fused = result.segments
        axisDeg = result.axisDeg
        fusionDirty = false
        lastFusionAt = CACurrentMediaTime()
    }

    func recordError(_ message: String) {
        DispatchQueue.main.async { [weak self] in
            self?.errorMessage = message
        }
    }

    private func makeSession() -> ScanSession {
        let sortedRaw = rawAnchors.values.sorted { $0.updatedAt < $1.updatedAt }
        let stats = ScanStats(
            frames: frameCount,
            trackingNormalFrames: normalFrames,
            firstWallSec: firstWallSec,
            rawAnchorCount: sortedRaw.count,
            fusedWallCount: fused.count,
            axisDeg: axisDeg,
            durationSec: elapsed
        )
        let fmt = ISO8601DateFormatter()
        return ScanSession(
            app: "PhantomMap 1.0",
            student: "Murod Olimjonov 230782",
            sessionID: sessionID,
            startedAt: fmt.string(from: startTime ?? Date()),
            device: "\(UIDevice.current.model) / iOS \(UIDevice.current.systemVersion)",
            rawAnchors: sortedRaw,
            fusedSegments: fused,
            trajectory: trajectory,
            stats: stats
        )
    }
}
