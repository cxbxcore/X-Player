"""Grabador de video (y audio): recibe capturas RGB y muestras PCM,
y las guarda en un MP4. La codificacion se hace en un hilo aparte para
no bloquear la interfaz mientras se graba."""
import queue
import threading

import numpy as np
import av


class VideoRecorder:
    def __init__(self, path, width, height, fps=30, audio_sr=44100,
                 has_audio=True):
        self.path = path
        self.width = int(width) + (int(width) % 2)
        self.height = int(height) + (int(height) % 2)
        self.fps = int(fps)
        self.audio_sr = int(audio_sr)
        self.has_audio = bool(has_audio)
        self._container = None
        self._vstream = None
        self._astream = None
        self._frames = 0
        self._audio_samples = 0
        self._last_video_sec = -1.0
        self._last_pkt_pts = -1
        self._last_pkt_dts = -1
        self._error = None
        self._q = queue.Queue()
        self._worker = None
        self._closed = False

    def start(self):
        container = av.open(self.path, mode="w")
        # Video
        vstream = container.add_stream("libx264", rate=self.fps)
        try:
            from fractions import Fraction
            vstream.time_base = Fraction(1, self.fps)
            vstream.cctx.time_base = vstream.time_base
        except Exception:
            pass
        try:
            vstream.cctx.options = {"preset": "veryfast", "crf": "20", "bf": "0"}
        except Exception:
            pass
        try:
            vstream.cctx.bframes = 0
            vstream.cctx.max_b_frames = 0
        except Exception:
            pass
        vc = vstream.cctx
        vc.width = self.width
        vc.height = self.height
        vc.pix_fmt = "yuv420p"
        # Audio
        astream = None
        if self.has_audio:
            try:
                astream = container.add_stream("aac", rate=self.audio_sr)
                ac = astream.cctx
                ac.format = "fltp"
                ac.layout = "stereo"
                ac.sample_rate = self.audio_sr
            except Exception:
                astream = None
                self.has_audio = False
        self._container = container
        self._vstream = vstream
        self._astream = astream
        self._frames = 0
        self._audio_samples = 0
        self._last_video_sec = -1.0
        self._last_pkt_pts = -1
        self._last_pkt_dts = -1
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def _run(self):
        try:
            while True:
                item = self._q.get()
                if item is None:
                    break
                kind = item[0]
                if kind == "video":
                    self._encode_video(item[1], item[2])
                elif kind == "audio":
                    self._encode_audio(item[1])
        except Exception as exc:
            self._error = str(exc)
        # Flush y cierre en el hilo de trabajo.
        try:
            if self._vstream is not None:
                for pkt in self._vstream.encode(None):
                    self._container.mux(pkt)
        except Exception:
            pass
        try:
            if self._astream is not None:
                for pkt in self._astream.encode(None):
                    self._container.mux(pkt)
        except Exception:
            pass
        try:
            if self._container is not None:
                self._container.close()
        except Exception:
            pass
        self._container = None

    def _encode_video(self, arr, pts=None):
        if self._container is None or self._error:
            return
        arr = np.ascontiguousarray(arr, dtype=np.uint8)
        if arr.shape[1] != self.width or arr.shape[0] != self.height:
            out = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            h = min(self.height, arr.shape[0])
            w = min(self.width, arr.shape[1])
            out[:h, :w] = arr[:h, :w]
            arr = out
        frame = av.VideoFrame.from_ndarray(arr, format="rgb24")
        from fractions import Fraction
        if pts is None:
            sec = self._frames / float(self.fps)
        else:
            sec = max(float(pts), 0.0)
        # Monotonicidad en segundos.
        last = getattr(self, "_last_video_sec", -1.0)
        if sec <= last:
            sec = last + (1.0 / float(self.fps))
        self._last_video_sec = sec
        tb = self._vstream.time_base
        if not tb or float(tb) == 0.0:
            tb = Fraction(1, self.fps)
        pts = int(round(sec / float(tb)))
        # Monotonicidad estricta en unidades de salida.
        if getattr(self, "_last_tb", None) != tb:
            self._last_pts = -1
            self._last_tb = tb
        if pts <= getattr(self, "_last_pts", -1):
            pts = getattr(self, "_last_pts", -1) + 1
        self._last_pts = pts
        frame.time_base = tb
        frame.pts = pts
        for pkt in self._vstream.encode(frame):
            last_pts = getattr(self, "_last_pkt_pts", -1)
            last_dts = getattr(self, "_last_pkt_dts", -1)
            if pkt.pts is None:
                pkt.pts = last_pts + 1
            if pkt.dts is None:
                pkt.dts = pkt.pts
            if pkt.pts <= last_pts:
                pkt.pts = last_pts + 1
            if pkt.dts <= last_dts:
                pkt.dts = pkt.pts
            if pkt.dts > pkt.pts:
                pkt.dts = pkt.pts
            self._last_pkt_pts = pkt.pts
            self._last_pkt_dts = pkt.dts
            self._container.mux(pkt)
        self._frames += 1

    def _encode_audio(self, arr):
        if self._container is None or self._error or not self.has_audio:
            return
        if arr is None:
            return
        a = np.asarray(arr, dtype=np.float32)
        if a.ndim != 2:
            return
        if a.shape[0] == 2 and a.shape[1] != 2:
            a = a.T
        if a.shape[1] != 2 or a.shape[0] == 0:
            return
        samples = np.ascontiguousarray(a.T, dtype=np.float32)
        frame = av.AudioFrame.from_ndarray(samples, format="fltp",
                                         layout="stereo")
        frame.sample_rate = self.audio_sr
        frame.pts = self._audio_samples
        try:
            frame.time_base = self._astream.time_base
        except Exception:
            pass
        for pkt in self._astream.encode(frame):
            self._container.mux(pkt)
        self._audio_samples += samples.shape[1]

    def write_rgb(self, arr, pts=None):
        if self._closed or self._error:
            return
        try:
            self._q.put(("video", np.array(arr, dtype=np.uint8, copy=True), pts))
        except Exception as exc:
            self._error = str(exc)

    def write_audio(self, arr):
        if self._closed or self._error or not self.has_audio:
            return
        try:
            self._q.put(("audio", np.array(arr, dtype=np.float32, copy=True)))
        except Exception as exc:
            self._error = str(exc)

    @property
    def frames(self):
        return self._frames

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._q.put(None)
        except Exception:
            pass
        if self._worker is not None:
            self._worker.join(timeout=30)
        self._worker = None