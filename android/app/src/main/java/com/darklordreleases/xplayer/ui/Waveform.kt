package com.darklordreleases.xplayer.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import com.darklordreleases.xplayer.audio.TrackAnalysis
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt

/** Zoom del waveform tras pulsar '+' 8 veces en la version de PC (1.6^8). */
private const val ZOOM_PLUS_8 = 42.949673f
/** Zoom extra al tocar el waveform (un toque acerca, otro vuelve a la normalidad). */
private const val ZOOM_TAP = 1.8f
/** Posicion del playhead dentro de la vista (como en la version de PC). */
private const val FOLLOW_POS = 0.38f
private const val MAX_COLS = 400
private val EMPTY_FLOATS = FloatArray(0)
private val EMPTY_BYTES = ByteArray(0)
private val WAVE_BG_TOP = Color(0xFF06060A)
private val WAVE_BG_BOTTOM = Color(0xFF09090F)
// Colores estilo Serato: rojo = graves, verde = medios, azul = agudos.
private val LOW_COL = floatArrayOf(245f, 95f, 60f)
private val MID_COL = floatArrayOf(70f, 210f, 115f)
private val BLUE_LO = floatArrayOf(50f, 150f, 255f)
private val BLUE_HI = floatArrayOf(30f, 45f, 255f)

/**
 * Waveform estilo Serato como la version de PC: canales L (arriba) y R (abajo)
 * espejados desde la linea central, color por bandas, tira superior de beats con
 * marcas de compas, rejilla de beats, playhead y zoom fijo equivalente a + x8.
 */
@Composable
fun WaveformView(
    analysis: TrackAnalysis?,
    positionMs: Long,
    durationMs: Long,
    modifier: Modifier = Modifier
) {
    var zoomed by remember(analysis) { mutableStateOf(false) }
    val peaks = analysis?.peaks ?: EMPTY_FLOATS
    val peakRate = analysis?.peakRate ?: 0f
    val frameCount = analysis?.frameCount ?: 0
    val sampleRate = analysis?.sampleRate ?: 44100
    val frameHop = analysis?.frameHop ?: 1024
    val waveBands = analysis?.waveBands ?: EMPTY_BYTES
    val bandsValid = frameCount > 0 && waveBands.size >= frameCount * 3
    val beatOrigin = analysis?.beatOrigin ?: 0f
    val beatPeriod = analysis?.beatPeriod ?: 0f

    val durSec = if (durationMs > 0) durationMs / 1000f else 0f
    val posSec = if (durSec > 0f) (positionMs / 1000f).coerceIn(0f, durSec) else 0f
    val maxZoom = if (durSec > 0f) max(1f, durSec / 0.25f) else 1f
    val zoom = min(min(ZOOM_PLUS_8, maxZoom) * (if (zoomed) ZOOM_TAP else 1f), maxZoom)
    val span = if (durSec > 0f) durSec / zoom else 0f
    val viewStart = if (span > 0f) {
        (posSec - span * FOLLOW_POS).coerceIn(0f, max(0f, durSec - span))
    } else 0f

    Canvas(
        modifier = modifier
            .pointerInput(Unit) {
                // Solo toque: alterna zoom cercano / normal. Sin arrastre ni seek.
                detectTapGestures { zoomed = !zoomed }
            }
    ) {
        val w = size.width
        val h = size.height
        drawRect(brush = Brush.verticalGradient(listOf(WAVE_BG_TOP, WAVE_BG_BOTTOM)))
        if (span <= 0f || durSec <= 0f) {
            val cy = h * 0.5f
            drawLine(Color.White.copy(alpha = 16f / 255f), Offset(0f, cy), Offset(w, cy), 1f)
            return@Canvas
        }
        val stripH = min(20.dp.toPx(), h * 0.35f)
        val top = stripH
        val avail = h - top
        val gap = 1.dp.toPx()
        val yc = top + avail / 2f
        val ycR = yc + gap
        val half = max(1f, min(yc - top, h - gap - yc) - 4.dp.toPx())
        val gain = 1.25f

        val blocks = peaks.size / 4
        if (blocks >= 1 && peakRate > 0f) {
            val cols = MAX_COLS
            val colW = w / cols
            val colSpan = span / cols
            for (c in 0 until cols) {
                val t0 = viewStart + c * colSpan
                val t1 = t0 + colSpan
                val b0 = floor(t0 * peakRate).toInt()
                val b1 = max(b0 + 1, ceil(t1 * peakRate).toInt())
                var ampL = 0f
                var ampR = 0f
                var any = false
                for (b in b0 until b1) {
                    if (b < 0 || b >= blocks) continue
                    any = true
                    val k = b * 4
                    val al = max(abs(peaks[k]), abs(peaks[k + 1]))
                    val ar = max(abs(peaks[k + 2]), abs(peaks[k + 3]))
                    if (al > ampL) ampL = al
                    if (ar > ampR) ampR = ar
                }
                if (!any) continue
                ampL = (ampL * gain).coerceIn(0f, 1.3f)
                ampR = (ampR * gain).coerceIn(0f, 1.3f)
                var cr = 70f
                var cg = 140f
                var cb = 255f
                if (bandsValid) {
                    val mid = (t0 + t1) * 0.5f
                    val fi = (mid * sampleRate / frameHop.coerceAtLeast(1)).toInt().coerceIn(0, frameCount - 1)
                    val o = fi * 3
                    val wl = (waveBands[o].toInt() and 0xFF) / 255f
                    val wm = (waveBands[o + 1].toInt() and 0xFF) / 255f
                    val wh = (waveBands[o + 2].toInt() and 0xFF) / 255f
                    var lw = wl.pow(1.6f)
                    var mw = wm.pow(1.6f)
                    var hw = wh.pow(1.6f) * 2.85f
                    val sum = lw + mw + hw
                    if (sum > 1e-6f) {
                        lw /= sum; mw /= sum; hw /= sum
                    } else {
                        lw = 0.34f; mw = 0.33f; hw = 0.33f
                    }
                    val hr = BLUE_LO[0] + (BLUE_HI[0] - BLUE_LO[0]) * hw
                    val hg = BLUE_LO[1] + (BLUE_HI[1] - BLUE_LO[1]) * hw
                    val hb = BLUE_LO[2] + (BLUE_HI[2] - BLUE_LO[2]) * hw
                    cr = lw * LOW_COL[0] + mw * MID_COL[0] + hw * hr
                    cg = lw * LOW_COL[1] + mw * MID_COL[1] + hw * hg
                    cb = lw * LOW_COL[2] + mw * MID_COL[2] + hw * hb
                }
                val color = Color(
                    cr.roundToInt().coerceIn(0, 255),
                    cg.roundToInt().coerceIn(0, 255),
                    cb.roundToInt().coerceIn(0, 255)
                )
                val x = c * colW
                val alH = ampL * half
                if (alH > 0.05f) {
                    val yTop = max(top, yc - alH)
                    drawRect(color, Offset(x, yTop), Size(colW + 0.6f, yc - yTop))
                }
                val arH = ampR * half
                if (arH > 0.05f) {
                    val yBot = min(h, ycR + arH)
                    drawRect(color, Offset(x, ycR), Size(colW + 0.6f, yBot - ycR))
                }
            }
        }

        // Rejilla de beats y marcas en la tira superior.
        if (beatPeriod > 0f) {
            val viewEnd = viewStart + span
            var k = floor(((viewStart - beatOrigin) / beatPeriod).toDouble()).toLong().coerceAtLeast(0L)
            var t = beatOrigin + k * beatPeriod
            var guard = 0
            while (t < viewStart - 1e-4f && guard < 8) { k++; t += beatPeriod; guard++ }
            val gridCol = Color.White.copy(alpha = 70f / 255f)
            val tickW = 1.dp.toPx()
            while (t <= viewEnd + 1e-4f && k < 100000L) {
                if (t >= viewStart) {
                    val x = ((t - viewStart) / span * w).coerceIn(0f, w)
                    val bar = k % 4L == 0L
                    drawLine(gridCol, Offset(x, top), Offset(x, h), tickW)
                    val tickCol = if (bar) XAccent else Color(0xFF8A8AA2)
                    drawLine(
                        tickCol,
                        Offset(x, max(top, stripH - 8.dp.toPx())),
                        Offset(x, stripH - 1f),
                        tickW + if (bar) tickW else 0f
                    )
                }
                k++
                t += beatPeriod
            }
        }

        // Linea central sutil.
        val ycl = top + avail / 2f
        drawLine(Color.White.copy(alpha = 16f / 255f), Offset(0f, ycl), Offset(w, ycl), 1f)

        // Playhead con triangulo.
        val px = ((posSec - viewStart) / span * w).coerceIn(-3f, w + 3f)
        if (px >= -3f && px <= w + 3f) {
            drawLine(XAccent.copy(alpha = 70f / 255f), Offset(px, 0f), Offset(px, h), 5.dp.toPx())
            drawLine(Color.White, Offset(px, 0f), Offset(px, h), 1.6.dp.toPx())
            val tri = Path().apply {
                moveTo(px - 5.dp.toPx(), 0f)
                lineTo(px + 5.dp.toPx(), 0f)
                lineTo(px, 8.dp.toPx())
                close()
            }
            drawPath(tri, Color.White)
        }
    }
}
