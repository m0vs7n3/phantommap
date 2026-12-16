import SwiftUI
import ARKit
import SceneKit
import simd

struct ARCameraView: UIViewRepresentable {
    @ObservedObject var store: ScanStore

    func makeCoordinator() -> Coordinator {
        Coordinator(store: store)
    }

    func makeUIView(context: Context) -> ARSCNView {
        let view = ARSCNView(frame: .zero)
        view.session = ARSession()
        view.session.delegate = context.coordinator
        view.automaticallyUpdatesLighting = false
        view.antialiasingMode = .none
        view.preferredFramesPerSecond = 30
        view.backgroundColor = .black
        // Hide SceneKit content; we only use the camera feed and our own 2D overlay.
        view.scene = SCNScene()
        context.coordinator.start(on: view)
        context.coordinator.lastEpoch = store.sessionEpoch
        return view
    }

    func updateUIView(_ uiView: ARSCNView, context: Context) {
        if context.coordinator.lastEpoch != store.sessionEpoch {
            context.coordinator.lastEpoch = store.sessionEpoch
            context.coordinator.restart(on: uiView)
        }
    }

    final class Coordinator: NSObject, ARSessionDelegate {
        private let store: ScanStore
        var lastEpoch: Int = -1

        init(store: ScanStore) {
            self.store = store
        }

        private func configuration() -> ARWorldTrackingConfiguration {
            let config = ARWorldTrackingConfiguration()
            config.planeDetection = [.vertical, .horizontal]
            config.isLightEstimationEnabled = false
            return config
        }

        func start(on view: ARSCNView) {
            let config = configuration()
            view.session.run(config, options: [.resetTracking, .removeExistingAnchors])
        }

        func restart(on view: ARSCNView) {
            view.session.pause()
            let config = configuration()
            view.session.run(config, options: [.resetTracking, .removeExistingAnchors])
        }

        func session(_ session: ARSession, didUpdate frame: ARFrame) {
            let t = frame.camera.transform
            let x = Double(t.columns.3.x)
            let z = Double(t.columns.3.z)
            let fx = -t.columns.2.x
            let fz = -t.columns.2.z
            let yaw = Double(atan2(fx, fz))
            var normal = false
            var limited = false
            switch frame.camera.trackingState {
            case .normal: normal = true
            case .limited: limited = true
            case .notAvailable: break
            }
            let points = frame.rawFeaturePoints?.points.count ?? 0
            DispatchQueue.main.async { [weak self] in
                self?.store.updateCamera(x: x, z: z, yaw: yaw, trackingNormal: normal, trackingLimited: limited, rawPoints: points)
            }
        }

        func session(_ session: ARSession, didAdd anchors: [ARAnchor]) {
            handle(anchors)
        }

        func session(_ session: ARSession, didUpdate anchors: [ARAnchor]) {
            handle(anchors)
        }

        func session(_ session: ARSession, didRemove anchors: [ARAnchor]) {
            for case let plane as ARPlaneAnchor in anchors {
                let id = plane.identifier
                DispatchQueue.main.async { [weak self] in self?.store.removePlane(id: id) }
            }
        }

        func session(_ session: ARSession, didFailWithError error: Error) {
            store.recordError("ARKit: \(error.localizedDescription)")
        }

        func sessionWasInterrupted(_ session: ARSession) {
            store.recordError("ARKit session interrupted. Press Start scan to restart.")
        }

        func session(_ session: ARSession, cameraDidChangeTrackingState camera: ARCamera) {
            if case .limited(let reason) = camera.trackingState {
                var text = "Move slowly and keep textures in view."
                switch reason {
                case .initializing: text = "Initializing. Move the phone gently."
                case .excessiveMotion: text = "Moving too fast. Slow down."
                case .insufficientFeatures: text = "Not enough visual detail. Add light or texture."
                case .relocalizing: text = "Relocalizing. Return to where you scanned."
                @unknown default: break
                }
                DispatchQueue.main.async { [weak self] in
                    guard let self, self.store.trackingLevel < 2 else { return }
                    self.store.statusMessage = text
                }
            }
        }

        private func handle(_ anchors: [ARAnchor]) {
            for case let plane as ARPlaneAnchor in anchors {
                guard plane.alignment == .vertical else { continue }
                let geometry = plane.geometry
                let count = geometry.boundaryVertices.count
                guard count >= 2 else { continue }
                var world: [SIMD3<Float>] = []
                world.reserveCapacity(count)
                for i in 0..<count {
                    let v = geometry.boundaryVertices[i]
                    let p = plane.transform * SIMD4<Float>(v.x, v.y, v.z, 1)
                    world.append(SIMD3<Float>(p.x, p.y, p.z))
                }
                var bestI = 0
                var bestJ = 1
                var bestD: Float = -1
                for i in 0..<world.count {
                    for j in (i + 1)..<world.count {
                        let dx = world[j].x - world[i].x
                        let dz = world[j].z - world[i].z
                        let d = dx * dx + dz * dz
                        if d > bestD {
                            bestD = d
                            bestI = i
                            bestJ = j
                        }
                    }
                }
                guard bestD > 0.02 * 0.02 else { continue }
                let a = world[bestI]
                let b = world[bestJ]
                let minY = world.map { $0.y }.min() ?? 0
                let maxY = world.map { $0.y }.max() ?? 2.4
                let id = plane.identifier
                DispatchQueue.main.async { [weak self] in
                    self?.store.upsertPlane(
                        id: id,
                        ax: Double(a.x), az: Double(a.z),
                        bx: Double(b.x), bz: Double(b.z),
                        minY: Double(minY), maxY: Double(maxY)
                    )
                }
            }
        }
    }
}
