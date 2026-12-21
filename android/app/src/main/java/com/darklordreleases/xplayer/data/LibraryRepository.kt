package com.darklordreleases.xplayer.data

import android.content.ContentUris
import android.content.Context
import android.provider.MediaStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.withContext

/** Biblioteca local (MediaStore) y favoritos. Sin cache de analisis en disco. */
class LibraryRepository(private val context: Context) {
    private val prefs = context.getSharedPreferences("xplayer", Context.MODE_PRIVATE)

    private val _tracks = MutableStateFlow<List<Track>>(emptyList())
    val tracks: StateFlow<List<Track>> = _tracks

    private val _likes = MutableStateFlow<Set<Long>>(
        prefs.getStringSet("likes", emptySet())?.mapNotNull { it.toLongOrNull() }?.toSet() ?: emptySet()
    )
    val likes: StateFlow<Set<Long>> = _likes

    private val _scanning = MutableStateFlow(false)
    val scanning: StateFlow<Boolean> = _scanning
    private val _progress = MutableStateFlow(0 to 0)
    val progress: StateFlow<Pair<Int, Int>> = _progress

    @Volatile private var loaded = false

    suspend fun ensureLoaded() {
        if (loaded) return
        loaded = true
        scan()
    }

    suspend fun scan() = withContext(Dispatchers.IO) {
        if (_scanning.value) return@withContext
        _scanning.value = true
        try {
            val found = queryMediaStore()
            _tracks.value = found
            _progress.value = found.size to found.size
        } finally {
            _scanning.value = false
        }
    }

    private fun queryMediaStore(): List<Track> {
        val resolver = context.contentResolver
        val base = arrayOf(
            MediaStore.Audio.Media._ID,
            MediaStore.Audio.Media.TITLE,
            MediaStore.Audio.Media.ARTIST,
            MediaStore.Audio.Media.ALBUM,
            MediaStore.Audio.Media.DURATION,
            MediaStore.Audio.Media.DATE_ADDED,
            MediaStore.Audio.Media.TRACK,
            MediaStore.Audio.Media.YEAR,
            MediaStore.Audio.Media.DATA,
            MediaStore.Audio.Media.DISPLAY_NAME
        )
        val full = base + arrayOf("album_artist", "genre")
        val selection = "${MediaStore.Audio.Media.DURATION} > 5000"
        val sort = "${MediaStore.Audio.Media.TITLE} COLLATE NOCASE ASC"

        fun doQuery(cols: Array<String>): List<Track> {
            val out = ArrayList<Track>()
            resolver.query(
                MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, cols, selection, null, sort
            )?.use { c ->
                val iId = c.getColumnIndex(MediaStore.Audio.Media._ID)
                val iTitle = c.getColumnIndex(MediaStore.Audio.Media.TITLE)
                val iArtist = c.getColumnIndex(MediaStore.Audio.Media.ARTIST)
                val iAlbum = c.getColumnIndex(MediaStore.Audio.Media.ALBUM)
                val iDur = c.getColumnIndex(MediaStore.Audio.Media.DURATION)
                val iAdded = c.getColumnIndex(MediaStore.Audio.Media.DATE_ADDED)
                val iTrack = c.getColumnIndex(MediaStore.Audio.Media.TRACK)
                val iYear = c.getColumnIndex(MediaStore.Audio.Media.YEAR)
                val iData = c.getColumnIndex(MediaStore.Audio.Media.DATA)
                val iDisp = c.getColumnIndex(MediaStore.Audio.Media.DISPLAY_NAME)
                val iAlbumArtist = c.getColumnIndex("album_artist")
                val iGenre = c.getColumnIndex("genre")
                while (c.moveToNext()) {
                    val id = c.getLong(iId)
                    val path = if (iData >= 0) c.getString(iData) else null
                    val disp = if (iDisp >= 0) c.getString(iDisp) else null
                    val title = (if (iTitle >= 0) c.getString(iTitle) else null)?.takeIf { it.isNotBlank() }
                        ?: disp ?: "Sin titulo"
                    var artist = (if (iArtist >= 0) c.getString(iArtist) else null)?.takeIf { it.isNotBlank() && it != "<unknown>" }
                    if (artist == null) artist = "Desconocido"
                    val album = (if (iAlbum >= 0) c.getString(iAlbum) else null)?.takeIf { it.isNotBlank() } ?: "Sin album"
                    val albumArtist = (if (iAlbumArtist >= 0) c.getString(iAlbumArtist) else null)?.takeIf { it.isNotBlank() && it != "<unknown>" } ?: artist
                    val genre = (if (iGenre >= 0) c.getString(iGenre) else null)?.takeIf { it.isNotBlank() }
                    out.add(
                        Track(
                            id = id,
                            uri = ContentUris.withAppendedId(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, id).toString(),
                            title = title,
                            artist = artist,
                            album = album,
                            albumArtist = albumArtist,
                            genre = genre,
                            year = if (iYear >= 0) c.getInt(iYear) else 0,
                            durationMs = if (iDur >= 0) c.getLong(iDur) else 0L,
                            dateAddedSec = if (iAdded >= 0) c.getLong(iAdded) else 0L,
                            trackNumber = if (iTrack >= 0) c.getInt(iTrack) else 0,
                            path = path
                        )
                    )
                }
            }
            return out
        }
        return try {
            doQuery(full)
        } catch (t: Throwable) {
            runCatching { doQuery(base) }.getOrDefault(emptyList())
        }
    }

    fun toggleLike(id: Long) {
        val cur = _likes.value
        val next = if (id in cur) cur - id else cur + id
        _likes.value = next
        prefs.edit().putStringSet("likes", next.map { it.toString() }.toSet()).apply()
    }
}
