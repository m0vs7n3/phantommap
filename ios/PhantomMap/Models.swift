import Foundation
import simd

struct PlaneSegment: Codable, Identifiable, Equatable {
    var id: UUID
    var ax: Double
    var az: Double
    var bx: Double
    var bz: Double
    var minY: Double
    var maxY: Double
    var updatedAt: Double
    var support: Int
    var length: Double { hypot(bx - ax, bz - az) }
}

struct TrajectoryPoint: Codable, Equatable {
    var x: Double
    var z: Double
    var yaw: Double
    var t: Double
}

struct ScanStats: Codable {
    var frames: Int
    var trackingNormalFrames: Int
    var firstWallSec: Double?
    var rawAnchorCount: Int
    var fusedWallCount: Int
    var axisDeg: Double
    var durationSec: Double
}

struct ScanSession: Codable {
    var app: String
    var student: String
    var sessionID: String
    var startedAt: String
    var device: String
    var rawAnchors: [PlaneSegment]
    var fusedSegments: [PlaneSegment]
    var trajectory: [TrajectoryPoint]
    var stats: ScanStats
}

enum Palette {
    static let ink = SIMD3<Double>(0.063, 0.094, 0.125)
    static let paper = SIMD3<Double>(0.949, 0.929, 0.886)
    static let orange = SIMD3<Double>(0.910, 0.416, 0.200)
    static let teal = SIMD3<Double>(0.110, 0.486, 0.478)
    static let muted = SIMD3<Double>(0.58, 0.60, 0.62)
}
