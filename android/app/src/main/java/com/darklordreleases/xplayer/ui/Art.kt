package com.darklordreleases.xplayer.ui

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.util.LruCache
import androidx.compose.runtime.Composable
import androidx.compose.runtime.produceState
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import com.darklordreleases.xplayer.data.Track
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Carga perezosa de caratulas incrustadas con cache LRU pequena (bajo consumo de RAM). */
object ArtLoader {
    private val cache = object : LruCache<Long, ImageBitmap>(6) {}

    suspend fun load(context: Context, track: Track): ImageBitmap? = withContext(Dispatchers.IO) {
        cache.get(track.id)?.let { return@withContext it }
        val bmp = runCatching {
            val mmr = MediaMetadataRetriever()
            try {
                mmr.setDataSource(context, Uri.parse(track.uri))
                val bytes = mmr.embeddedPicture
                if (bytes != null) BitmapFactory.decodeByteArray(bytes, 0, bytes.size) else null
            } finally {
                runCatching { mmr.release() }
            }
        }.getOrNull() ?: return@withContext null
        val maxSide = 512
        val scaled = if (bmp.width > maxSide || bmp.height > maxSide) {
            val ratio = maxSide.toFloat() / maxOf(bmp.width, bmp.height)
            Bitmap.createScaledBitmap(bmp, (bmp.width * ratio).toInt().coerceAtLeast(1), (bmp.height * ratio).toInt().coerceAtLeast(1), true)
                .also { if (it !== bmp) bmp.recycle() }
        } else bmp
        val img = scaled.asImageBitmap()
        cache.put(track.id, img)
        img
    }
}

@Composable
fun rememberArt(track: Track?): ImageBitmap? {
    val ctx = LocalContext.current
    val state = produceState<ImageBitmap?>(initialValue = null, track?.id, track?.uri) {
        value = track?.let { runCatching { ArtLoader.load(ctx, it) }.getOrNull() }
    }
    return state.value
}
