import Foundation
import Combine

// Pairing keys stay in memory only. Never forward them across a redirect.
final class PrivateTransport: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

@MainActor
final class Client: ObservableObject {
    @Published var today: Briefing?
    @Published var status = ""
    @Published var busy = false
    @Published var paired = false
    private var server: URL?
    private var session = Client.makeSession()

    private static func makeSession() -> URLSession {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 40
        return URLSession(configuration: config, delegate: PrivateTransport(), delegateQueue: nil)
    }

    static func endpoint(_ input: String) throws -> URL {
        guard let url = URL(string: input), url.scheme == "https",
              url.host?.hasSuffix(".ts.net") == true, url.user == nil, url.password == nil,
              url.query == nil, url.fragment == nil, url.port == nil,
              url.path.isEmpty || url.path == "/" else { throw MaiError.address }
        return url
    }

    func request<T: Decodable>(_ path: String, _ body: [String: Any]? = nil) async throws -> T {
        guard let server else { throw MaiError.pairing }
        var req = URLRequest(url: server.appendingPathComponent(path))
        if let body {
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("1", forHTTPHeaderField: "X-Mai")
            req.httpBody = try JSONSerialization.data(withJSONObject: body)
        }
        let (data, response) = try await session.data(for: req)
        switch (response as? HTTPURLResponse)?.statusCode {
        case 200: return try JSONDecoder().decode(T.self, from: data)
        case 401: lock(); throw MaiError.pairing
        case 409: throw MaiError.stale
        default: throw MaiError.failed
        }
    }

    func connect(_ host: String, key: String) async throws {
        server = try Self.endpoint(host)
        let result: Paired = try await request("pair", ["key": key])
        paired = result.ok
        try await refresh()
    }

    func refresh() async throws {
        let value: Briefing = try await request("api/today")
        today = value
    }

    func lock() {
        session.invalidateAndCancel()
        session = Self.makeSession()
        server = nil
        today = nil
        paired = false
        status = ""
    }

    func perform(_ work: @escaping @MainActor () async throws -> Void) {
        guard !busy else { return }
        busy = true
        status = ""
        Task {
            defer { busy = false }
            do { try await work() }
            catch { status = error.localizedDescription }
        }
    }
}
