import SwiftUI

struct ContentView: View {
    @StateObject private var store = AppStore()

    var body: some View {
        DashboardView()
            .environmentObject(store)
    }
}
