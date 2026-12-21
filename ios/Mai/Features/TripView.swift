import SwiftUI

struct TripView: View {
    let address: String
    let date: Date
    @EnvironmentObject private var client: Client
    @State private var origin = ""
    @State private var eta: TimeInterval?
    @State private var result = ""

    var body: some View {
        Form {
            Text(address)
            TextField("Starting address", text: $origin).onChange(of: origin) { _, _ in eta = nil }
            Button("Check driving time with Apple Maps") {
                client.perform { eta = try await Departure.estimate(from: origin, to: address) }
            }.disabled(origin.isEmpty)
            if let eta {
                Text("Current estimate: \(Int(ceil(eta / 60))) min. Includes a separate 10-minute departure buffer.")
                Button("Schedule leave alert") {
                    client.perform {
                        let scheduled = try await Departure.schedule(for: date, travel: eta)
                        result = scheduled ? "Alert scheduled." : "Departure is due now."
                    }
                }
            }
            Text(result)
            ForEach(["Waze", "Google Maps", "Apple Maps"], id: \.self) { provider in
                if let url = navigationURL(provider) { Link(provider, destination: url) }
            }
        }.disabled(client.busy).navigationTitle("Plan trip")
    }

    private func navigationURL(_ name: String) -> URL? {
        guard let value = address.addingPercentEncoding(withAllowedCharacters: .alphanumerics) else { return nil }
        switch name {
        case "Waze": return URL(string: "https://waze.com/ul?q=\(value)&navigate=yes")
        case "Google Maps": return URL(string: "https://www.google.com/maps/dir/?api=1&destination=\(value)&travelmode=driving&dir_action=navigate")
        default: return URL(string: "https://maps.apple.com/?dirflg=d&daddr=\(value)")
        }
    }
}
