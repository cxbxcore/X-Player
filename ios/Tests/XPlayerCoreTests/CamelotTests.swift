import XCTest
@testable import XPlayerCore

final class CamelotTests: XCTestCase {
    func testAllCodesCount() {
        XCTAssertEqual(Camelot.allCodes().count, 24)
    }

    func testToName() {
        XCTAssertEqual(Camelot.toName("8A"), "A")
        XCTAssertEqual(Camelot.toName(nil), "")
    }

    func testColorNonZero() {
        XCTAssertNotEqual(Camelot.color("8A"), UInt32(0))
    }

    func testBpmText() {
        var a = TrackAnalysis()
        a.bpm = 128
        XCTAssertEqual(a.bpmText(), "128")
    }

    func testFormatTime() {
        XCTAssertEqual(formatTime(90000), "1:30")
    }
}
