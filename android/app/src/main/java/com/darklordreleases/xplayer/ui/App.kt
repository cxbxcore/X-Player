package com.darklordreleases.xplayer.ui

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import com.darklordreleases.xplayer.audio.PcmDecoder
import com.darklordreleases.xplayer.audio.TrackAnalysis
import com.darklordreleases.xplayer.data.LibraryRepository
import com.darklordreleases.xplayer.data.Track
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private fun audioPermission(): String =
    if (Build.VERSION.SDK_INT >= 33) Manifest.permission.READ_MEDIA_AUDIO else Manifest.permission.READ_EXTERNAL_STORAGE

private fun hasAudioPermission(context: Context): Boolean =
    ContextCompat.checkSelfPermission(context, audioPermission()) == PackageManager.PERMISSION_GRANTED

@Composable
private fun rememberPlayer(context: Context): ExoPlayer {
    val player = remember {
        ExoPlayer.Builder(context.applicationContext).build().apply {
            setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(C.USAGE_MEDIA)
                    .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
                    .build(),
                true
            )
            setHandleAudioBecomingNoisy(true)
        }
    }
    DisposableEffect(Unit) {
        onDispose { player.release() }
    }
    return player
}

@Composable
private fun rememberPlayerState(player: ExoPlayer): PlayerUiState {
    var state by remember { mutableStateOf(PlayerUiState()) }
    LaunchedEffect(player) {
        while (isActive) {
            val dur = player.duration
            state = PlayerUiState(
                isPlaying = player.isPlaying,
                mediaId = player.currentMediaItem?.mediaId?.toLongOrNull(),
                positionMs = player.currentPosition.coerceAtLeast(0L),
                durationMs = if (dur > 0) dur else 0L,
                repeatMode = player.repeatMode,
                active = player.playWhenReady &&
                    player.playbackState != Player.STATE_IDLE &&
                    player.playbackState != Player.STATE_ENDED,
                hasMedia = player.currentMediaItem != null
            )
            delay(16)
        }
    }
    return state
}

@Composable
fun AppRoot() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val repo = remember { LibraryRepository(context.applicationContext) }
    val tracks by repo.tracks.collectAsState()
    val likes by repo.likes.collectAsState()
    val scanning by repo.scanning.collectAsState()
    val scanProgress by repo.progress.collectAsState()

    var hasPermission by remember { mutableStateOf(hasAudioPermission(context)) }
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        hasPermission = granted || hasAudioPermission(context)
    }

    fun requestPermission() {
        launcher.launch(audioPermission())
    }

    LaunchedEffect(Unit) {
        if (!hasPermission) requestPermission()
    }
    LaunchedEffect(hasPermission) {
        if (hasPermission) repo.ensureLoaded()
    }

    val player = rememberPlayer(context)
    val playerState = rememberPlayerState(player)
    var tab by rememberSaveable { mutableStateOf(0) } // 0 = biblioteca, 1 = reproductor

    val currentTrack = remember(playerState.mediaId, tracks) {
        tracks.firstOrNull { it.id == playerState.mediaId }
    }

    // Analisis (BPM, KEY, waveform y 4 ventanas): empieza en cuanto la pista
    // esta cargada en el reproductor, este sonando o en pausa. Solo se cancela
    // y se borra al cambiar de pista o al quedar vacio el reproductor.
    var analysis by remember { mutableStateOf<TrackAnalysis?>(null) }
    var analysisProgress by remember { mutableFloatStateOf(0f) }
    var analysisDone by remember { mutableStateOf(false) }
    LaunchedEffect(currentTrack?.id) {
        val t = currentTrack
        if (t == null) {
            analysis = null
            analysisProgress = 0f
            analysisDone = false
            return@LaunchedEffect
        }
        analysis = null
        analysisProgress = 0f
        analysisDone = false
        var lastPct = -1
        val res = withContext(Dispatchers.Default) {
            runCatching {
                PcmDecoder.analyze(
                    context.applicationContext,
                    Uri.parse(t.uri),
                    t.durationMs,
                    path = t.path,
                    onProgress = { p ->
                        val pct = (p * 100f).toInt()
                        if (pct != lastPct) {
                            lastPct = pct
                            analysisProgress = p.coerceIn(0f, 1f)
                        }
                    },
                    isCancelled = { !isActive }
                )
            }.getOrNull()
        }
        if (isActive) {
            analysis = res
            analysisProgress = 1f
            analysisDone = true
        }
    }

    // Atras: en el reproductor vuelve a la biblioteca; en la biblioteca avisa
    // y, si se pulsa otra vez en menos de 2 s, sale de la aplicacion.
    var lastBackMs by remember { mutableLongStateOf(0L) }
    BackHandler {
        if (tab == 1) {
            tab = 0
        } else {
            val now = System.currentTimeMillis()
            if (now - lastBackMs < 2000L) {
                (context as? android.app.Activity)?.finish()
            } else {
                lastBackMs = now
                Toast.makeText(context, "Haga click atras para salir de la aplicación", Toast.LENGTH_SHORT).show()
            }
        }
    }

    val playTracks: (List<Track>, Int) -> Unit = { list, index ->
        if (list.isNotEmpty()) {
            val items = list.map { t ->
                MediaItem.Builder()
                    .setMediaId(t.id.toString())
                    .setUri(t.uri)
                    .setMediaMetadata(
                        MediaMetadata.Builder()
                            .setTitle(t.title)
                            .setArtist(t.artist)
                            .setAlbumTitle(t.album)
                            .build()
                    )
                    .build()
            }
            player.setMediaItems(items, index.coerceIn(0, items.size - 1), 0L)
            player.prepare()
            player.play()
            tab = 1
        }
    }

    Column(
        Modifier.fillMaxSize().background(XBg).windowInsetsPadding(WindowInsets.safeDrawing)
    ) {
        Box(Modifier.weight(1f).fillMaxWidth()) {
            if (tab == 0) {
                LibraryScreen(
                    tracks = tracks,
                    likes = likes,
                    scanning = scanning,
                    scanProgress = scanProgress,
                    hasPermission = hasPermission,
                    activeTrackId = playerState.mediaId,
                    onRequestPermission = { requestPermission() },
                    onPlay = playTracks,
                    onLike = { t -> repo.toggleLike(t.id) },
                    onRescan = { scope.launch { runCatching { repo.scan() } } }
                )
            } else {
                PlayerScreen(
                    track = currentTrack,
                    analysis = analysis,
                    playerState = playerState,
                    scanProgress = analysisProgress,
                    scanDone = analysisDone,
                    onTogglePlay = {
                        if (player.isPlaying) {
                            player.pause()
                        } else {
                            if (player.playbackState == Player.STATE_IDLE) player.prepare()
                            if (player.mediaItemCount > 0) player.play()
                        }
                    },
                    onNext = {
                        if (player.hasNextMediaItem()) player.seekToNextMediaItem() else {
                            player.seekTo(0, 0L)
                            player.play()
                        }
                    },
                    onPrev = {
                        if (player.currentPosition > 3000 || !player.hasPreviousMediaItem()) player.seekTo(0L)
                        else player.seekToPreviousMediaItem()
                    },
                    onSeek = { ms -> player.seekTo(ms.coerceAtLeast(0L)) },
                    onCycleRepeat = {
                        player.repeatMode = when (player.repeatMode) {
                            Player.REPEAT_MODE_OFF -> Player.REPEAT_MODE_ALL
                            Player.REPEAT_MODE_ALL -> Player.REPEAT_MODE_ONE
                            else -> Player.REPEAT_MODE_OFF
                        }
                    }
                )
            }
        }

        Row(
            Modifier.fillMaxWidth().height(50.dp).background(XPanel),
            verticalAlignment = Alignment.CenterVertically
        ) {
            BottomTab("BIBLIOTECA", tab == 0, Modifier.weight(1f)) { tab = 0 }
            BottomTab("REPRODUCTOR", tab == 1, Modifier.weight(1f)) { tab = 1 }
        }
    }
}

@Composable
private fun BottomTab(label: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier.clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Box(
                Modifier.width(if (selected) 22.dp else 0.dp).height(2.dp)
                    .background(if (selected) XAccent else XBg)
            )
            Spacer(Modifier.height(8.dp))
            Text(
                label,
                color = if (selected) XAccent else XTextMuted,
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.6.sp
            )
        }
    }
}
