import XCTest
@testable import Mai

final class ClientTests: XCTestCase {
    @MainActor func testPrivateHost() throws {
        XCTAssertThrowsError(try Client.endpoint("http://pc.demo.ts.net"))
        XCTAssertThrowsError(try Client.endpoint("https://pc.ts.net.example.org"))
        XCTAssertNoThrow(try Client.endpoint("https://pc.demo.ts.net"))
    }
}
