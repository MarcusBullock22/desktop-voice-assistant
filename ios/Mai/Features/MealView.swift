import SwiftUI

struct MealView: View {
    @EnvironmentObject private var client: Client
    @State private var meal = ""
    @State private var memo = ""
    @State private var calories = ""
    @State private var goal = ""
    @State private var draft: Estimate?
    @State private var receipt = ""
    @State private var pendingHealth: (Int, String, Date)?
    @State private var outcome = ""

    var body: some View {
        NavigationStack {
            Form {
                Section("Dictate with the keyboard microphone") {
                    TextField("For breakfast I had…", text: $meal, axis: .vertical)
                        .onChange(of: meal) { _, _ in draft = nil }
                    Button("Estimate portions") {
                        client.perform {
                            let value: Estimate = try await client.request("api/meals/estimate", ["description": meal])
                            draft = value
                            calories = value.calories.map { String($0) } ?? ""
                            receipt = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
                        }
                    }.disabled(meal.isEmpty)
                }
                if let draft {
                    Section("Review · " + draft.day) {
                        Text(draft.items.joined(separator: "\n"))
                        if !draft.unknown.isEmpty {
                            Text("Enter the full total including " + draft.unknown.joined(separator: ", "))
                        }
                        TextField("Total kcal", text: $calories).keyboardType(.numberPad)
                        TextField("Eating habits memo", text: $memo, axis: .vertical)
                        Button("Confirm and add to Daybook") { save(draft) }
                            .disabled(!draft.enabled || (Int(calories) ?? 0) < 1)
                    }
                }
                if !outcome.isEmpty { Text(outcome) }
                if let entry = pendingHealth {
                    Button("Also save \(entry.0) kcal to Apple Health") {
                        client.perform {
                            try await Health.saveMeal(entry.0, id: entry.1, at: entry.2)
                            pendingHealth = nil
                            outcome += " Saved to Health."
                        }
                    }
                }
                Section("Daily target") {
                    TextField("Goal in kcal", text: $goal).keyboardType(.numberPad)
                    Button("Save goal to Daybook") {
                        guard let value = Int(goal) else { return }
                        client.perform {
                            let _: Goal = try await client.request("api/meals/goal", ["confirmed": true, "calories": value])
                            try await client.refresh()
                        }
                    }.disabled(client.today?.mealWrites != true || (Int(goal) ?? 0) < 1)
                }
            }.disabled(client.busy).navigationTitle("Meals")
        }
    }

    private func save(_ preview: Estimate) {
        guard let amount = Int(calories) else { return }
        client.perform {
            let saved: Saved = try await client.request("api/meals/save", [
                "confirmed": true, "id": receipt, "day": preview.day,
                "description": meal, "memo": memo, "calories": amount
            ])
            pendingHealth = (amount, receipt, Date())
            outcome = "Daybook total: \(Int(saved.total)) kcal"
            meal = ""
            memo = ""
            draft = nil
            try await client.refresh()
        }
    }
}
