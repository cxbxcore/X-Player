package com.darklordreleases.xplayer.ui

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke

/** Iconos dibujados a mano (sin libreria de iconos extendida) para mantener la app ligera. */
@Composable
fun PlayPauseGlyph(playing: Boolean, color: Color, modifier: Modifier = Modifier) {
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        if (playing) {
            val bw = w * 0.25f
            drawRoundRect(color, Offset(w * 0.17f, h * 0.14f), Size(bw, h * 0.72f), CornerRadius(bw * 0.28f))
            drawRoundRect(color, Offset(w * 0.58f, h * 0.14f), Size(bw, h * 0.72f), CornerRadius(bw * 0.28f))
        } else {
            val p = Path().apply {
                moveTo(w * 0.28f, h * 0.12f)
                lineTo(w * 0.88f, h * 0.5f)
                lineTo(w * 0.28f, h * 0.88f)
                close()
            }
            drawPath(p, color)
        }
    }
}

@Composable
fun SkipGlyph(next: Boolean, color: Color, modifier: Modifier = Modifier) {
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val p = Path().apply {
            if (next) {
                moveTo(w * 0.14f, h * 0.18f); lineTo(w * 0.68f, h * 0.5f); lineTo(w * 0.14f, h * 0.82f)
            } else {
                moveTo(w * 0.86f, h * 0.18f); lineTo(w * 0.32f, h * 0.5f); lineTo(w * 0.86f, h * 0.82f)
            }
            close()
        }
        drawPath(p, color)
        val bx = if (next) w * 0.76f else w * 0.14f
        drawRoundRect(color, Offset(bx, h * 0.18f), Size(w * 0.10f, h * 0.64f), CornerRadius(w * 0.03f))
    }
}

@Composable
fun RepeatGlyph(active: Boolean, color: Color, modifier: Modifier = Modifier) {
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val sw = w * 0.09f
        drawRoundRect(color, Offset(w * 0.16f, h * 0.24f), Size(w * 0.68f, h * 0.52f), CornerRadius(h * 0.22f), style = Stroke(sw))
        // punta de flecha
        val p = Path().apply {
            moveTo(w * 0.62f, h * 0.08f); lineTo(w * 0.84f, h * 0.24f); lineTo(w * 0.62f, h * 0.40f); close()
        }
        drawPath(p, color)
    }
}
