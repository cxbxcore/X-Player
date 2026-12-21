import Foundation

/// Modelo de pista. Equivalente a `data/Track.kt` del port Android.
public struct Track: Identifiable, Hashable, Codable {
    public let id: Int64
    public let uri: String
    public var title: String
    public var artist: String
    public var album: String
    public var albumArtist: String
    public var genre: String?
    public var year: Int
    public var durationMs: Int64
    public var dateAddedSec: Int64
    public var trackNumber: Int
    public var path: String?

    public init(
        id: Int64,
        uri: String,
        title: String,
        artist: String,
        album: String,
        albumArtist: String? = nil,
        genre: String? = nil,
        year: Int = 0,
        durationMs: Int64 = 0,
        dateAddedSec: Int64 = 0,
        trackNumber: Int = 0,
        path: String? = nil
    ) {
        self.id = id
        self.uri = uri
        self.title = title
        self.artist = artist
        self.album = album
        self.albumArtist = albumArtist ?? artist
        self.genre = genre
        self.year = year
        self.durationMs = durationMs
        self.dateAddedSec = dateAddedSec
        self.trackNumber = trackNumber
        self.path = path
    }
}

public func formatTime(_ ms: Int64) -> String {
    let totalSeconds = max(0, ms / 1000)
    let minutes = totalSeconds / 60
    let seconds = totalSeconds % 60
    return String(format: "%d:%02d", minutes, seconds)
}
