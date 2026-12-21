import MapKit
import UserNotifications

enum Departure {
    // Request an ETA only for the user-selected trip. No continuous tracking.
    static func estimate(from origin: String, to destination: String) async throws -> TimeInterval {
        let geocoder = CLGeocoder()
        guard let start = try await geocoder.geocodeAddressString(origin).first,
              let end = try await geocoder.geocodeAddressString(destination).first else {
            throw MaiError.address
        }
        let request = MKDirections.Request()
        request.source = MKMapItem(placemark: MKPlacemark(placemark: start))
        request.destination = MKMapItem(placemark: MKPlacemark(placemark: end))
        request.transportType = .automobile
        return try await MKDirections(request: request).calculateETA().expectedTravelTime
    }

    static func schedule(for event: Date, travel: TimeInterval) async throws -> Bool {
        let center = UNUserNotificationCenter.current()
        let key = "mai.departure.\(event.timeIntervalSince1970)"
        guard try await center.requestAuthorization(options: [.alert, .sound]) else { throw MaiError.failed }
        let delay = event.timeIntervalSinceNow - travel - 600
        guard delay > 1 else {
            center.removePendingNotificationRequests(withIdentifiers: [key])
            return false
        }
        let message = UNMutableNotificationContent()
        message.title = "Mai"
        message.body = "Time to leave. Check current traffic before heading out."
        message.sound = .default
        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: delay, repeats: false)
        try await center.add(UNNotificationRequest(identifier: key, content: message, trigger: trigger))
        return true
    }
}
