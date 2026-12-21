package com.darklordreleases.xplayer.audio

import android.content.Context
import android.media.AudioFormat as AndroidAudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.net.Uri
import android.util.Log

/**
 * Decodifica un archivo a PCM con MediaExtractor + MediaCodec y calcula, en memoria:
 * picos de onda (25 bloques/s), BPM, KEY Camelot y los datos de las 4 ventanas
 * (espectrograma, osciloscopio, espectro y estereometro). No usa captura en tiempo real.
 */
object PcmDecoder {
    private const val TAG = "XPlayerPcm"

    fun analyze(
        context: Context,
        uri: Uri,
        durationMs: Long = 0L,
        path: String? = null,
        onProgress: (Float) -> Unit = {},
        isCancelled: () -> Boolean = { false }
    ): TrackAnalysis? {
        var extractor: MediaExtractor? = null
        var codec: MediaCodec? = null
        try {
            extractor = MediaExtractor()
            var opened = false
            if (!path.isNullOrBlank()) {
                runCatching { extractor.setDataSource(path) }.onSuccess { opened = true }
            }
            if (!opened) {
                runCatching { extractor.setDataSource(context, uri, null) }.onSuccess { opened = true }
            }
            if (!opened) {
                Log.e(TAG, "No se pudo abrir la fuente: $uri")
                return null
            }

            var trackIndex = -1
            var format: MediaFormat? = null
            for (i in 0 until extractor.trackCount) {
                val f = extractor.getTrackFormat(i)
                val mime = f.getString(MediaFormat.KEY_MIME) ?: ""
                if (mime.startsWith("audio/")) {
                    trackIndex = i
                    format = f
                    break
                }
            }
            if (trackIndex < 0 || format == null) return null
            extractor.selectTrack(trackIndex)
            val trackFormat = format
            val mime = trackFormat.getString(MediaFormat.KEY_MIME) ?: return null
            val durMs = if (durationMs > 0L) durationMs else {
                if (trackFormat.containsKey(MediaFormat.KEY_DURATION)) trackFormat.getLong(MediaFormat.KEY_DURATION) / 1000L else 0L
            }
            codec = MediaCodec.createDecoderByType(mime)
            codec.configure(trackFormat, null, null, 0)
            codec.start()

            var outFmt: MediaFormat? = null
            var analyzer: StreamAnalyzer? = null
            var inputDone = false
            var outputDone = false
            var idleAfterInput = 0
            val info = MediaCodec.BufferInfo()

            while (!outputDone) {
                if (isCancelled()) return null
                if (!inputDone) {
                    val inIdx = codec.dequeueInputBuffer(10_000)
                    if (inIdx >= 0) {
                        val buf = codec.getInputBuffer(inIdx)
                        if (buf == null) {
                            inputDone = true
                        } else {
                            val size = extractor.readSampleData(buf, 0)
                            if (size < 0) {
                                codec.queueInputBuffer(inIdx, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                                inputDone = true
                            } else {
                                codec.queueInputBuffer(inIdx, 0, size, extractor.sampleTime, 0)
                                extractor.advance()
                            }
                        }
                    }
                }
                val outIdx = codec.dequeueOutputBuffer(info, 10_000)
                if (outIdx == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    outFmt = codec.outputFormat
                } else if (outIdx == MediaCodec.INFO_OUTPUT_BUFFERS_CHANGED) {
                    // Ignorar; el formato no cambia.
                } else if (outIdx == MediaCodec.INFO_TRY_AGAIN_LATER) {
                    if (inputDone) {
                        idleAfterInput++
                        if (idleAfterInput > 500) outputDone = true
                    }
                } else if (outIdx >= 0) {
                    idleAfterInput = 0
                    if (info.size > 0) {
                        val fmt = outFmt ?: trackFormat
                        if (analyzer == null) {
                            val sr = if (fmt.containsKey(MediaFormat.KEY_SAMPLE_RATE))
                                fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE) else 44100
                            val ch = if (fmt.containsKey(MediaFormat.KEY_CHANNEL_COUNT))
                                fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT) else 2
                            analyzer = StreamAnalyzer(sr, ch, durMs, onProgress)
                        }
                        val buf = codec.getOutputBuffer(outIdx)
                        if (buf != null) {
                            buf.position(info.offset)
                            buf.limit(info.offset + info.size)
                            val enc = if (fmt.containsKey(MediaFormat.KEY_PCM_ENCODING))
                                fmt.getInteger(MediaFormat.KEY_PCM_ENCODING)
                            else AndroidAudioFormat.ENCODING_PCM_16BIT
                            analyzer.feed(buf, enc)
                        }
                    }
                    codec.releaseOutputBuffer(outIdx, false)
                    if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) outputDone = true
                }
            }
            if (isCancelled()) return null
            return analyzer?.finish()
        } catch (t: Throwable) {
            Log.e(TAG, "Error al analizar la pista", t)
            return null
        } finally {
            runCatching { codec?.stop() }
            runCatching { codec?.release() }
            runCatching { extractor?.release() }
        }
    }
}
