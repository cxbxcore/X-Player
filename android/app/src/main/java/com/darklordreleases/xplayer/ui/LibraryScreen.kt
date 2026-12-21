package com.darklordreleases.xplayer.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.darklordreleases.xplayer.data.Track
import com.darklordreleases.xplayer.data.formatTime

enum class OrgTab(val label: String) {
    TRACKS("TRACKS"), ALBUMS("ÁLBUMES"), ARTISTS("ARTISTAS")
}

enum class SortField(val label: String) {
    TITLE("Título"), ARTIST("Artista"), ALBUM("Álbum"), DURATION("Duración"), ADDED("Añadido")
}

data class GroupRow(
    val key: String,
    val title: String,
    val subtitle: String,
    val tracks: List<Track>,
    val artTrack: Track? = null
)

@Composable
fun LibraryScreen(
    tracks: List<Track>,
    likes: Set<Long>,
    scanning: Boolean,
    scanProgress: Pair<Int, Int>,
    hasPermission: Boolean,
    activeTrackId: Long?,
    onRequestPermission: () -> Unit,
    onPlay: (List<Track>, Int) -> Unit,
    onLike: (Track) -> Unit,
    onRescan: () -> Unit
) {
    var tab by remember { mutableStateOf(OrgTab.TRACKS) }
    var query by remember { mutableStateOf("") }
    var sortField by remember { mutableStateOf(SortField.TITLE) }
    var asc by remember { mutableStateOf(true) }
    var sortOpen by remember { mutableStateOf(false) }
    var detail by remember { mutableStateOf<GroupRow?>(null) }

    BackHandler(enabled = detail != null) { detail = null }

    Column(Modifier.fillMaxSize().background(XBg)) {
        Row(
            Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("X-PLAYER", color = XAccent, fontWeight = FontWeight.Bold, fontSize = 17.sp, letterSpacing = 2.sp)
            Text("  // BIBLIOTECA", color = XTextDim, fontSize = 11.sp, letterSpacing = 1.5.sp)
            Spacer(Modifier.weight(1f))
            if (scanning) {
                CircularProgressIndicator(color = XAccent, strokeWidth = 2.dp, modifier = Modifier.size(16.dp))
            } else {
                IconButton(onClick = onRescan) { Icon(Icons.Default.Refresh, "Reescanear biblioteca", tint = XTextDim) }
            }
        }

        if (!hasPermission) {
            Column(
                Modifier.fillMaxSize().padding(28.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Text("X-PLAYER", color = XAccent, fontSize = 26.sp, fontWeight = FontWeight.Bold, letterSpacing = 4.sp)
                Spacer(Modifier.height(10.dp))
                Text(
                    "Para organizar y reproducir tu música local, X-Player necesita permiso para leer tus archivos de audio.",
                    color = XTextDim, fontSize = 13.sp
                )
                Spacer(Modifier.height(18.dp))
                Button(
                    onClick = onRequestPermission,
                    colors = ButtonDefaults.buttonColors(containerColor = XAccent)
                ) { Text("DAR ACCESO A LA MÚSICA", fontWeight = FontWeight.Bold, fontSize = 12.sp) }
            }
            return@Column
        }

        if (tracks.isEmpty()) {
            Column(
                Modifier.fillMaxSize().padding(28.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                if (scanning) {
                    CircularProgressIndicator(color = XAccent, strokeWidth = 2.dp, modifier = Modifier.size(28.dp))
                    Spacer(Modifier.height(14.dp))
                    Text("Escaneando biblioteca… ${scanProgress.first}/${scanProgress.second}", color = XTextDim, fontSize = 13.sp)
                } else {
                    Text("No se encontró música en este dispositivo.", color = XTextDim, fontSize = 13.sp)
                    Spacer(Modifier.height(14.dp))
                    Button(onClick = onRescan, colors = ButtonDefaults.buttonColors(containerColor = XAccent)) {
                        Text("VOLVER A ESCANEAR", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
            return@Column
        }

        LazyRow(
            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            items(OrgTab.entries) { t ->
                val sel = t == tab
                Box(
                    Modifier.clip(RoundedCornerShape(8.dp))
                        .background(if (sel) Color(0x33DC143C) else Color(0xFF0A0A0A))
                        .border(1.dp, if (sel) Color(0x99DC143C) else XBorder, RoundedCornerShape(8.dp))
                        .clickable { tab = t; detail = null }
                        .padding(horizontal = 12.dp, vertical = 7.dp)
                ) {
                    Text(
                        t.label,
                        color = if (sel) XAccentSoft else XTextDim,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 0.8.sp
                    )
                }
            }
        }

        // Busqueda por titulo, artista o album.
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(
                Modifier.weight(1f).height(38.dp)
                    .background(Color(0xFF0A0A0A), RoundedCornerShape(10.dp))
                    .border(1.dp, XBorder, RoundedCornerShape(10.dp))
                    .padding(horizontal = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Icon(Icons.Default.Search, null, tint = XTextMuted, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Box(Modifier.weight(1f)) {
                    if (query.isEmpty()) Text("Buscar título, artista o álbum…", color = XTextMuted, fontSize = 12.sp, maxLines = 1)
                    BasicTextField(
                        value = query,
                        onValueChange = { query = it },
                        singleLine = true,
                        textStyle = TextStyle(color = XText, fontSize = 13.sp),
                        cursorBrush = SolidColor(XAccent),
                        modifier = Modifier.fillMaxWidth()
                    )
                }
                if (query.isNotEmpty()) {
                    Icon(Icons.Default.Close, "Limpiar", tint = XTextMuted, modifier = Modifier.size(16.dp).clickable { query = "" })
                }
            }
            if (tab == OrgTab.TRACKS) {
                Spacer(Modifier.width(6.dp))
                Box {
                    Text(
                        "${sortField.label} ${if (asc) "↑" else "↓"}",
                        color = XTextDim, fontSize = 11.sp, fontWeight = FontWeight.Bold,
                        modifier = Modifier.clip(RoundedCornerShape(8.dp)).clickable { sortOpen = true }
                            .border(1.dp, XBorder, RoundedCornerShape(8.dp)).padding(horizontal = 8.dp, vertical = 8.dp)
                    )
                    DropdownMenu(expanded = sortOpen, onDismissRequest = { sortOpen = false }) {
                        for (f in SortField.entries) {
                            DropdownMenuItem(
                                text = {
                                    Text(
                                        f.label + if (f == sortField) (if (asc) "  ↑" else "  ↓") else "",
                                        color = if (f == sortField) XAccent else XText, fontSize = 13.sp
                                    )
                                },
                                onClick = {
                                    if (sortField == f) asc = !asc else {
                                        sortField = f
                                        asc = true
                                    }
                                    sortOpen = false
                                }
                            )
                        }
                    }
                }
            }
        }

        val filtered = remember(tracks, query) {
            val q = query.trim().lowercase()
            if (q.isEmpty()) tracks else tracks.filter {
                it.title.lowercase().contains(q) || it.artist.lowercase().contains(q) || it.album.lowercase().contains(q)
            }
        }

        Box(Modifier.weight(1f).fillMaxWidth()) {
            when (tab) {
                OrgTab.TRACKS -> {
                    val sortedTracks = remember(filtered, sortField, asc) {
                        filtered.sortedWith(trackComparator(sortField, asc))
                    }
                    LazyColumn(contentPadding = PaddingValues(top = 4.dp, bottom = 24.dp)) {
                        if (sortedTracks.isEmpty()) item { EmptyHint("Sin resultados.") }
                        itemsIndexed(sortedTracks, key = { _, t -> t.id }) { i, t ->
                            TrackRow(
                                track = t,
                                liked = t.id in likes,
                                active = t.id == activeTrackId,
                                onPlay = { onPlay(sortedTracks, i) },
                                onLike = { onLike(t) }
                            )
                        }
                    }
                }
                OrgTab.ALBUMS, OrgTab.ARTISTS -> {
                    val groups = remember(tab, filtered) { buildGroups(tab, filtered) }
                    val d = detail
                    if (d != null) {
                        DetailView(
                            row = d,
                            likes = likes,
                            activeTrackId = activeTrackId,
                            onPlay = onPlay,
                            onLike = onLike,
                            onBack = { detail = null }
                        )
                    } else {
                        LazyColumn(contentPadding = PaddingValues(top = 4.dp, bottom = 24.dp)) {
                            if (groups.isEmpty()) item { EmptyHint("Sin resultados.") }
                            itemsIndexed(groups, key = { _, g -> g.key }) { _, g ->
                                GroupItem(row = g, active = false, onClick = { detail = g }, onPlay = { onPlay(g.tracks, 0) })
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun EmptyHint(text: String) {
    Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
        Text(text, color = XTextMuted, fontSize = 12.sp)
    }
}

@Composable
private fun DetailView(
    row: GroupRow,
    likes: Set<Long>,
    activeTrackId: Long?,
    onPlay: (List<Track>, Int) -> Unit,
    onLike: (Track) -> Unit,
    onBack: () -> Unit
) {
    Column(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 6.dp, vertical = 4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, "Atrás", tint = XText) }
            ArtThumb(row.tracks.firstOrNull(), 42.dp)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(row.title, color = XText, fontSize = 16.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(row.subtitle, color = XTextDim, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Box(
                Modifier.size(38.dp).clip(CircleShape).background(Color(0x33DC143C)).clickable { onPlay(row.tracks, 0) },
                contentAlignment = Alignment.Center
            ) {
                PlayPauseGlyph(false, XAccentSoft, Modifier.size(15.dp))
            }
        }
        LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
            itemsIndexed(row.tracks, key = { _, t -> t.id }) { i, t ->
                TrackRow(
                    track = t,
                    liked = t.id in likes,
                    active = t.id == activeTrackId,
                    onPlay = { onPlay(row.tracks, i) },
                    onLike = { onLike(t) }
                )
            }
        }
    }
}

@Composable
fun ArtThumb(track: Track?, size: Dp) {
    val art = rememberArt(track)
    Box(
        Modifier.size(size).clip(RoundedCornerShape(6.dp)).background(Color.Black)
            .border(1.dp, Color(0xFF20202C), RoundedCornerShape(6.dp)),
        contentAlignment = Alignment.Center
    ) {
        if (art != null) {
            Image(art, null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        } else {
            Text("X", color = XTextMuted, fontSize = (size.value * 0.34f).sp, fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
fun TrackRow(
    track: Track,
    liked: Boolean,
    active: Boolean,
    onPlay: () -> Unit,
    onLike: () -> Unit
) {
    Row(
        Modifier.fillMaxWidth().background(if (active) Color(0x1ADC143C) else Color.Transparent)
            .clickable(onClick = onPlay).padding(start = 14.dp, end = 4.dp, top = 7.dp, bottom = 7.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        ArtThumb(track, 44.dp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(
                track.title,
                color = if (active) XAccentSoft else XText,
                fontSize = 14.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis
            )
            Text(
                "${track.artist} · ${track.album}",
                color = XTextDim, fontSize = 11.5.sp, maxLines = 1, overflow = TextOverflow.Ellipsis
            )
        }
        Spacer(Modifier.width(6.dp))
        Text(formatTime(track.durationMs), color = XTextMuted, fontSize = 11.sp)
        IconButton(onClick = onLike, modifier = Modifier.size(34.dp)) {
            Icon(
                if (liked) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                "Me gusta",
                tint = if (liked) XAccent else XTextMuted,
                modifier = Modifier.size(18.dp)
            )
        }
    }
}

@Composable
private fun GroupItem(row: GroupRow, active: Boolean, onClick: () -> Unit, onPlay: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().background(if (active) Color(0x1ADC143C) else Color.Transparent)
            .clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (row.artTrack != null) ArtThumb(row.artTrack, 46.dp) else Box(Modifier.size(46.dp))
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(row.title, color = XText, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(row.subtitle, color = XTextDim, fontSize = 11.5.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        Box(
            Modifier.size(34.dp).clip(CircleShape).background(Color(0x14FFFFFF)).clickable(onClick = onPlay),
            contentAlignment = Alignment.Center
        ) {
            PlayPauseGlyph(false, XText, Modifier.size(13.dp))
        }
    }
}

private fun trackComparator(field: SortField, asc: Boolean): Comparator<Track> {
    val c: Comparator<Track> = when (field) {
        SortField.TITLE -> compareBy<Track> { it.title.lowercase() }
        SortField.ARTIST -> compareBy<Track> { it.artist.lowercase() }
            .thenBy { it.album.lowercase() }.thenBy { it.trackNumber }
        SortField.ALBUM -> compareBy<Track> { it.album.lowercase() }.thenBy { it.trackNumber }
        SortField.DURATION -> compareBy<Track> { it.durationMs }
        SortField.ADDED -> compareBy<Track> { it.dateAddedSec }
    }
    return if (asc) c else c.reversed()
}

private fun buildGroups(tab: OrgTab, tracks: List<Track>): List<GroupRow> {
    return when (tab) {
        OrgTab.TRACKS -> emptyList()
        OrgTab.ALBUMS -> tracks.groupBy { it.album }.map { (album, list) ->
            val sorted = list.sortedWith(compareBy<Track> { it.trackNumber }.thenBy(String.CASE_INSENSITIVE_ORDER) { it.title })
            GroupRow("al:$album", album, "${sorted.first().albumArtist} · ${sorted.size} pistas", sorted, artTrack = sorted.first())
        }.sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER) { it.title })
        OrgTab.ARTISTS -> tracks.groupBy { it.artist }.map { (artist, list) ->
            val sorted = list.sortedWith(
                compareBy<Track> { it.album.lowercase() }.thenBy { it.trackNumber }.thenBy { it.title.lowercase() }
            )
            GroupRow(
                "ar:$artist", artist,
                "${sorted.size} pistas · ${sorted.map { it.album }.distinct().size} álbumes",
                sorted, artTrack = sorted.first()
            )
        }.sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER) { it.title })
    }
}
