import HealthKit

/// Health data stays on the iPhone. Daybook never receives step or energy samples.
enum Health {
    static func saveMeal(_ calories: Int, id: String, at date: Date) async throws {
        guard HKHealthStore.isHealthDataAvailable(), calories > 0 else { throw MaiError.failed }
        let store = HKHealthStore()
        let type = HKQuantityType(.dietaryEnergyConsumed)
        try await store.requestAuthorization(toShare: [type], read: [])
        let sample = HKQuantitySample(type: type,
                                      quantity: HKQuantity(unit: .kilocalorie(), doubleValue: Double(calories)),
                                      start: date, end: date,
                                      metadata: [HKMetadataKeySyncIdentifier: "mai-" + id,
                                                 HKMetadataKeySyncVersion: 1])
        try await store.save(sample)
    }

    static func steps() async throws -> Int? {
        guard HKHealthStore.isHealthDataAvailable() else { throw MaiError.failed }
        let store = HKHealthStore()
        let type = HKQuantityType(.stepCount)
        try await store.requestAuthorization(toShare: [], read: [type])
        let now = Date()
        let range = HKQuery.predicateForSamples(withStart: Calendar.current.startOfDay(for: now), end: now)
        let query = HKStatisticsQueryDescriptor(predicate: .quantitySample(type: type, predicate: range),
                                               options: .cumulativeSum)
        let statistics = try await query.result(for: store)
        return statistics?.sumQuantity().map { Int($0.doubleValue(for: .count())) }
    }
}
