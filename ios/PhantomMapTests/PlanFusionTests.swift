import XCTest
@testable import PhantomMap

final class PlanFusionTests: XCTestCase {
    private func seg(_ ax: Double, _ az: Double, _ bx: Double, _ bz: Double, _ minY: Double = 0, _ maxY: Double = 2.5) -> PlaneSegment {
        PlaneSegment(id: UUID(), ax: ax, az: az, bx: bx, bz: bz, minY: minY, maxY: maxY, updatedAt: 0, support: 1)
    }

    func testFourWallsFromFragments() {
        // 4 x 3 m room; every wall is split into two noisy fragments.
        let raw = [
            seg(0.00, 0.02, 1.80, 0.01), seg(2.05, -0.02, 4.02, 0.02),
            seg(4.01, 0.03, 3.99, 1.45), seg(4.02, 1.70, 3.98, 3.01),
            seg(3.98, 2.99, 2.20, 3.02), seg(1.95, 3.00, 0.02, 2.97),
            seg(-0.01, 2.95, 0.02, 1.55), seg(0.01, 1.30, -0.02, -0.01),
        ]
        let result = PlanFusion.fuse(raw)
        XCTAssertEqual(result.segments.count, 4, "fragments must collapse to one wall per side")
        let lengths = result.segments.map { $0.length }.sorted()
        XCTAssertEqual(lengths[0], 3.0, accuracy: 0.15)
        XCTAssertEqual(lengths[1], 3.0, accuracy: 0.15)
        XCTAssertEqual(lengths[2], 4.0, accuracy: 0.15)
        XCTAssertEqual(lengths[3], 4.0, accuracy: 0.15)
        let axis = min(abs(result.axisDeg), abs(abs(result.axisDeg) - 90.0))
        XCTAssertLessThan(axis, 1.5)
    }

    func testNonWallAnchorsDropped() {
        let walls = [
            seg(0, 0, 4, 0), seg(4, 0, 4, 3), seg(4, 3, 0, 3), seg(0, 3, 0, 0),
        ]
        let diagonal = seg(1.0, 1.0, 1.9, 1.7, 0.0, 1.1)       // skewed furniture edge
        let low = seg(1.2, 1.2, 2.4, 1.2, 0.0, 0.6)             // low cabinet panel
        let floating = seg(2.0, 1.5, 2.0, 2.8, 0.9, 2.2)        // floating plane
        let result = PlanFusion.fuse(walls + [diagonal, low, floating])
        XCTAssertEqual(result.segments.count, 4)
        XCTAssertEqual(result.segments.map { $0.length }.max() ?? 0, 4.0, accuracy: 0.15)
    }

    func testEmptyInput() {
        let result = PlanFusion.fuse([])
        XCTAssertTrue(result.segments.isEmpty)
        XCTAssertEqual(result.axisDeg, 0)
    }
}
