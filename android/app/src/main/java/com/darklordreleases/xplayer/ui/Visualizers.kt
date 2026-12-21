package com.darklordreleases.xplayer.ui

import android.graphics.Bitmap
import android.graphics.Paint as AndroidPaint
import android.graphics.RectF
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.unit.dp
import com.darklordreleases.xplayer.audio.TrackAnalysis
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt

private val PANEL_BG = Color(0xFF08080D)
private const val SPEC_WINDOW_SEC = 16f
private const val SPEC_BW = 128
private const val STEREO_POINT_WEIGHT = 1.6f
private val BAND_COLORS = arrayOf(
    floatArrayOf(255f, 55f, 45f),
    floatArrayOf(55f, 235f, 95f),
    floatArrayOf(70f, 135f, 255f)
)
private val labelPaint = AndroidPaint().apply {
    isAntiAlias = true
    typeface = Typeface.DEFAULT_BOLD
}

/**
 * Las 4 ventanas en una fila, en el orden del escritorio:
 * espectrograma, osciloscopio, espectro y estereometro.
 * Se alimentan de los datos por instante del analisis y avanzan con la
 * posicion de reproduccion, como el Analyzer en tiempo real de la version de PC.
 */
@Composable
fun VisualizerGrid(analysis: TrackAnalysis?, positionMs: Long, modifier: Modifier = Modifier) {
    val spec = remember(analysis) { analysis?.let { SpecRenderer(it) } }
    val stereo = remember(analysis) { analysis?.let { StereoRenderer(it) } }
    val spectrum = remember(analysis) { SpectrumState() }

    Row(modifier.background(XBorder)) {
        VizBox(Modifier.weight(1f).fillMaxHeight()) { drawSpectrogram(spec, positionMs) }
        Box(Modifier.width(1.dp).fillMaxHeight().background(XBorder))
        VizBox(Modifier.weight(1f).fillMaxHeight()) { drawOscilloscope(analysis, positionMs) }
        Box(Modifier.width(1.dp).fillMaxHeight().background(XBorder))
        VizBox(Modifier.weight(1f).fillMaxHeight()) { drawSpectrum(analysis, spectrum, positionMs) }
        Box(Modifier.width(1.dp).fillMaxHeight().background(XBorder))
        VizBox(Modifier.weight(1f).fillMaxHeight()) { drawStereo(stereo, positionMs) }
    }
}

@Composable
private fun VizBox(modifier: Modifier, draw: DrawScope.() -> Unit) {
    Box(modifier.background(PANEL_BG)) {
        Canvas(Modifier.fillMaxSize()) { draw() }
    }
}

private fun frameAt(a: TrackAnalysis, posMs: Long): Int {
    if (a.frameCount <= 0) return 0
    val hop = a.frameHop.coerceAtLeast(1)
    val sr = a.sampleRate.coerceAtLeast(1)
    val f = (posMs.coerceAtLeast(0L) * sr) / (1000L * hop)
    return f.toInt().coerceIn(0, a.frameCount - 1)
}

// ------------------------------------------------------------------ espectrograma

private class SpecRenderer(private val a: TrackAnalysis) {
    private val bw = SPEC_BW
    private val bh = a.specH.coerceAtLeast(1)
    private val pixels = IntArray(bw * bh)
    private val paint = AndroidPaint().apply { isFilterBitmap = true }
    private var bmp: Bitmap? = null
    private var lastFrame = Int.MIN_VALUE
    private val visFrames = max(1, ((SPEC_WINDOW_SEC * a.sampleRate) / a.frameHop.coerceAtLeast(1)).toInt())
    // Fotogramas que abarca cada columna; desplaza el espectrograma columna a columna.
    private val framesPerCol = max(1, visFrames / bw)
    private val valid = a.frameCount > 0 && a.specH > 0 &&
        a.specCols.size >= a.frameCount * a.specH && a.heatLut.size >= 256

    fun update(posMs: Long): Bitmap? {
        if (!valid) return null
        val fi = frameAt(a, posMs)
        if (fi == lastFrame) return bmp
        val b = bmp ?: Bitmap.createBitmap(bw, bh, Bitmap.Config.ARGB_8888).also { bmp = it }
        val step = fi - lastFrame
        val newCols = step / framesPerCol
        if (lastFrame == Int.MIN_VALUE || step <= 0 || newCols >= bw) {
            // Primer cuadro o salto grande / hacia atras: redibuja todo.
            for (x in 0 until bw) fillColumn(x, fi - (bw - 1 - x) * framesPerCol)
        } else if (newCols > 0) {
            // Avance normal: reutiliza la imagen y solo calcula las columnas nuevas.
            val keep = bw - newCols
            for (r in 0 until bh) {
                val row = r * bw
                System.arraycopy(pixels, row + newCols, pixels, row, keep)
            }
            for (x in keep until bw) fillColumn(x, fi - (bw - 1 - x) * framesPerCol)
        }
        lastFrame = fi
        b.setPixels(pixels, 0, bw, 0, 0, bw, bh)
        return b
    }

    /** Columna x: fotograma directo del analisis, sin promedios ni suavizado. */
    private fun fillColumn(x: Int, f0: Int) {
        val lut = a.heatLut
        if (f0 < 0 || f0 >= a.frameCount) {
            val zero = lut[0]
            for (r in 0 until bh) pixels[r * bw + x] = zero
            return
        }
        val base = f0 * bh
        val cols = a.specCols
        for (r in 0 until bh) {
            pixels[r * bw + x] = lut[cols[base + r].toInt() and 0xFF]
        }
    }

    fun draw(scope: DrawScope, posMs: Long) {
        val b = update(posMs) ?: return
        scope.drawIntoCanvas { c ->
            c.nativeCanvas.drawBitmap(b, null, RectF(0f, 0f, scope.size.width, scope.size.height), paint)
        }
    }
}

private fun DrawScope.drawSpectrogram(spec: SpecRenderer?, posMs: Long) {
    drawRect(PANEL_BG)
    if (spec == null) return
    spec.draw(this, posMs)
}

// ------------------------------------------------------------------ osciloscopio

private fun DrawScope.drawOscilloscope(a: TrackAnalysis?, posMs: Long) {
    drawRect(PANEL_BG)
    val w = size.width
    val h = size.height
    val cy = h * 0.5f
    val half = h * 0.44f
    drawLine(Color.White.copy(alpha = 14f / 255f), Offset(0f, cy), Offset(w, cy), 1f)
    for (k in floatArrayOf(-0.5f, 0.5f)) {
        drawLine(Color.White.copy(alpha = 14f / 255f), Offset(0f, cy - k * half), Offset(w, cy - k * half), 1f)
    }
    if (a == null) return
    val n = a.oscN
    if (a.frameCount <= 0 || n < 2 || a.oscFrames.size < a.frameCount * n) return
    val fi = frameAt(a, posMs)
    val base = fi * n
    val npts = min(n, max(64, w.toInt()))
    val path = Path()
    for (i in 0 until npts) {
        val idx = (i.toLong() * (n - 1) / (npts - 1)).toInt().coerceIn(0, n - 1)
        val v = ((a.oscFrames[base + idx].toInt() / 127f) * 1.15f).coerceIn(-1f, 1f)
        val x = i.toFloat() / (npts - 1) * w
        val y = cy - v * half
        if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
    }
    drawPath(
        path,
        color = Color(80, 170, 255, 60),
        style = Stroke(5.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
    drawPath(
        path,
        color = Color(0xFFD6EBFF),
        style = Stroke(1.4.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
}

// ------------------------------------------------------------------ espectro

private class SpectrumState {
    var nBars = 0
    var disp = FloatArray(0)
    var peak = FloatArray(0)
    private var lastPos = Long.MIN_VALUE

    fun update(a: TrackAnalysis?, posMs: Long) {
        if (a == null) return
        val nb = a.spectrumBars
        if (a.frameCount <= 0 || nb < 2 || a.spectrumFrames.size < a.frameCount * nb) return
        if (nBars != nb) {
            nBars = nb
            disp = FloatArray(nb) { -90f }
            peak = FloatArray(nb) { -90f }
            lastPos = Long.MIN_VALUE
        }
        if (posMs == lastPos) return
        val jump = lastPos == Long.MIN_VALUE || posMs < lastPos - 100 || posMs - lastPos > 350
        var dt = if (lastPos == Long.MIN_VALUE) 0f else ((posMs - lastPos) / 1000f).coerceIn(0f, 0.2f)
        lastPos = posMs
        if (jump) {
            disp.fill(-90f)
            peak.fill(-90f)
            dt = 0f
        }
        val hop = a.frameHop.coerceAtLeast(1)
        val fpos = (posMs.coerceAtLeast(0L) * a.sampleRate) / (1000.0 * hop)
        val i0 = floor(fpos).toInt().coerceIn(0, a.frameCount - 1)
        val i1 = min(i0 + 1, a.frameCount - 1)
        val frac = (fpos - i0).toFloat().coerceIn(0f, 1f)
        val frames = a.spectrumFrames
        val decay = 2.5f * dt * 60f
        val pdecay = 1.2f * dt * 60f
        for (i in 0 until nb) {
            val d0 = -90f + (frames[i0 * nb + i].toInt() and 0xFF) * (90f / 255f)
            val d1 = -90f + (frames[i1 * nb + i].toInt() and 0xFF) * (90f / 255f)
            val cur = d0 + (d1 - d0) * frac
            var d = disp[i] - decay
            if (cur > d) d = cur
            disp[i] = d
            var p = peak[i] - pdecay
            if (d > p) p = d
            peak[i] = p
        }
    }
}

private fun smoothInPlace(v: FloatArray) {
    val n = v.size
    if (n < 3) return
    val last = v[n - 1]
    var prev = v[0]
    for (i in 0 until n) {
        val cur = v[i]
        val next = if (i + 1 < n) v[i + 1] else last
        v[i] = 0.25f * prev + 0.5f * cur + 0.25f * next
        prev = cur
    }
}

private fun DrawScope.drawSpectrum(a: TrackAnalysis?, state: SpectrumState, posMs: Long) {
    drawRect(PANEL_BG)
    val w = size.width
    val h = size.height
    for (frac in floatArrayOf(0.25f, 0.5f, 0.75f)) {
        drawLine(
            Color.White.copy(alpha = 10f / 255f),
            Offset(0f, h * (1f - frac)), Offset(w, h * (1f - frac)), 1f
        )
    }
    if (a == null) return
    state.update(a, posMs)
    val nb = state.nBars
    if (nb < 2) return
    val floorDb = -82f
    val scale = 1f / (-4f - floorDb)
    val npts = max(128, w.toInt().coerceAtMost(512))
    val vals = FloatArray(npts)
    val peaks = FloatArray(npts)
    for (i in 0 until npts) {
        val p = (i.toFloat() / (npts - 1)) * nb - 0.5f
        val j0 = floor(p).toInt()
        val t = p - j0
        val j1 = j0 + 1
        val a0 = j0.coerceIn(0, nb - 1)
        val a1 = j1.coerceIn(0, nb - 1)
        val v0 = state.disp[a0]
        val v1 = state.disp[a1]
        vals[i] = ((v0 + (v1 - v0) * t - floorDb) * scale).coerceIn(0f, 1f)
        val p0 = state.peak[a0]
        val p1 = state.peak[a1]
        peaks[i] = ((p0 + (p1 - p0) * t - floorDb) * scale).coerceIn(0f, 1f)
    }
    smoothInPlace(vals); smoothInPlace(vals)
    smoothInPlace(peaks); smoothInPlace(peaks)

    val curve = Path()
    val peakPath = Path()
    for (i in 0 until npts) {
        val x = i.toFloat() / (npts - 1) * w
        val y = h - vals[i] * h
        val yp = h - peaks[i] * h
        if (i == 0) { curve.moveTo(x, y); peakPath.moveTo(x, yp) } else { curve.lineTo(x, y); peakPath.lineTo(x, yp) }
    }
    val fill = Path().apply {
        addPath(curve)
        lineTo(w, h)
        lineTo(0f, h)
        close()
    }
    drawPath(
        fill,
        brush = Brush.verticalGradient(
            colorStops = arrayOf(
                0f to Color(10, 2, 4, 89),
                0.25f to Color(70, 8, 18, 99),
                0.5f to Color(130, 14, 32, 110),
                0.72f to Color(190, 24, 48, 120),
                0.9f to Color(240, 70, 86, 130),
                1f to Color(255, 220, 225, 140)
            ),
            startY = h, endY = 0f
        )
    )
    drawPath(
        curve,
        color = Color.White.copy(alpha = 60f / 255f),
        style = Stroke(4.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
    drawPath(
        curve,
        color = Color.White.copy(alpha = 130f / 255f),
        style = Stroke(2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
    drawPath(
        curve,
        brush = Brush.verticalGradient(
            colorStops = arrayOf(
                0f to Color(150, 16, 40),
                0.5f to Color(220, 36, 60),
                1f to Color(255, 220, 225)
            ),
            startY = h, endY = 0f
        ),
        style = Stroke(width = 1.8.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
    drawPath(
        peakPath,
        color = Color.White.copy(alpha = 120f / 255f),
        style = Stroke(width = 1.2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
    )
}

// ------------------------------------------------------------------ estereometro

private class StereoRenderer(private val a: TrackAnalysis) {
    val S = a.stereoSize.coerceAtLeast(1)
    private val valid = a.frameCount > 0 && a.stereoSize > 0 && a.stereoPoints > 0 &&
        a.stereoFrames.size >= a.frameCount * (1 + 2 * a.stereoPoints)
    private val buf = FloatArray(S * S * 3)
    private val pixels = IntArray(S * S)
    private val paint = AndroidPaint().apply { isFilterBitmap = true }
    private var bmp: Bitmap? = null
    private var lastPos = Long.MIN_VALUE
    private var lastFrame = Int.MIN_VALUE

    fun update(posMs: Long): Bitmap? {
        if (!valid) return null
        val jump = lastPos == Long.MIN_VALUE || posMs < lastPos - 100 || posMs - lastPos > 350
        val fi = frameAt(a, posMs)
        if (!jump && fi == lastFrame) return bmp
        val dt = if (jump) 0f else ((posMs - lastPos) / 1000f).coerceIn(0f, 0.2f)
        lastPos = posMs
        lastFrame = fi
        if (jump) {
            buf.fill(0f)
        } else if (dt > 0f) {
            val f = 0.55f.pow(dt * 60f)
            for (i in buf.indices) buf[i] *= f
        }
        val p = a.stereoPoints
        val stride = 1 + 2 * p
        val base = fi * stride
        val band = (a.stereoFrames[base].toInt() and 0xFF).coerceAtMost(2)
        val col = BAND_COLORS[band]
        val cr = col[0] / 255f * STEREO_POINT_WEIGHT
        val cg = col[1] / 255f * STEREO_POINT_WEIGHT
        val cb = col[2] / 255f * STEREO_POINT_WEIGHT
        for (k in 0 until p) {
            val px = a.stereoFrames[base + 1 + 2 * k].toInt() and 0xFF
            val py = a.stereoFrames[base + 2 + 2 * k].toInt() and 0xFF
            if (px >= S || py >= S) continue
            val o = (py * S + px) * 3
            buf[o] += cr
            buf[o + 1] += cg
            buf[o + 2] += cb
        }
        for (i in 0 until S * S) {
            val o = i * 3
            val r = buf[o].coerceIn(0f, 1f).pow(0.75f)
            val g = buf[o + 1].coerceIn(0f, 1f).pow(0.75f)
            val b = buf[o + 2].coerceIn(0f, 1f).pow(0.75f)
            pixels[i] = (0xFF shl 24) or
                (r.times(255f).roundToInt().coerceIn(0, 255) shl 16) or
                (g.times(255f).roundToInt().coerceIn(0, 255) shl 8) or
                b.times(255f).roundToInt().coerceIn(0, 255)
        }
        val bm = bmp ?: Bitmap.createBitmap(S, S, Bitmap.Config.ARGB_8888).also { bmp = it }
        bm.setPixels(pixels, 0, S, 0, 0, S, S)
        return bm
    }

    fun paint(): AndroidPaint = paint
}

private fun DrawScope.drawStereo(r: StereoRenderer?, posMs: Long) {
    drawRect(PANEL_BG)
    val w = size.width
    val h = size.height
    val side = min(w, h)
    val left = (w - side) / 2f
    val top = (h - side) / 2f
    val bmp = r?.update(posMs)
    if (r != null && bmp != null) {
        drawIntoCanvas { c ->
            c.nativeCanvas.drawBitmap(bmp, null, RectF(left, top, left + side, top + side), r.paint())
        }
    }
    val cx = w / 2f
    val cy = h / 2f
    val rad = side * 0.46f
    drawCircle(Color.White.copy(alpha = 26f / 255f), rad, Offset(cx, cy), style = Stroke(1f))
    drawLine(Color.White.copy(alpha = 34f / 255f), Offset(cx, cy - rad), Offset(cx, cy + rad), 1f)
    drawLine(Color.White.copy(alpha = 34f / 255f), Offset(cx - rad, cy), Offset(cx + rad, cy), 1f)
    val d = rad * 0.7071f
    drawLine(Color.White.copy(alpha = 16f / 255f), Offset(cx - d, cy - d), Offset(cx + d, cy + d), 1f)
    drawLine(Color.White.copy(alpha = 16f / 255f), Offset(cx - d, cy + d), Offset(cx + d, cy - d), 1f)
    drawIntoCanvas { c ->
        val nc = c.nativeCanvas
        labelPaint.textSize = 8.dp.toPx()
        labelPaint.color = android.graphics.Color.argb(90, 255, 255, 255)
        nc.drawText("M", cx - labelPaint.measureText("M") / 2f, top + 11.dp.toPx(), labelPaint)
        nc.drawText("S", left + side - 11.dp.toPx(), cy + 3.dp.toPx(), labelPaint)
        labelPaint.color = android.graphics.Color.argb(55, 255, 255, 255)
        nc.drawText("R", cx - d - 10.dp.toPx(), cy - d, labelPaint)
        nc.drawText("L", cx + d + 3.dp.toPx(), cy - d, labelPaint)
    }
}
