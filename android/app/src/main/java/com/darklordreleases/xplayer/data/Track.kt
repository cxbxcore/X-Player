package com.darklordreleases.xplayer.data

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

data class Track(
    val id: Long,
    val uri: String,
    val title: String,
    val artist: String,
    val album: String,
    val albumArtist: String,
    val genre: String?,
    val year: Int,
    val durationMs: Long,
    val dateAddedSec: Long,
    val trackNumber: Int,
    val path: String?
) {
    val addedDateText: String
        get() = SimpleDateFormat("dd MMM yyyy", Locale.getDefault()).format(Date(dateAddedSec * 1000L))
}

fun formatTime(ms: Long): String {
    val totalSec = (if (ms < 0) 0 else ms) / 1000
    val m = totalSec / 60
    val s = totalSec % 60
    return "%d:%02d".format(m, s)
}
