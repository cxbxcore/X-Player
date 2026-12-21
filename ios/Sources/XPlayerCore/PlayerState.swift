import Foundation

/// Estado de reproduccion observable. Equivalente a `PlayerUiState` en PlayerScreen.kt.
public struct PlayerUiState: Equatable {
    public var isPlaying: Bool = false
    public var mediaId: Int64? = nil
    public var positionMs: Int64 = 0
    public var durationMs: Int64 = 0
    public var repeatMode: Int = 0 // 0 off, 1 all, 2 one
    public var active: Bool = false
    public var hasMedia: Bool = false

    public init() {}
}

/// Resultado del analisis de una pista (estructura reducida). Equivalente a `audio/TrackAnalysis.kt`.
public struct TrackAnalysis: Equatable {
    public var bpm: Float? = nil
    public var key: String? = nil
    public var beatOrigin: Float = 0
    public var beatPeriod: Float = 0
    public var peaks: [Float] = []
    public var peakRate: Float = 0
    public var hasAudio: Bool = false
    public var frameCount: Int = 0
    public var frameHop: Int = 1024
    public var sampleRate: Int = 44100

    public init() {}

    public func bpmText() -> String {
        guard let b = bpm else { return "--" }
        let r = Int(b.rounded())
        if abs(b - Float(r)) < 0.2 { return String(r) }
        return String(format: "%.1f", b)
    }

    public func toggleBpm() -> TrackAnalysis {
        var copy = self
        guard let b = bpm, b > 0 else { return self }
        if b <= 102 {
            copy.bpm = b * 2
            if copy.beatPeriod > 0 { copy.beatPeriod /= 2 }
        } else {
            copy.bpm = b / 2
            if copy.beatPeriod > 0 { copy.beatPeriod *= 2 }
        }
        return copy
    }

    public func withKey(_ code: String?) -> TrackAnalysis {
        var copy = self
        copy.key = code
        return copy
    }

    public func withBpm(_ value: Float?) -> TrackAnalysis {
        var copy = self
        copy.bpm = value
        if let v = value, v > 0 { copy.beatPeriod = 60 / v } else { copy.beatPeriod = 0 }
        return copy
    }
}
