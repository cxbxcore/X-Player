package com.darklordreleases.xplayer.audio

import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * Resultado del analisis de una pista: BPM, KEY Camelot, rejilla de beats y datos
 * indexados por tiempo para el waveform y las 4 ventanas (como la version de PC).
 */
data class TrackAnalysis(
    val bpm: Float? = null,
    val key: String? = null,
    val beatOrigin: Float = 0f,
    val beatPeriod: Float = 0f,
    /** Picos L/R: bloques de 4 floats (minL, maxL, minR, maxR). */
    val peaks: FloatArray = FloatArray(0),
    /** Bloques de picos por segundo. */
    val peakRate: Float = 0f,
    val hasAudio: Boolean = false,
    /** Numero de fotogramas (hop = frameHop muestras). */
    val frameCount: Int = 0,
    val frameHop: Int = 1024,
    val sampleRate: Int = 44100,
    /** Espectrograma: frameCount * specH indices (0..255) en heatLut. */
    val specCols: ByteArray = ByteArray(0),
    val specH: Int = 0,
    /** Osciloscopio: frameCount * oscN muestras int8. */
    val oscFrames: ByteArray = ByteArray(0),
    val oscN: Int = 0,
    /** Espectro: frameCount * spectrumBars bytes (dB -90..0). */
    val spectrumFrames: ByteArray = ByteArray(0),
    val spectrumBars: Int = 0,
    /** Estereometro: por frame, 1 byte de banda + stereoPoints pares (px, py). */
    val stereoFrames: ByteArray = ByteArray(0),
    val stereoSize: Int = 0,
    val stereoPoints: Int = 0,
    /** Pesos de banda por frame (3 bytes: graves, medios, agudos). */
    val waveBands: ByteArray = ByteArray(0),
    val heatLut: IntArray = IntArray(0)
) {
    fun bpmText(): String {
        val b = bpm ?: return "--"
        val r = b.roundToInt()
        return if (abs(b - r) < 0.2f) r.toString() else String.format(java.util.Locale.US, "%.1f", b)
    }

    fun toggleBpm(): TrackAnalysis {
        val b = bpm ?: return this
        return if (b <= 102f) copy(bpm = b * 2f, beatPeriod = if (beatPeriod > 0) beatPeriod / 2f else 0f)
        else copy(bpm = b / 2f, beatPeriod = if (beatPeriod > 0) beatPeriod * 2f else 0f)
    }

    fun withKey(code: String?): TrackAnalysis = copy(key = code)
    fun withBpm(value: Float?): TrackAnalysis = copy(bpm = value, beatPeriod = if (value != null && value > 0) 60f / value else 0f)
}
