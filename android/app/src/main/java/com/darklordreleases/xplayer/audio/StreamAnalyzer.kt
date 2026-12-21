package com.darklordreleases.xplayer.audio

import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sqrt

/** Lista de bytes sin boxing, para buffers de analisis. */
private class ByteList(initial: Int = 4096) {
    private var data = ByteArray(initial)
    var size = 0
        private set

    private fun ensure(extra: Int) {
        if (size + extra > data.size) {
            var cap = data.size * 2
            while (cap < size + extra) cap *= 2
            data = data.copyOf(cap)
        }
    }

    fun add(v: Int) {
        ensure(1)
        data[size++] = v.toByte()
    }

    fun add2(a: Int, b: Int) {
        ensure(2)
        data[size++] = a.toByte()
        data[size++] = b.toByte()
    }

    fun toArray(): ByteArray = data.copyOf(size)
}

/**
 * Analiza PCM en memoria y guarda datos indexados por tiempo para reproducir
 * las visualizaciones como la version de PC:
 *  - picos L/R de alta resolucion + pesos de banda (waveform estilo Serato)
 *  - fotogramas (hop 1024): espectrograma, osciloscopio, espectro y estereometro
 *  - BPM, KEY Camelot y rejilla de beats
 */
class StreamAnalyzer(
    sr: Int,
    channels: Int,
    durationMs: Long = 0L,
    private val onProgress: (Float) -> Unit = {}
) {
    companion object {
        const val PEAK_BLOCK = 64
        const val TEMPO_N = 2048
        const val TEMPO_HOP = 1024
        const val KEY_N = 4096
        const val KEY_HOP = 2048
        const val FRAME_HOP = 1024
        const val SPEC_H = 128
        const val N_BARS = 96
        const val OSC_N = 256
        const val OSC_WINDOW = 1024
        const val STEREO_SIZE = 128
        const val ST_POINTS = 64
        const val BG = 0xFF030303.toInt()
        const val ENC_16 = 2
        const val ENC_8 = 3
        const val ENC_FLOAT = 4
        const val ENC_24 = 21
        const val ENC_32 = 22
        private val MAJOR = doubleArrayOf(6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
        private val MINOR = doubleArrayOf(6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)
        // Mapa de calor negro -> carmesi -> rojo -> naranja -> amarillo.
        private val HEAT = arrayOf(
            floatArrayOf(0.00f, 0f, 0f, 0f),
            floatArrayOf(0.12f, 40f, 4f, 10f),
            floatArrayOf(0.28f, 90f, 8f, 20f),
            floatArrayOf(0.45f, 150f, 12f, 32f),
            floatArrayOf(0.58f, 200f, 20f, 46f),
            floatArrayOf(0.70f, 235f, 36f, 66f),
            floatArrayOf(0.82f, 250f, 90f, 90f),
            floatArrayOf(0.92f, 255f, 160f, 110f),
            floatArrayOf(1.00f, 255f, 235f, 200f)
        )
    }

    private val safeSr = if (sr > 0) sr else 44100
    private val safeCh = if (channels > 0) channels else 2
    private val peaks = FloatList(8192)
    private var pMinL = 0f; private var pMaxL = 0f; private var pMinR = 0f; private var pMaxR = 0f
    private var pCount = 0
    private var peakBlocks = 0

    // Progreso del escaneo
    private val totalFrames: Long = if (durationMs > 0L) durationMs * safeSr / 1000L else 0L
    private var framesFed = 0L
    private var lastProgress = -1f

    // Tempo + ventanas (ventana de 2048, hop 1024)
    private val fftT = Fft(TEMPO_N)
    private val winT = FloatArray(TEMPO_N) { (0.5 - 0.5 * Math.cos(2.0 * Math.PI * it / (TEMPO_N - 1))).toFloat() }
    private val winGainT = (winT.sum() * 0.5f).coerceAtLeast(1e-6f)
    private val bufT = FloatArray(TEMPO_N)
    private val stL = FloatArray(TEMPO_N)
    private val stR = FloatArray(TEMPO_N)
    private var fillT = 0
    private val reT = FloatArray(TEMPO_N); private val imT = FloatArray(TEMPO_N)
    private val prevMag = FloatArray(TEMPO_N / 2 + 1)
    private val magT = FloatArray(TEMPO_N / 2 + 1)
    private var havePrev = false
    private val flux = FloatList(2048)

    // Key
    private val fftK = Fft(KEY_N)
    private val winK = FloatArray(KEY_N) { (0.5 - 0.5 * Math.cos(2.0 * Math.PI * it / (KEY_N - 1))).toFloat() }
    private val bufK = FloatArray(KEY_N)
    private var fillK = 0
    private val reK = FloatArray(KEY_N); private val imK = FloatArray(KEY_N)
    private val chroma = DoubleArray(12)
    private val pcOfBin = IntArray(KEY_N / 2 + 1) { -1 }

    // Datos por fotograma (para las 4 ventanas y el color del waveform)
    private val specCols = ByteList(16384)
    private val oscFrames = ByteList(32768)
    private val spectrumFrames = ByteList(16384)
    private val stereoFrames = ByteList(16384)
    private val waveBands = ByteList(4096)
    private var frameCount = 0
    private val specAcc = FloatArray(SPEC_H)
    private val specRowOfBin = IntArray(TEMPO_N / 2 + 1) { -1 }
    private val specRowCount = FloatArray(SPEC_H) { 1f }
    private val heatLut = IntArray(256)
    private val barStart = IntArray(N_BARS)
    private val barEnd = IntArray(N_BARS)
    private val oscOut = FloatArray(OSC_WINDOW)

    init {
        for (i in 1..KEY_N / 2) {
            val f = i.toDouble() * safeSr / KEY_N
            if (f >= 60.0 && f <= 2000.0) {
                val pc = Math.round(69 + 12 * Math.log(f / 440.0) / Math.log(2.0)).toInt()
                pcOfBin[i] = ((pc % 12) + 12) % 12
            }
        }
        // LUT de calor
        for (i in 0 until 256) {
            val v = i / 255f
            var k = 0
            while (k < HEAT.size - 2 && v > HEAT[k + 1][0]) k++
            val a = HEAT[k]; val b = HEAT[k + 1]
            val t = ((v - a[0]) / (b[0] - a[0])).coerceIn(0f, 1f)
            val r = (a[1] + (b[1] - a[1]) * t).toInt().coerceIn(0, 255)
            val g = (a[2] + (b[2] - a[2]) * t).toInt().coerceIn(0, 255)
            val bl = (a[3] + (b[3] - a[3]) * t).toInt().coerceIn(0, 255)
            heatLut[i] = (0xFF shl 24) or (r shl 16) or (g shl 8) or bl
        }
        // Filas logaritmicas del espectrograma (30 Hz .. 16 kHz) para FFT de 2048.
        run {
            val rMin = 30.0
            val rMax = min(16000.0, safeSr * 0.48)
            for (r in 0 until SPEC_H) {
                val lo = rMin * (rMax / rMin).pow(r.toDouble() / SPEC_H)
                val hi = rMin * (rMax / rMin).pow((r + 1.0) / SPEC_H)
                val b0 = (lo * TEMPO_N / safeSr).toInt().coerceIn(0, TEMPO_N / 2)
                val b1 = max(b0 + 1, (hi * TEMPO_N / safeSr).toInt()).coerceAtMost(TEMPO_N / 2 + 1)
                for (b in b0 until b1) if (b in specRowOfBin.indices && specRowOfBin[b] < 0) {
                    specRowOfBin[b] = r
                    specRowCount[r] += 1f
                }
            }
        }
        // Barras del espectro (96, 25 Hz .. 20 kHz)
        run {
            val fMin = 25.0
            val fMax = min(20000.0, safeSr * 0.48)
            val edges = DoubleArray(N_BARS + 1) { fMin * (fMax / fMin).pow(it.toDouble() / N_BARS) }
            for (i in 0 until N_BARS) {
                val b0 = (edges[i] * TEMPO_N / safeSr).toInt().coerceIn(0, TEMPO_N / 2 - 1)
                val b1 = max(b0 + 1, (edges[i + 1] * TEMPO_N / safeSr).toInt()).coerceAtMost(TEMPO_N / 2)
                barStart[i] = b0
                barEnd[i] = b1
            }
        }
    }

    fun feed(buf: ByteBuffer, encoding: Int) {
        buf.order(ByteOrder.LITTLE_ENDIAN)
        val ch = safeCh
        val bytesPer = when (encoding) {
            ENC_FLOAT, ENC_32 -> 4
            ENC_24 -> 3
            ENC_8 -> 1
            else -> 2
        }
        val frameBytes = bytesPer * ch
        while (buf.remaining() >= frameBytes) {
            val base = buf.position()
            val l: Float
            val r: Float
            when (encoding) {
                ENC_FLOAT -> {
                    l = buf.getFloat(base)
                    r = if (ch >= 2) buf.getFloat(base + 4) else l
                }
                ENC_32 -> {
                    l = buf.getInt(base) / 2147483648f
                    r = if (ch >= 2) buf.getInt(base + 4) / 2147483648f else l
                }
                ENC_24 -> {
                    l = read24(buf, base) / 8388608f
                    r = if (ch >= 2) read24(buf, base + 3) / 8388608f else l
                }
                ENC_8 -> {
                    l = ((buf.get(base).toInt() and 0xFF) - 128) / 128f
                    r = if (ch >= 2) (((buf.get(base + 1).toInt() and 0xFF) - 128) / 128f) else l
                }
                else -> {
                    l = buf.getShort(base) / 32768f
                    r = if (ch >= 2) buf.getShort(base + 2) / 32768f else l
                }
            }
            buf.position(base + frameBytes)
            onFrame(l, r)
        }
    }

    private fun read24(buf: ByteBuffer, off: Int): Int {
        val b0 = buf.get(off).toInt() and 0xFF
        val b1 = buf.get(off + 1).toInt() and 0xFF
        val b2 = buf.get(off + 2).toInt()
        return ((b0 or (b1 shl 8) or (b2 shl 16)) shl 8) shr 8
    }

    private fun onFrame(l: Float, r: Float) {
        framesFed++
        if (totalFrames > 0L && (framesFed and 2047L) == 0L) {
            val p = (framesFed.toFloat() / totalFrames).coerceIn(0f, 0.99f)
            if (p - lastProgress >= 0.005f) {
                lastProgress = p
                onProgress(p)
            }
        }
        // Picos L/R de alta resolucion (bloques de 64 muestras).
        if (pCount == 0) {
            pMinL = l; pMaxL = l; pMinR = r; pMaxR = r
        } else {
            if (l < pMinL) pMinL = l
            if (l > pMaxL) pMaxL = l
            if (r < pMinR) pMinR = r
            if (r > pMaxR) pMaxR = r
        }
        pCount++
        if (pCount >= PEAK_BLOCK) {
            peaks.add(pMinL); peaks.add(pMaxL); peaks.add(pMinR); peaks.add(pMaxR)
            peakBlocks++
            pCount = 0
        }
        val mono = (l + r) * 0.5f
        val idx = fillT
        bufT[idx] = mono
        stL[idx] = l
        stR[idx] = r
        fillT++
        if (fillT == TEMPO_N) {
            processFrame()
            System.arraycopy(bufT, TEMPO_HOP, bufT, 0, TEMPO_N - TEMPO_HOP)
            System.arraycopy(stL, TEMPO_HOP, stL, 0, TEMPO_N - TEMPO_HOP)
            System.arraycopy(stR, TEMPO_HOP, stR, 0, TEMPO_N - TEMPO_HOP)
            fillT = TEMPO_N - TEMPO_HOP
        }
        // Ventana de key
        bufK[fillK++] = mono
        if (fillK == KEY_N) {
            processKey()
            System.arraycopy(bufK, KEY_HOP, bufK, 0, KEY_N - KEY_HOP)
            fillK = KEY_N - KEY_HOP
        }
    }

    private fun processFrame() {
        java.util.Arrays.fill(reT, 0f); java.util.Arrays.fill(imT, 0f)
        for (i in 0 until TEMPO_N) reT[i] = bufT[i] * winT[i]
        fftT.transform(reT, imT)
        var diff = 0f
        for (i in 0..TEMPO_N / 2) {
            val mag = sqrt(reT[i] * reT[i] + imT[i] * imT[i]) / winGainT
            magT[i] = mag
            if (havePrev) {
                val d = mag - prevMag[i]
                if (d > 0f) diff += d
            }
            prevMag[i] = mag
        }
        havePrev = true
        flux.add(diff)

        // Espectro (barras), bandas (graves/medios/agudos) y filas del espectrograma.
        java.util.Arrays.fill(specAcc, 0f)
        var eLow = 0.0
        var eMid = 0.0
        var eHigh = 0.0
        val half = TEMPO_N / 2
        for (b in 0..half) {
            val m = magT[b]
            val m2 = (m * m).toDouble()
            val f = b.toFloat() * safeSr / TEMPO_N
            if (f < 220f) eLow += m2 else if (f >= 2200f) eHigh += m2 else eMid += m2
            val row = specRowOfBin[b]
            if (row >= 0) specAcc[row] += m
        }
        for (i in 0 until N_BARS) {
            val a = barStart[i]; val b = barEnd[i]
            var sum = 0.0
            for (k in a until b) {
                val m = magT[k].toDouble()
                sum += m * m
            }
            val rms = sqrt(sum / max(1, b - a))
            val db = 20.0 * log10(rms + 1e-9)
            spectrumFrames.add(((db + 90.0) / 90.0 * 255.0).roundToInt().coerceIn(0, 255))
        }
        val wl = sqrt(max(eLow, 0.0))
        val wm = sqrt(max(eMid, 0.0))
        val wh = sqrt(max(eHigh, 0.0))
        val wt = wl + wm + wh
        val bl: Int
        val bm: Int
        val bh: Int
        if (wt > 1e-12) {
            bl = (wl / wt * 255.0).roundToInt().coerceIn(0, 255)
            bm = (wm / wt * 255.0).roundToInt().coerceIn(0, 255)
            bh = (wh / wt * 255.0).roundToInt().coerceIn(0, 255)
        } else {
            bl = 87; bm = 84; bh = 84
        }
        waveBands.add(bl); waveBands.add(bm); waveBands.add(bh)

        // Columna del espectrograma (128 filas), como en la version de PC.
        for (r in 0 until SPEC_H) {
            val avg = specAcc[r] / specRowCount[r]
            val db = 20.0 * log10(avg + 1e-9)
            val v = ((db + 80.0) / 75.0).coerceIn(0.0, 1.0).pow(0.85)
            specCols.add((v * 255.0).roundToInt().coerceIn(0, 255))
        }

        // Osciloscopio: ventana de 1024 muestras con disparo en cruce ascendente
        // por cero (igual que la version de PC), decimada a 256 muestras.
        val limit = TEMPO_N - OSC_WINDOW
        var start = limit
        for (i in (limit - 2) downTo 0) {
            if (bufT[i] < 0f && bufT[i + 1] >= 0f) {
                start = i + 1
                break
            }
        }
        for (i in 0 until OSC_WINDOW) oscOut[i] = bufT[start + i]
        val oscStride = OSC_WINDOW / OSC_N
        for (i in 0 until OSC_N) {
            val v = oscOut[i * oscStride].coerceIn(-1f, 1f)
            oscFrames.add((v * 127f).roundToInt().coerceIn(-128, 127))
        }

        // Estereometro: banda dominante + 64 puntos mid/side de la ventana.
        val band = if (wl >= wm && wl >= wh) 0 else if (wm >= wh) 1 else 2
        stereoFrames.add(band)
        val maxIdx = STEREO_SIZE - 1
        val step = TEMPO_N / ST_POINTS
        for (p in 0 until ST_POINTS) {
            val k = p * step
            val l = stL[k]; val r = stR[k]
            val mid = (l + r) * 0.70710678f
            val side = (l - r) * 0.70710678f
            var px = ((side * 0.80f + 1f) * 0.5f * maxIdx).roundToInt()
            var py = ((1f - mid * 0.80f) * 0.5f * maxIdx).roundToInt()
            if (px < 0 || px > maxIdx || py < 0 || py > maxIdx) {
                px = 255; py = 255
            }
            stereoFrames.add2(px, py)
        }
        frameCount++
    }

    private fun processKey() {
        java.util.Arrays.fill(reK, 0f); java.util.Arrays.fill(imK, 0f)
        for (i in 0 until KEY_N) reK[i] = bufK[i] * winK[i]
        fftK.transform(reK, imK)
        for (i in 1..KEY_N / 2) {
            val pc = pcOfBin[i]
            if (pc >= 0) chroma[pc] += sqrt(reK[i] * reK[i] + imK[i] * imK[i]).toDouble()
        }
    }

    fun finish(): TrackAnalysis {
        if (pCount > 0) {
            peaks.add(pMinL); peaks.add(pMaxL); peaks.add(pMinR); peaks.add(pMaxR)
            peakBlocks++
            pCount = 0
        }
        var bpm: Float? = null
        var origin = 0f
        var period = 0f
        val res = detectTempo(flux.toArray())
        if (res != null) {
            bpm = res.first
            origin = res.second
            period = res.third
        }
        val key = detectKey()
        onProgress(1f)
        return TrackAnalysis(
            bpm = bpm,
            key = key,
            beatOrigin = origin,
            beatPeriod = period,
            peaks = peaks.toArray(),
            peakRate = safeSr / PEAK_BLOCK.toFloat(),
            hasAudio = peakBlocks > 0,
            frameCount = frameCount,
            frameHop = FRAME_HOP,
            sampleRate = safeSr,
            specCols = specCols.toArray(),
            specH = SPEC_H,
            oscFrames = oscFrames.toArray(),
            oscN = OSC_N,
            spectrumFrames = spectrumFrames.toArray(),
            spectrumBars = N_BARS,
            stereoFrames = stereoFrames.toArray(),
            stereoSize = STEREO_SIZE,
            stereoPoints = ST_POINTS,
            waveBands = waveBands.toArray(),
            heatLut = heatLut.copyOf()
        )
    }

    private fun detectTempo(fluxArr: FloatArray): Triple<Float, Float, Float>? {
        val n = fluxArr.size
        val fps = safeSr.toFloat() / TEMPO_HOP
        if (n < 16) return null
        val w = max(3, (fps * 0.5f).roundToInt() or 1)
        val half = w / 2
        val env = DoubleArray(n)
        // media local con suma prefija
        val pre = DoubleArray(n + 1)
        for (i in 0 until n) pre[i + 1] = pre[i] + fluxArr[i]
        for (i in 0 until n) {
            val a = max(0, i - half)
            val b = (i + half + 1).coerceAtMost(n)
            val mean = (pre[b] - pre[a]) / (b - a)
            env[i] = max(0.0, fluxArr[i] - mean.toDouble())
        }
        var mean = 0.0
        for (v in env) mean += v
        mean /= n
        var variance = 0.0
        for (v in env) variance += (v - mean) * (v - mean)
        val std = sqrt(variance / n)
        if (std <= 1e-12) return null
        for (i in 0 until n) env[i] = (env[i] - mean) / std

        val lmin = max(2, floor(fps * 60.0 / 200.0).toInt())
        val lmax = min(n - 2, ceil(fps * 60.0 / 58.0).toInt())
        if (lmax <= lmin + 2) return null
        var ac0 = 0.0
        for (v in env) ac0 += v * v
        if (ac0 <= 0.0) return null
        var bestScore = Double.NEGATIVE_INFINITY
        var bestLag = -1
        val ac = DoubleArray(lmax + 2)
        for (lag in (lmin - 1).coerceAtLeast(1)..lmax + 1) {
            var s = 0.0
            var i = 0
            val lim = n - lag
            while (i < lim) { s += env[i] * env[i + lag]; i++ }
            ac[lag] = s / ac0
        }
        for (lag in lmin..lmax) {
            val bpmLag = 60.0 * fps / lag
            val prior = Math.exp(-0.5 * Math.pow(Math.log(bpmLag / 120.0) / Math.log(2.0) / 0.9, 2.0))
            val score = ac[lag] * prior
            if (score > bestScore) { bestScore = score; bestLag = lag }
        }
        if (bestLag <= 0) return null
        val a = ac[bestLag - 1]; val b = ac[bestLag]; val c = ac[bestLag + 1]
        val den = a - 2 * b + c
        val delta = if (abs(den) > 1e-12) 0.5 * (a - c) / den else 0.0
        val lf = bestLag + delta.coerceIn(-0.5, 0.5)
        val bpm = (60.0 * fps / lf).toFloat()

        // Fase del beat
        fun score(phi: Double): Double {
            var s = 0.0
            var k = 0
            while (true) {
                val idx = Math.round(phi + k * lf).toInt()
                if (idx >= n) break
                if (idx >= 0) s += env[idx]
                k++
            }
            return s
        }
        var phi0 = 0.0
        var bestPhi = Double.NaN
        val steps = 96
        for (i in 0 until steps) {
            val phi = lf * i / steps
            val s = score(phi)
            if (bestPhi.isNaN() || s > bestPhi) { bestPhi = s; phi0 = phi }
        }
        var phi = phi0
        var fineBest = Double.NaN
        for (i in 0..64) {
            val p = phi0 - lf / 32.0 + (lf / 16.0) * i / 64.0
            val s = score(p)
            if (fineBest.isNaN() || s > fineBest) { fineBest = s; phi = p }
        }
        val period = (60.0 / bpm).toFloat()
        val origin = (((phi * TEMPO_HOP + TEMPO_N * 0.5) / safeSr) % period).toFloat()
        return Triple(bpm, origin, period)
    }

    private fun detectKey(): String? {
        var sum = 0.0
        for (v in chroma) sum += v
        if (sum <= 0.0 || chroma.any { !it.isFinite() }) return null
        var bestR = -2.0
        var bestTonic = -1
        var bestMode = 0
        for (tonic in 0 until 12) {
            for (mode in 0..1) {
                val prof = if (mode == 0) MAJOR else MINOR
                val rolled = DoubleArray(12) { prof[(it - tonic + 12) % 12] }
                val r = pearson(chroma, rolled)
                if (r.isFinite() && r > bestR) {
                    bestR = r; bestTonic = tonic; bestMode = mode
                }
            }
        }
        if (bestTonic < 0) return null
        return if (bestMode == 0) Camelot.majorCode(bestTonic) else Camelot.minorCode(bestTonic)
    }

    private fun pearson(x: DoubleArray, y: DoubleArray): Double {
        val n = x.size
        var sx = 0.0; var sy = 0.0
        for (i in 0 until n) { sx += x[i]; sy += y[i] }
        val mx = sx / n; val my = sy / n
        var num = 0.0; var dx = 0.0; var dy = 0.0
        for (i in 0 until n) {
            val a = x[i] - mx; val b = y[i] - my
            num += a * b; dx += a * a; dy += b * b
        }
        val den = sqrt(dx * dy)
        return if (den <= 1e-12) 0.0 else num / den
    }
}
