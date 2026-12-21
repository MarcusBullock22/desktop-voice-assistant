import SwiftUI

@main
struct MaiApp: App {
    @StateObject private var client = Client()
    var body: some Scene {
        WindowGroup {
            RootView().environmentObject(client)
        }
    }
}

struct RootView: View {
    @EnvironmentObject private var client: Client
    @AppStorage("host") private var host = ""
    @State private var key = ""

    var body: some View {
        VStack(spacing: 0) {
            if !client.status.isEmpty {
                Text(client.status).font(.callout).padding()
            }
            if client.busy { ProgressView().padding(6) }
            if client.paired {
                TabView {
                    TodayView().tabItem { Label("Today", systemImage: "sun.max") }
                    MealView().tabItem { Label("Meals", systemImage: "fork.knife") }
                    AskView().tabItem { Label("Ask Mai", systemImage: "waveform") }
                }
            } else {
                NavigationStack {
                    Form {
                        Section("Private connection") {
                            TextField("https://your-pc.tailnet.ts.net", text: $host)
                                .textInputAutocapitalization(.never).autocorrectionDisabled()
                            SecureField("PC pairing key", text: $key)
                            Button("Pair iPhone") {
                                let secret = key
                                key = ""
                                client.perform { try await client.connect(host, key: secret) }
                            }.disabled(key.isEmpty || client.busy)
                        }
                    }.navigationTitle("Mai")
                }
            }
        }.tint(.teal)
    }
}
