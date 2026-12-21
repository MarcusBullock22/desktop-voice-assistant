import Foundation

struct Briefing: Decodable {
    let planner: Planner
    let agenda: Agenda
    let mealWrites: Bool
    let ai: Bool
    let zone: String

    struct Planner: Decodable {
        let status: String
        let message: String?
        let calories, goal: Double?
    }

    struct Agenda: Decodable {
        let events: [Meeting]
        let failed: [String]
    }
}

struct Meeting: Decodable {
    let title, location, start, end, calendar: String
    let allDay: Bool
    var date: Date? { ISO8601DateFormatter().date(from: start) }
}

struct Estimate: Decodable {
    let items, unknown: [String]
    let calories: Int?
    let day: String
    let enabled: Bool
}

struct Saved: Decodable {
    let total: Double
    let added: Bool
}

struct Answer: Decodable { let answer: String }
struct Paired: Decodable { let ok: Bool }
struct Goal: Decodable { let goal: Double }

enum MaiError: LocalizedError {
    case address, pairing, stale, failed
    var errorDescription: String? {
        switch self {
        case .address: return "Use your private HTTPS .ts.net address."
        case .pairing: return "Pair again with the current PC key."
        case .stale: return "Check Daybook and review a fresh meal estimate."
        case .failed: return "Request failed. Check the PC connection and settings."
        }
    }
}
