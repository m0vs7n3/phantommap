import SwiftUI

@main
struct PhantomMapApp: App {
    @StateObject private var store = ScanStore()

    var body: some Scene {
        WindowGroup {
            ContentView(store: store)
        }
    }
}
