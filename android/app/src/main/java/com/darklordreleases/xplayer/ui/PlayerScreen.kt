package com.darklordreleases.xplayer.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.media3.common.Player
import com.darklordreleases.xplayer.audio.Camelot
import com.darklordreleases.xplayer.audio.TrackAnalysis
import com.darklordreleases.xplayer.data.Track
import com.darklordreleases.xplayer.data.formatTime

data class PlayerUiState(
    val isPlaying: Boolean = false,
    val mediaId: Long? = null,
    val positionMs: Long = 0L,
    val durationMs: Long = 0L,
    val repeatMode: Int = Player.REPEAT_MODE_OFF,
    val active: Boolean = false,
    val hasMedia: Boolean = false
)

@Composable
fun PlayerScreen(
    track: Track?,
    analysis: TrackAnalysis?,
    playerState: PlayerUiState,
    scanProgress: Float,
    scanDone: Boolean,
    onTogglePlay: () -> Unit,
    onNext: () -> Unit,
    onPrev: () -> Unit,
    onSeek: (Long) -> Unit,
    onCycleRepeat: () -> Unit
) {
    val art = rememberArt(track)
    val pos = playerState.positionMs
    val dur = if (playerState.durationMs > 0) playerState.durationMs else (track?.durationMs ?: 0L)
    val progress = if (dur > 0) (pos.toFloat() / dur).coerceIn(0f, 1f) else 0f

    // Tap en KEY: alterna Camelot (7A) <-> clasica (Dm). Tap en BPM: alterna x2 / /2.
    // Mantener pulsado 3 s en KEY o BPM abre el editor para corregirlo a mano.
    var classicKey by remember(track?.id) { mutableStateOf(false) }
    var bpmDoubled by remember(track?.id) { mutableStateOf(false) }
    var customKey by remember(track?.id) { mutableStateOf<String?>(null) }
    var customBpm by remember(track?.id) { mutableStateOf<Float?>(null) }
    var showKeyDialog by remember { mutableStateOf(false) }
    var showBpmDialog by remember { mutableStateOf(false) }
    val shownAnalysis = remember(analysis, bpmDoubled, customKey, customBpm) {
        var a = analysis
        if (a != null) {
            if (customKey != null) a = a.withKey(customKey)
            a = when {
                customBpm != null -> a.withBpm(customBpm)
                bpmDoubled -> a.toggleBpm()
                else -> a
            }
        }
        a
    }
    val keyCode = shownAnalysis?.key
    val keyName = Camelot.toName(keyCode)
    val keyBig = when {
        keyCode == null -> "--"
        classicKey -> keyName.ifBlank { "--" }
        else -> keyCode
    }
    val keySmall = when {
        keyCode == null -> "TONO"
        classicKey -> keyCode
        else -> keyName.ifBlank { "KEY" }
    }

    Column(
        Modifier.fillMaxSize().background(XBg).padding(horizontal = 12.dp)
    ) {
        // Marca
        Text(
            "X-PLAYER",
            color = XAccent, fontSize = 15.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.sp,
            modifier = Modifier.padding(top = 8.dp)
        )
        Spacer(Modifier.height(6.dp))

        // Label: titulo/artista + KEY + BPM.
        Row(
            Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f).padding(end = 8.dp)) {
                Text(
                    track?.title ?: "X-PLAYER",
                    color = XText, fontSize = 20.sp, fontWeight = FontWeight.SemiBold,
                    maxLines = 1, overflow = TextOverflow.Ellipsis
                )
                Text(
                    track?.artist ?: "Sin reproduccion",
                    color = XTextDim, fontSize = 13.sp,
                    maxLines = 1, overflow = TextOverflow.Ellipsis
                )
            }
            InfoBadge(
                big = keyBig,
                small = keySmall,
                bigColor = if (keyCode != null) Color(Camelot.color(keyCode)) else Color(0xFF4A4A58),
                onClick = { classicKey = !classicKey },
                onDoubleTap = { showKeyDialog = true }
            )
            Spacer(Modifier.width(8.dp))
            InfoBadge(
                big = shownAnalysis?.bpmText() ?: "--",
                small = "BPM",
                bigColor = XText,
                onClick = { bpmDoubled = !bpmDoubled },
                onDoubleTap = { showBpmDialog = true }
            )
        }

        Spacer(Modifier.height(10.dp))

        // Caratula grande.
        Box(
            Modifier.weight(1f).fillMaxWidth(),
            contentAlignment = Alignment.Center
        ) {
            Box(
                Modifier.fillMaxHeight().aspectRatio(1f)
                    .clip(RoundedCornerShape(14.dp)).background(Color.Black)
                    .border(1.dp, Color(0xFF181818), RoundedCornerShape(14.dp)),
                contentAlignment = Alignment.Center
            ) {
                if (art != null) {
                    Image(art, null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                } else {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("X", color = Color(0xFF4A4A52), fontSize = 60.sp, fontWeight = FontWeight.Black)
                        Text("X-PLAYER", color = XTextMuted, fontSize = 9.sp, letterSpacing = 3.sp)
                    }
                }
            }
        }

        Spacer(Modifier.height(8.dp))

        // Las 4 ventanas en una fila: espectrograma, osciloscopio, espectro, estereometro.
        VisualizerGrid(
            analysis = shownAnalysis,
            positionMs = pos,
            modifier = Modifier.fillMaxWidth().height(96.dp).clip(RoundedCornerShape(8.dp))
                .border(1.dp, XBorder, RoundedCornerShape(8.dp))
        )

        Spacer(Modifier.height(6.dp))

        // Waveform estilo Serato (zoom equivalente a + x8 de PC); un toque acerca el zoom.
        WaveformView(
            analysis = shownAnalysis,
            positionMs = pos,
            durationMs = dur,
            modifier = Modifier.fillMaxWidth().height(88.dp)
        )

        Spacer(Modifier.height(4.dp))

        // Barra de tiempo fina (estilo SeekBar de la version de PC).
        TimeSeekbar(
            positionMs = pos,
            durationMs = dur,
            onSeek = onSeek,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 2.dp)
        )

        Spacer(Modifier.height(2.dp))

        // Controles: repeat, anterior, play/pause, siguiente, progreso de escaneo / DONE.
        Row(
            Modifier.fillMaxWidth().padding(vertical = 6.dp),
            horizontalArrangement = Arrangement.SpaceEvenly,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Box(
                Modifier.size(44.dp).clip(CircleShape).clickable(onClick = onCycleRepeat),
                contentAlignment = Alignment.Center
            ) {
                RepeatGlyph(
                    active = playerState.repeatMode != Player.REPEAT_MODE_OFF,
                    color = if (playerState.repeatMode != Player.REPEAT_MODE_OFF) XAccent else XTextMuted,
                    modifier = Modifier.size(20.dp)
                )
            }
            Box(
                Modifier.size(48.dp).clip(CircleShape).clickable(onClick = onPrev),
                contentAlignment = Alignment.Center
            ) { SkipGlyph(false, XText, Modifier.size(24.dp)) }
            Box(
                Modifier.size(64.dp).clip(CircleShape).background(XAccent).clickable(onClick = onTogglePlay),
                contentAlignment = Alignment.Center
            ) { PlayPauseGlyph(playerState.isPlaying, Color.White, Modifier.size(24.dp)) }
            Box(
                Modifier.size(48.dp).clip(CircleShape).clickable(onClick = onNext),
                contentAlignment = Alignment.Center
            ) { SkipGlyph(true, XText, Modifier.size(24.dp)) }
            ScanIndicator(progress = scanProgress, done = scanDone)
        }
    }

    if (showKeyDialog) {
        KeyEditDialog(
            current = keyCode,
            onPick = {
                customKey = it
                showKeyDialog = false
            },
            onDismiss = { showKeyDialog = false }
        )
    }
    if (showBpmDialog) {
        BpmEditDialog(
            current = shownAnalysis?.bpm,
            onApply = {
                customBpm = it
                bpmDoubled = false
                showBpmDialog = false
            },
            onDismiss = { showBpmDialog = false }
        )
    }
}

/** Dialogo para corregir la KEY: las 24 claves Camelot con su nota. */
@Composable
private fun KeyEditDialog(current: String?, onPick: (String) -> Unit, onDismiss: () -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = Color(0xFF0D0D13),
        title = {
            Text("CORREGIR KEY", color = XText, fontSize = 14.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.6.sp)
        },
        text = {
            val codes = remember { Camelot.allCodes() }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                for (row in 0 until 4) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        for (col in 0 until 6) {
                            val code = codes[row * 6 + col]
                            val selected = code == current
                            val colr = Color(Camelot.color(code))
                            Column(
                                Modifier.weight(1f).height(46.dp)
                                    .clip(RoundedCornerShape(8.dp))
                                    .background(if (selected) colr.copy(alpha = 0.22f) else Color(0x0FFFFFFF))
                                    .border(1.dp, if (selected) colr else Color(0x1FFFFFFF), RoundedCornerShape(8.dp))
                                    .clickable { onPick(code) },
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Center
                            ) {
                                Text(code, color = if (selected) colr else XText, fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                                Text(Camelot.toName(code), color = XTextDim, fontSize = 9.sp, maxLines = 1)
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) { Text("CERRAR", color = XAccent, fontWeight = FontWeight.Bold) }
        }
    )
}

private fun parseBpmText(s: String): Float? = s.trim().replace(',', '.').toFloatOrNull()

private fun formatBpmValue(v: Float): String {
    val r = kotlin.math.round(v)
    return if (kotlin.math.abs(v - r) < 0.05f) r.toInt().toString() else String.format(java.util.Locale.US, "%.1f", v)
}

/** Dialogo para corregir el BPM a mano (1..400), con atajos x2 y /2. */
@Composable
private fun BpmEditDialog(current: Float?, onApply: (Float) -> Unit, onDismiss: () -> Unit) {
    var text by remember { mutableStateOf(current?.let { formatBpmValue(it) } ?: "") }
    var error by remember { mutableStateOf(false) }
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = Color(0xFF0D0D13),
        title = {
            Text("MODIFICAR BPM", color = XText, fontSize = 14.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.6.sp)
        },
        text = {
            Column {
                OutlinedTextField(
                    value = text,
                    onValueChange = { v ->
                        text = v.filter { it.isDigit() || it == '.' || it == ',' }
                        error = false
                    },
                    singleLine = true,
                    isError = error,
                    label = { Text("BPM", color = XTextDim) },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = XText,
                        unfocusedTextColor = XText,
                        focusedBorderColor = XAccent,
                        unfocusedBorderColor = XBorder,
                        cursorColor = XAccent
                    )
                )
                if (error) {
                    Text("Valor entre 1 y 400", color = XAccent, fontSize = 11.sp)
                    Spacer(Modifier.height(2.dp))
                }
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    BpmQuickButton("x2") {
                        val base = parseBpmText(text) ?: current
                        if (base != null) text = formatBpmValue(base * 2f)
                    }
                    BpmQuickButton("/2") {
                        val base = parseBpmText(text) ?: current
                        if (base != null) text = formatBpmValue(base / 2f)
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                val v = parseBpmText(text)
                if (v != null && v in 1f..400f) onApply(v) else error = true
            }) { Text("APLICAR", color = XAccent, fontWeight = FontWeight.Bold) }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("CANCELAR", color = XTextMuted) }
        }
    )
}

@Composable
private fun BpmQuickButton(label: String, onClick: () -> Unit) {
    Box(
        Modifier.height(34.dp).width(64.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(Color(0x0FFFFFFF))
            .border(1.dp, Color(0x1FFFFFFF), RoundedCornerShape(8.dp))
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Text(label, color = XText, fontSize = 13.sp, fontWeight = FontWeight.Bold)
    }
}

/** Circulo de progreso del escaneo; al terminar solo muestra "DONE". */
@Composable
private fun ScanIndicator(progress: Float, done: Boolean, modifier: Modifier = Modifier) {
    Box(modifier.size(44.dp), contentAlignment = Alignment.Center) {
        if (done) {
            Text(
                "DONE",
                color = XAccent,
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.sp,
                maxLines = 1
            )
        } else {
            Canvas(Modifier.size(26.dp)) {
                val stroke = 2.5.dp.toPx()
                val inset = stroke / 2f
                val arcSize = Size(size.width - stroke, size.height - stroke)
                val topLeft = Offset(inset, inset)
                drawArc(
                    color = Color(0xFF222228), startAngle = 0f, sweepAngle = 360f,
                    useCenter = false, topLeft = topLeft, size = arcSize,
                    style = Stroke(stroke)
                )
                val p = progress.coerceIn(0f, 1f)
                if (p > 0f) {
                    drawArc(
                        color = XAccent, startAngle = -90f, sweepAngle = 360f * p,
                        useCenter = false, topLeft = topLeft, size = arcSize,
                        style = Stroke(stroke, cap = StrokeCap.Round)
                    )
                }
            }
        }
    }
}

/** Barra de tiempo fina con horas de inicio/fin y seek por toque/arrastre. */
@Composable
private fun TimeSeekbar(
    positionMs: Long,
    durationMs: Long,
    onSeek: (Long) -> Unit,
    modifier: Modifier = Modifier
) {
    val dur = durationMs.coerceAtLeast(1L)
    var dragging by remember { mutableStateOf(false) }
    var dragFrac by remember { mutableFloatStateOf(0f) }
    val frac = if (dragging) dragFrac else (positionMs.toFloat() / dur).coerceIn(0f, 1f)
    val onSeekState = rememberUpdatedState(onSeek)
    val durState = rememberUpdatedState(durationMs)

    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        Text(
            formatTime(if (dragging) (dragFrac * durationMs).toLong() else positionMs),
            color = XTextDim, fontSize = 10.sp, modifier = Modifier.width(36.dp)
        )
        Canvas(
            Modifier.weight(1f).height(22.dp)
                .pointerInput(Unit) {
                    detectTapGestures { o ->
                        val w = size.width.toFloat()
                        if (w <= 0f) return@detectTapGestures
                        val f = (o.x / w).coerceIn(0f, 1f)
                        onSeekState.value((f * durState.value).toLong())
                    }
                }
                .pointerInput(Unit) {
                    detectDragGestures(
                        onDragStart = { o ->
                            val w = size.width.toFloat()
                            if (w > 0f) {
                                dragging = true
                                dragFrac = (o.x / w).coerceIn(0f, 1f)
                            }
                        },
                        onDrag = { change, _ ->
                            val w = size.width.toFloat()
                            if (w > 0f) {
                                change.consume()
                                dragging = true
                                dragFrac = (change.position.x / w).coerceIn(0f, 1f)
                            }
                        },
                        onDragEnd = {
                            if (dragging) {
                                dragging = false
                                onSeekState.value((dragFrac * durState.value).toLong())
                            }
                        },
                        onDragCancel = { dragging = false }
                    )
                }
        ) {
            val w = size.width
            val cy = size.height / 2f
            val trackH = 5.dp.toPx()
            drawRoundRect(
                color = Color(0xFF1C1C22),
                topLeft = Offset(0f, cy - trackH / 2f),
                size = Size(w, trackH),
                cornerRadius = CornerRadius(trackH / 2f)
            )
            val xv = w * frac
            if (xv > 1f) {
                drawRoundRect(
                    brush = Brush.horizontalGradient(listOf(XAccent, XAccentSoft)),
                    topLeft = Offset(0f, cy - trackH / 2f),
                    size = Size(xv, trackH),
                    cornerRadius = CornerRadius(trackH / 2f)
                )
            }
            val r = if (dragging) 7.dp.toPx() else 5.5.dp.toPx()
            drawCircle(XAccent.copy(alpha = 0.28f), r + 3.dp.toPx(), Offset(xv, cy))
            drawCircle(Color.White, r, Offset(xv, cy))
            drawCircle(XAccent, r, Offset(xv, cy), style = Stroke(1.5.dp.toPx()))
        }
        Text(
            formatTime(durationMs),
            color = XTextDim, fontSize = 10.sp,
            modifier = Modifier.width(36.dp),
            textAlign = androidx.compose.ui.text.style.TextAlign.End
        )
    }
}

@Composable
private fun InfoBadge(big: String, small: String, bigColor: Color, onClick: () -> Unit, onDoubleTap: () -> Unit) {
    val clickState = rememberUpdatedState(onClick)
    val doubleState = rememberUpdatedState(onDoubleTap)
    Box(
        Modifier.width(86.dp).height(64.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(Color(0x0FFFFFFF))
            .border(1.dp, Color(0x1FFFFFFF), RoundedCornerShape(12.dp))
            .pointerInput(Unit) {
                // Un toque cambia la vista; doble toque rapido abre el editor.
                detectTapGestures(
                    onTap = { clickState.value() },
                    onDoubleTap = { doubleState.value() }
                )
            },
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                big,
                color = bigColor,
                fontSize = if (big.length <= 3) 26.sp else 22.sp,
                fontWeight = FontWeight.Bold,
                maxLines = 1
            )
            Text(small, color = XTextDim, fontSize = 10.sp, letterSpacing = 0.5.sp, maxLines = 1)
        }
    }
}
