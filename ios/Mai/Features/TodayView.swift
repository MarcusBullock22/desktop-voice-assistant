import SwiftUI

struct TodayView: View {
    @State private var steps: Int?
    @EnvironmentObject private var client: Client
    var body: some View {
        NavigationStack {
            List {
                if let today = client.today {
                    Section("Daybook · " + today.zone) {
                        Text(today.planner.message ?? "Connect Daybook on your PC.")
                        if let goal = today.planner.goal {
                            let logged = today.planner.calories ?? 0
                            Text("\(Int(logged)) of \(Int(goal)) kcal")
                            ProgressView(value: min(logged, goal), total: goal)
                            Text("\(Int(abs(goal - logged))) kcal " + (logged > goal ? "over" : "remaining"))
                        }
                    }
                    Section("Calendar") {
                        if !today.agenda.failed.isEmpty { Text("Some calendars are unavailable.") }
                        ForEach(today.agenda.events.indices, id: \.self) { i in
                            let event = today.agenda.events[i]
                            if let date = event.date {
                                VStack(alignment: .leading) {
                                    Text(event.title).font(.headline)
                                    Text(date.formatted()).foregroundStyle(.secondary)
                                    if !event.location.isEmpty && !event.allDay && date > Date() {
                                        NavigationLink(event.location) { TripView(address: event.location, date: date) }
                                    }
                                }
                            }
                        }
                    }
                }
                Section("Apple Health") {
                    Button("Read steps on this iPhone") {
                        client.perform {
                            steps = try await Health.steps()
                            if steps == nil { client.status = "No step data available." }
                        }
                    }
                    if let steps { Text("Today: \(steps) steps") }
                }
                Button("Refresh") { client.perform { try await client.refresh() } }
                Button("Lock Mai", role: .destructive) { client.lock() }.disabled(client.busy)
            }.navigationTitle("Today")
        }
    }
}
