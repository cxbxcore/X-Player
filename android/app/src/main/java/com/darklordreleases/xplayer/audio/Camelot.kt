package com.darklordreleases.xplayer.audio

/** Notacion Camelot y paleta de colores de X-Player. */
object Camelot {
    private val MAJOR = listOf("8B", "3B", "10B", "5B", "12B", "7B", "2B", "9B", "4B", "11B", "6B", "1B")
    private val MINOR = listOf("5A", "12A", "7A", "2A", "9A", "4A", "11A", "6A", "1A", "8A", "3A", "10A")
    private val NOTES = listOf("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    private val PALETTE = longArrayOf(
        0, 0xFFFF4D4D, 0xFFFF8A3D, 0xFFFFB300, 0xFFFFE600, 0xFFB6E33B, 0xFF3DDC84,
        0xFF1DE9B6, 0xFF00D2FF, 0xFF3D7BFF, 0xFF8B5CF6, 0xFFD24DFF, 0xFFFF4DA6
    )

    fun majorCode(tonic: Int): String = MAJOR[((tonic % 12) + 12) % 12]
    fun minorCode(tonic: Int): String = MINOR[((tonic % 12) + 12) % 12]

    fun allCodes(): List<String> = (1..12).flatMap { listOf("${it}A", "${it}B") }

    fun toName(code: String?): String {
        if (code.isNullOrBlank()) return ""
        val c = code.uppercase()
        val idxM = MAJOR.indexOf(c)
        if (idxM >= 0) return NOTES[idxM]
        val idxm = MINOR.indexOf(c)
        if (idxm >= 0) return NOTES[idxm] + "m"
        return ""
    }

    /** Convierte un tag de tono (Camelot tipo "8B" o clasico tipo "Am") a Camelot. */
    fun normalize(raw: String?): String? {
        val s = raw?.trim()?.uppercase() ?: return null
        if (s.isEmpty()) return null
        if (Regex("^(1[0-2]|[1-9])[AB]$").matches(s)) return s
        val m = Regex("^([A-G][#B]?)(M|MIN|MAJOR|MINOR)?$").matches(s)
        if (m) {
            val root = s.takeWhile { it != 'M' && it != 'm' }
            val minor = s.length > root.length
            val fixedRoot = when (root) {
                "DB" -> "C#"; "EB" -> "D#"; "GB" -> "F#"; "AB" -> "G#"; "BB" -> "A#"; "CB" -> "B"; "FB" -> "E"
                else -> root
            }
            val tonic = NOTES.indexOf(fixedRoot)
            if (tonic >= 0) return if (minor) MINOR[tonic] else MAJOR[tonic]
        }
        return null
    }

    fun color(code: String?): Long {
        if (code.isNullOrBlank()) return 0xFF55555F
        val n = code.dropLast(1).toIntOrNull() ?: return 0xFF55555F
        val base = PALETTE.getOrElse(n) { 0xFF888888 }
        return if (code.endsWith("B", ignoreCase = true)) lighten(base, 0.08f) else base
    }

    private fun lighten(argb: Long, f: Float): Long {
        val r = ((argb shr 16) and 0xFF)
        val g = ((argb shr 8) and 0xFF)
        val b = (argb and 0xFF)
        fun up(v: Long) = (v + ((255 - v) * f).toLong()).coerceAtMost(255)
        return 0xFF000000L or (up(r) shl 16) or (up(g) shl 8) or up(b)
    }
}
