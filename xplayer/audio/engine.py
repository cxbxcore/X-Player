"""Motor de reproduccion con sounddevice (o reloj silencioso de respaldo)."""
import os
import threading
import time

import numpy as np
import sounddevice as sd


class PlayerEngine:
    def __init__(self, sr=44100):
        self.sr = sr
        self._lock = threading.RLock()
        self._pcm = None
        self._pos = 0
        self._playing = False
        self._volume = 1.0
        self._muted = False
        self._gain_cur = 1.0
        self._stream = None
        self._silent = False
        self._eof = False
        self._last_t = time.monotonic()
        self._cb_time = 0.0
        self._last_frames = 0
        self._latency = 0.0
        if os.environ.get("XPLAYER_NULL_AUDIO"):
            self._silent = True

    # --- propiedades ---
    @property
    def playing(self):
        with self._lock:
            return self._playing

    @property
    def duration(self):
        with self._lock:
            return len(self._pcm) / self.sr if self._pcm is not None else 0.0

    @property
    def has_pcm(self):
        with self._lock:
            return self._pcm is not None

    @property
    def eof(self):
        with self._lock:
            return self._eof

    @property
    def silent_mode(self):
        return self._silent

    def clear_eof(self):
        with self._lock:
            self._eof = False

    # --- audio ---
    def _gain(self):
        return 0.0 if self._muted else self._volume

    def _callback(self, outdata, frames, time_info, status):
        with self._lock:
            pcm = self._pcm
            if pcm is None or not self._playing:
                outdata.fill(0)
                self._last_frames = 0
                return
            pos = self._pos
            n = len(pcm)
            if pos >= n:
                outdata.fill(0)
                self._eof = True
                self._playing = False
                self._last_frames = 0
                return
            target = self._gain()
            g = self._gain_cur
            if abs(target - g) < 0.01:
                g = target
            elif target > g:
                g = min(target, g + 0.05)
            else:
                g = max(target, g - 0.05)
            self._gain_cur = g
            end = min(pos + frames, n)
            k = end - pos
            outdata[:k] = pcm[pos:end] * g
            if k < frames:
                outdata[k:] = 0
                self._pos = n
                self._eof = True
                self._playing = False
            else:
                self._pos = end
            self._last_frames = k
            self._cb_time = time.monotonic()

    def _ensure_stream(self):
        if self._silent or self._stream is not None:
            return
        try:
            try:
                stream = sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32",
                                         blocksize=1024, latency="low", callback=self._callback)
            except Exception:
                stream = sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32",
                                         blocksize=1024, callback=self._callback)
            stream.start()
            self._stream = stream
            try:
                self._latency = float(stream.latency)
            except Exception:
                self._latency = 0.0
        except Exception:
            self._stream = None
            self._silent = True

    # --- control ---
    def set_pcm(self, pcm):
        with self._lock:
            self._playing = False
            self._pcm = pcm
            self._pos = 0
            self._eof = False
            self._last_frames = 0
            self._last_t = time.monotonic()

    def play(self):
        with self._lock:
            pcm = self._pcm
            if pcm is None or len(pcm) == 0:
                return
            if self._pos >= len(pcm):
                self._pos = 0
            self._eof = False
            self._last_t = time.monotonic()
            self._cb_time = self._last_t
            self._last_frames = 0
            self._gain_cur = self._gain()
            if not self._silent:
                self._ensure_stream()
            self._playing = True

    def pause(self):
        with self._lock:
            self._playing = False

    def stop(self):
        with self._lock:
            self._playing = False
            self._pos = 0
            self._eof = False
            self._last_frames = 0
            self._last_t = time.monotonic()

    def seek(self, seconds):
        with self._lock:
            if self._pcm is None:
                return
            n = len(self._pcm)
            self._pos = int(min(max(0.0, seconds), max(0.0, n / self.sr - 1e-3)) * self.sr)
            self._eof = False
            self._last_t = time.monotonic()
            self._cb_time = self._last_t
            self._last_frames = 0

    def set_volume(self, v):
        with self._lock:
            self._volume = float(min(max(v, 0.0), 1.0))

    def set_muted(self, m):
        self._muted = bool(m)

    # --- reloj ---
    def tick(self):
        if not self._silent:
            return
        with self._lock:
            now = time.monotonic()
            if self._playing and self._pcm is not None:
                self._pos += int((now - self._last_t) * self.sr)
                n = len(self._pcm)
                if self._pos >= n:
                    self._pos = n
                    self._playing = False
                    self._eof = True
            self._last_t = now

    def position(self):
        with self._lock:
            pcm = self._pcm
            if pcm is None:
                return 0.0
            n = len(pcm)
            pos = self._pos
            if self._playing:
                if self._stream is not None:
                    base = pos - self._last_frames
                    elapsed = (time.monotonic() - self._cb_time) * self.sr
                    est = base - self._latency * self.sr + elapsed
                    est = max(0.0, min(est, float(pos)))
                    return est / self.sr
            return max(0, min(pos, n)) / self.sr

    def shutdown(self):
        with self._lock:
            self._playing = False
            st = self._stream
            self._stream = None
        if st is not None:
            try:
                st.stop()
                st.close()
            except Exception:
                pass
