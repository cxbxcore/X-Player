"""Waveform estilo Serato: canales L/R, color por bandas, picos multirresolucion,
zoom con +/-, desplazamiento, marcadores de beat y playhead."""
import json
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QFont, QPolygonF
from PySide6.QtWidgets import QWidget

from ..audio.analysis import PEAK_BLOCK, BAND8_HOP, BAND8_NFFT
from ..audio.dsp import make_colormap, HEAT_STOPS

COARSE_HOP = 1024
# Colores estilo Serato: rojo = graves, verde = medios, azul = agudos (más fríos/brillo).
WAVE_PALETTE = np.array([[255, 70, 60], [90, 185, 190], [20, 70, 255]], np.float32)

# Configuracion extraida de Serato DJ Pro 2 (serato_waveform.json): color por
# columna con 8 bandas de frecuencia, respuesta cuadratica y acabado pastel.
_SERATO_DEFAULTS = {
    "modelo_color": "clasico_3_bandas",
    "bandas_3_hz": [0, 220, 2200, 24000],
    "bandas_hz": [[20, 80], [80, 160], [160, 320], [320, 640], [640, 1280],
                  [1280, 2560], [2560, 5120], [5120, 16000]],
    "respuesta_banda": {"ganancia": 200.0, "exponente": 2.0, "max": 255, "escala_rgb": 256.0},
    "pesos_rgb": {
        "r": [0.004, 0.003, 0.002, 0.001, 0.0, 0.0, 0.0, 0.0],
        "g": [0.0, 0.0, 0.0, 0.002, 0.003, 0.002, 0.0, 0.0],
        "b": [0.0, 0.0, 0.0, 0.0, 0.0, 0.001, 0.002, 0.003],
    },
    "valor_ganancia": 1.66,
    "saturacion_max": 0.58,
    "saturacion_low_max": 0.85,
    "saturacion_ganancia": 1.6,
    "fondo_rgb": [0, 0, 0],
    "brillo_punta": 0.3,
    "brillo_curva": 2.0,
    # Paleta clasica: grave carmesi, medio calido (con rojo), agudo azul.
    "enfasis": [1.0, 1.05, 2.5],
    "potencia": 1.35,
    "base_rgb": [[1.0, 0.10, 0.24], [0.55, 1.0, 0.46], [0.4, 0.42, 1.0]],
}


def _load_serato_config():
    candidates = []
    base = getattr(sys, "_MEIPASS", None)
    if base:
        candidates.append(Path(base) / "xplayer" / "ui" / "serato_waveform.json")
    candidates.append(Path(__file__).with_name("serato_waveform.json"))
    for p in candidates:
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "pesos_rgb" in data:
                return data
        except (OSError, ValueError):
            pass
    return _SERATO_DEFAULTS


SERATO_CONFIG = _load_serato_config()
_RESP = SERATO_CONFIG.get("respuesta_banda", _SERATO_DEFAULTS["respuesta_banda"])
SERATO_RESP_GAIN = float(_RESP["ganancia"])
SERATO_RESP_EXP = float(_RESP["exponente"])
SERATO_RESP_MAX = float(_RESP["max"])
SERATO_RGB_SCALE = float(_RESP["escala_rgb"])
_PESOS = SERATO_CONFIG.get("pesos_rgb", _SERATO_DEFAULTS["pesos_rgb"])
SERATO_W_RED = np.array(_PESOS["r"], np.float32)
SERATO_W_GRN = np.array(_PESOS["g"], np.float32)
SERATO_W_BLU = np.array(_PESOS["b"], np.float32)
SERATO_VAL_GAIN = float(SERATO_CONFIG.get("valor_ganancia", 1.66))
SERATO_SAT_MAX = float(SERATO_CONFIG["saturacion_max"])
SERATO_SAT_LOW_MAX = float(SERATO_CONFIG.get("saturacion_low_max", 0.85))
SERATO_SAT_BOOST = float(SERATO_CONFIG["saturacion_ganancia"])
SERATO_BG = np.array(SERATO_CONFIG.get("fondo_rgb", [0, 0, 0]), np.float32)
SERATO_TIP_DARK = float(SERATO_CONFIG.get("brillo_punta", 0.3))
SERATO_TIP_CURVE = float(SERATO_CONFIG.get("brillo_curva", 2.0))
# Respaldo 3 bandas (analisis anteriores)
_OLD = SERATO_CONFIG if "base_rgb" in SERATO_CONFIG else _SERATO_DEFAULTS
SERATO_BASIS = np.array(_OLD["base_rgb"], np.float32)
SERATO_BAND_EMPH = np.array(_OLD["enfasis"], np.float32)
SERATO_BAND_POWER = float(_OLD["potencia"])
# Modelo de color: "clasico_3_bandas" (paleta de la v1.3) o "serato2_8_bandas".
SERATO_COLOR_MODEL = SERATO_CONFIG.get("modelo_color", "clasico_3_bandas")


def _band_overlap_matrix():
    """Fraccion de cada banda de 8 (Hz) que cae en cada banda clasica de 3."""
    ov = SERATO_CONFIG.get("overlap_3x8")
    if ov is not None:
        m = np.array(ov, np.float32)
        if m.shape == (3, 8):
            return m
    b8 = SERATO_CONFIG.get("bandas_hz", _SERATO_DEFAULTS["bandas_hz"])
    b3 = SERATO_CONFIG.get("bandas_3_hz", _SERATO_DEFAULTS["bandas_3_hz"])
    m = np.zeros((3, 8), np.float32)
    for j, (lo8, hi8) in enumerate(b8):
        width = max(float(hi8) - float(lo8), 1.0)
        for g in range(3):
            lo3, hi3 = float(b3[g]), float(b3[g + 1])
            ov = max(0.0, min(float(hi8), hi3) - max(float(lo8), lo3))
            m[g, j] = ov / width
    return m


_SERATO3_OVERLAP = _band_overlap_matrix()


def _hsv_to_rgb(hue, sat, val):
    """HSV (H 0..360, S y V 0..1) a RGB uint8, vectorizado."""
    h6 = (hue / 60.0) % 6.0
    i = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p = val * (1.0 - sat)
    q = val * (1.0 - sat * f)
    t = val * (1.0 - sat * (1.0 - f))
    out = np.empty((len(hue), 3), np.float32)
    for k, (cr, cg, cb) in enumerate(((val, t, p), (q, val, p), (p, val, t),
                                      (p, q, val), (t, p, val), (val, p, q))):
        m = i == k
        out[m, 0] = cr[m] if isinstance(cr, np.ndarray) else cr
        out[m, 1] = cg[m] if isinstance(cg, np.ndarray) else cg
        out[m, 2] = cb[m] if isinstance(cb, np.ndarray) else cb
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


def _rgb_to_hsv_parts(raw):
    """Hue (0..360) y saturacion (0..1) de un RGB float (n, 3)."""
    mx = raw.max(axis=1)
    mn = raw.min(axis=1)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = raw[:, 0], raw[:, 1], raw[:, 2]
    hue = np.zeros(len(raw), np.float32)
    m_r = mx == r
    m_g = (mx == g) & ~m_r
    m_b = ~(m_r | m_g)
    hue[m_r] = ((g[m_r] - b[m_r]) / d[m_r]) % 6.0
    hue[m_g] = (b[m_g] - r[m_g]) / d[m_g] + 2.0
    hue[m_b] = (r[m_b] - g[m_b]) / d[m_b] + 4.0
    hue = (hue * 60.0) % 360.0
    sat = d / np.maximum(mx, 1e-6)
    return hue, sat, mx


def _serato2_band_colors(b8):
    """Color RGB por columna con el modelo de Serato DJ Pro 2: 8 bandas
    (grave -> agudo) -> respuesta cuadratica -> pesos R/G/B -> acabado pastel."""
    a = np.clip(b8.astype(np.float32) / 255.0, 0.0, 1.0)
    t = np.floor(np.minimum(SERATO_RESP_GAIN * (a ** SERATO_RESP_EXP), SERATO_RESP_MAX))
    raw = np.empty((len(t), 3), np.float32)
    raw[:, 0] = SERATO_RGB_SCALE * (t @ SERATO_W_RED)
    raw[:, 1] = SERATO_RGB_SCALE * (t @ SERATO_W_GRN)
    raw[:, 2] = SERATO_RGB_SCALE * (t @ SERATO_W_BLU)
    raw = np.minimum(raw, 255.0)
    hue, sat, mx = _rgb_to_hsv_parts(raw)
    sat = np.clip(sat * SERATO_SAT_BOOST, 0.0, SERATO_SAT_MAX)
    val = np.clip(mx * SERATO_VAL_GAIN / 255.0, 0.0, 1.0)
    return _hsv_to_rgb(hue, sat, val)


def _classic_serato_colors(w):
    """Paleta clasica (v1.3): 3 pesos low/mid/high -> color pastel brillante."""
    w = w.astype(np.float32)
    we = w * SERATO_BAND_EMPH
    we = we / np.maximum(we.sum(axis=1, keepdims=True), 1e-6)
    we = we ** SERATO_BAND_POWER
    we = we / np.maximum(we.sum(axis=1, keepdims=True), 1e-6)
    v = we @ SERATO_BASIS
    hue, sat, mx = _rgb_to_hsv_parts(v)
    # El grave (peso low alto) admite mas saturacion: rojo carmesi intenso.
    low_w = np.clip(we[:, 0], 0.0, 1.0)
    sat_max = SERATO_SAT_MAX + (SERATO_SAT_LOW_MAX - SERATO_SAT_MAX) * low_w ** 1.5
    sat = np.minimum(sat * SERATO_SAT_BOOST, sat_max)
    val = np.ones_like(mx)
    return _hsv_to_rgb(hue, sat, val)


def _serato_band_colors(bands):
    """Respaldo 3 bandas: color RGB por bloque con el aspecto pastel de Serato."""
    return _classic_serato_colors(bands)


def _serato_classic_colors_from_bands8(b8):
    """Detalle de 8 bandas por columna, pero con la paleta clasica de 3 bandas."""
    a = np.clip(b8.astype(np.float32) / 255.0, 0.0, 1.0)
    p3 = (a * a) @ _SERATO3_OVERLAP.T
    w = np.sqrt(np.maximum(p3, 0.0))
    tot = w.sum(axis=1, keepdims=True)
    w = np.where(tot > 1e-9, w / np.maximum(tot, 1e-9), 0.34)
    return _classic_serato_colors(w)


HUMAN_COLORS = {
    3: (183, 0, 7),
    4: (17, 238, 0),
    5: (10, 0, 255),
    6: (159, 235, 238),
    7: (255, 0, 244),
    8: (238, 225, 0),
    9: (255, 162, 19),
    10: (159, 235, 238),
}


class WaveformWidget(QWidget):
    seekRequested = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(90)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.analysis = None
        self.pcm = None
        self.sr = 44100
        self.duration = 0.0
        self.zoom = 1.0
        self.view_start = 0.0
        self.follow = True
        self.playhead = 0.0
        self._pix = None
        self._dirty = True
        self._press_x = None
        self._press_view = 0.0
        self._drag_moved = False
        self._pan_x = None
        self._pan_view = 0.0
        self._pan_moved = False
        self._hover_x = None
        self.waveform_style = "serato"  # serato | rekordbox | oscilloscope | minimeters | x_waveform
        self._nudge_step_beats = 0.125
        self.human_mode = 0
        self.pixel_hell = False
        self.pixel_scale = 1
        self._x_agc_peak = 0.0
        self._serato_cols = None
        self._s8_prefix = None
        self._s8_track = None
        self._s8_n = 0
        self._col_cache = None

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(600, 170)

    # ------------------------------------------------------------------ datos
    def set_track(self, analysis, pcm, sr, duration):
        self.analysis = analysis
        self.pcm = pcm
        self.sr = sr
        self.duration = max(float(duration), 1e-3) if (analysis is not None and duration > 0) else 0.0
        self.zoom = 1.0
        self.view_start = 0.0
        self.follow = True
        self.playhead = 0.0
        self._serato_cols = None
        self._s8_prefix = None
        self._s8_track = None
        self._s8_n = 0
        self._col_cache = None
        self.invalidate()

    def invalidate(self):
        self._dirty = True
        self.update()

    def _span(self):
        return self.duration / self.zoom if self.duration > 0 else 1.0

    # ------------------------------------------------------------------ zoom
    def max_zoom(self):
        return max(1.0, self.duration / 0.25) if self.duration > 0 else 1.0

    def set_zoom(self, z, anchor_frac=0.5):
        if self.analysis is None or self.duration <= 0:
            return
        z = min(max(1.0, z), self.max_zoom())
        old_span = self.duration / self.zoom
        anchor_t = self.view_start + anchor_frac * old_span
        if abs(z - self.zoom) > 1e-9:
            self._col_cache = None
        self.zoom = z
        span = self.duration / z
        if z <= 1.0001:
            self.view_start = 0.0
        else:
            self.view_start = min(max(0.0, anchor_t - anchor_frac * span),
                                  max(0.0, self.duration - span))
        self.invalidate()

    def zoom_in(self):
        self.set_zoom(self.zoom * 1.6, 0.5)

    def zoom_out(self):
        z = self.zoom / 1.6
        self.set_zoom(1.0 if z < 1.05 else z, 0.5)

    def zoom_fit(self):
        self.set_zoom(1.0, 0.5)

    def set_style(self, style):
        if style not in ("serato", "rekordbox", "oscilloscope", "minimeters", "x_waveform"):
            return
        if style != self.waveform_style:
            self._col_cache = None
        self.waveform_style = style
        self.invalidate()

    def set_nudge_step_beats(self, beats):
        try:
            self._nudge_step_beats = float(beats)
        except (TypeError, ValueError):
            pass

    # ------------------------------------------------------------------ playhead
    def set_playhead(self, t):
        self.playhead = float(t)
        if self.follow and self.zoom > 1.0001 and self.analysis is not None and self.duration > 0:
            span = self.duration / self.zoom
            # Playhead estatico: la vista sigue al playhead al 38 % para que
            # el waveform se mueva bajo el playhead.
            desired = self.playhead - span * 0.38
            new_start = min(max(0.0, desired), max(0.0, self.duration - span))
            # Solo regenerar el pixmap si la vista cambia mas de un pixel;
            # cambios sub-pixel no se notan y evitan regeneracion cada frame
            # (causa del lag, incluso en maximo zoom).
            pix_threshold = span / max(1.0, float(self.width()))
            if abs(new_start - self.view_start) > pix_threshold:
                self.view_start = new_start
                self.invalidate()
        self.update()

        # ------------------------------------------------------------------ render
    def resizeEvent(self, ev):
        self._dirty = True
        super().resizeEvent(ev)

    # ------------------------------------------------------------------ analisis previo
    def _amps_from_edges(self, edges, a, span, ncol_ref=None):
        """Picos L/R por columna a partir de los bordes de tiempo (muestras).
        ncol_ref es el ancho de la vista completa (no del bloque) para elegir
        la misma resolucion de picos que el render normal."""
        sr = self.sr
        n = len(self.pcm)
        ncol = max(1, int(ncol_ref) if ncol_ref else (len(edges) - 1))
        if (span * sr) / ncol / PEAK_BLOCK < 4.0:
            # Muestras crudas: max(|L|), max(|R|) por columna
            idx0 = np.clip(np.floor(edges[:-1]).astype(np.int64), 0, n - 1)
            i0 = int(idx0[0])
            i1 = int(min(n, int(idx0[-1]) + 2))
            sub = self.pcm[i0:i1]
            ch = np.empty((len(sub), 4), np.float32)
            ch[:, 0] = sub[:, 0]
            ch[:, 1] = -sub[:, 0]
            ch[:, 2] = sub[:, 1]
            ch[:, 3] = -sub[:, 1]
            st = np.clip(idx0 - i0, 0, len(sub) - 1)
            res = np.maximum.reduceat(ch, st, axis=0)
            amp_l = res[:, 0]
            amp_r = res[:, 2]
        else:
            bpc = (span * sr) / ncol / PEAK_BLOCK
            lv_i = int(np.clip(np.floor(np.log2(max(bpc, 1.0))), 0, len(a.levels) - 1))
            lv = a.levels[lv_i]
            blen = PEAK_BLOCK * (1 << lv_i)
            m = len(lv)
            st = np.clip(np.floor(edges[:-1] / blen).astype(np.int64), 0, m - 1)
            lo = np.minimum.reduceat(lv, st, axis=0)
            hi = np.maximum.reduceat(lv, st, axis=0)
            amp_l = np.maximum(np.abs(lo[:, 0]), np.abs(hi[:, 1]))
            amp_r = np.maximum(np.abs(lo[:, 2]), np.abs(hi[:, 3]))
        return np.clip(amp_l, 0.0, 1.2), np.clip(amp_r, 0.0, 1.2)

    def _colors_for_mids(self, a, edges, amp_l, amp_r, style=None):
        """Color RGB por columna segun el estilo de waveform."""
        if style is None:
            style = self.waveform_style
        W = max(1, len(edges) - 1)
        mids = (edges[:-1] + edges[1:]) * 0.5
        if style in ("serato", "rekordbox", "oscilloscope", "minimeters", "x_waveform"):
            if style == "minimeters":
                # Color map por volumen (estilo MiniMeters Color Map).
                ampm = np.clip(np.maximum(amp_l, amp_r), 0.0, 1.0)
                idx = np.clip((np.sqrt(ampm) * 255.0), 0, 255).astype(np.int32)
                cmap = make_colormap(HEAT_STOPS, 256)
                return cmap[idx]
            if len(a.bands):
                if style in ("serato", "x_waveform"):
                    b8 = getattr(a, "bands8", None)
                    if b8 is not None and len(b8) > 1 and b8.shape[1] == 8:
                        # Color por columna de pantalla con las 8 bandas de
                        # Serato DJ Pro 2 (sin suavizado temporal).
                        if self._s8_prefix is None or self._s8_track is not a or self._s8_n != len(b8):
                            f8 = b8.astype(np.float32)
                            pref = np.zeros((len(f8) + 1, 8), np.float32)
                            np.cumsum(f8, axis=0, out=pref[1:])
                            self._s8_prefix = pref
                            self._s8_track = a
                            self._s8_n = len(f8)
                        pref = self._s8_prefix
                        nfr = self._s8_n
                        halfw = BAND8_NFFT * 0.5
                        f0 = np.floor((edges[:-1] - halfw) / BAND8_HOP).astype(np.int64)
                        f1 = np.ceil((edges[1:] - halfw) / BAND8_HOP).astype(np.int64)
                        f0 = np.clip(f0, 0, nfr - 1)
                        f1 = np.clip(f1, 0, nfr)
                        f1 = np.maximum(f1, f0 + 1)
                        bandcol = (pref[f1] - pref[f0]) / (f1 - f0)[:, None].astype(np.float32)
                        if SERATO_COLOR_MODEL == "serato2_8_bandas":
                            return _serato2_band_colors(bandcol)
                        return _serato_classic_colors_from_bands8(bandcol)
                    if self._serato_cols is None:
                        self._serato_cols = _serato_band_colors(a.bands)
                    ci = np.clip((mids / COARSE_HOP).astype(np.int32), 0, len(self._serato_cols) - 1)
                    return self._serato_cols[ci]
                ci = np.clip((mids / COARSE_HOP).astype(np.int32), 0, len(a.bands) - 1)
                wts = a.bands[ci].astype(np.float32) ** 1.25
                wts[:, 2] *= 1.25
                wts = wts / np.maximum(wts.sum(axis=1, keepdims=True), 1e-6)
                pal = WAVE_PALETTE.copy()
                if style == "rekordbox":
                    pal[1] = np.array([120, 245, 90], np.float32)
                elif style == "oscilloscope":
                    pal[0] = np.array([255, 90, 70], np.float32)
                    pal[1] = np.array([255, 220, 90], np.float32)
                    pal[2] = np.array([90, 180, 255], np.float32)
                return np.clip(wts @ pal, 0, 255).astype(np.uint8)
            return np.tile(np.array([[70, 140, 255]], np.uint8), (W, 1))
        return np.tile(np.array([[200, 200, 210]], np.uint8), (W, 1))

    def _column_cache_for(self, a, W):
        c = getattr(self, "_col_cache", None)
        if not c:
            return None
        if (c["analysis"] is not a or c["pcm"] is not self.pcm
                or c["style"] != self.waveform_style or c["sr"] != self.sr
                or c["width"] != W
                or abs(c["zoom"] - self.zoom) > 1e-6 * max(1.0, self.zoom)):
            self._col_cache = None
            return None
        return c

    _MAX_CACHE_COLS = 6000000

    def precompute_columns(self, on_progress=None, should_continue=None):
        """Analiza la pista al zoom actual: calcula picos y color por columna
        para toda la cancion una sola vez. Permite que la grabacion sea fluida
        tanto con el zoom al maximo como al minimo."""
        a = self.analysis
        pcm = self.pcm
        if a is None or pcm is None or self.duration <= 0:
            return False
        w_px = self.width()
        if w_px <= 0:
            return False
        dpr = self.devicePixelRatioF()
        W = max(1, int(round(w_px * dpr)))
        zoom = self.zoom
        style = self.waveform_style
        span = self.duration / zoom
        dt = span / float(W)
        if dt <= 0:
            return False
        ncols = max(1, int(np.ceil(self.duration / dt - 1e-9)))
        j_start, j_end = 0, ncols
        if ncols > self._MAX_CACHE_COLS:
            j_start = max(0, min(int(self.view_start / dt), ncols - self._MAX_CACHE_COLS))
            j_end = j_start + self._MAX_CACHE_COLS
        total = j_end - j_start
        camp_l = np.zeros(total, np.float32)
        camp_r = np.zeros(total, np.float32)
        ccol = np.zeros((total, 3), np.uint8)
        sr = self.sr
        chunk = 32768 if total > 65536 else max(1, total // 8)
        done = 0
        while done < total:
            if should_continue is not None and not should_continue():
                return False
            n = min(chunk, total - done)
            g0 = j_start + done
            g1 = g0 + n
            edges = np.linspace(g0 * dt * sr, g1 * dt * sr, n + 1)
            al, ar = self._amps_from_edges(edges, a, span, ncol_ref=W)
            cc = self._colors_for_mids(a, edges, al, ar, style=style)
            camp_l[done:done + n] = al
            camp_r[done:done + n] = ar
            ccol[done:done + n] = cc
            done += n
            if on_progress is not None:
                on_progress(done / float(total))
        if (self.analysis is not a or self.pcm is not pcm
                or self.waveform_style != style
                or abs(self.zoom - zoom) > 1e-6 * max(1.0, zoom)
                or self.width() != w_px):
            self._col_cache = None
            return True
        self._col_cache = {
            "analysis": a, "pcm": pcm, "style": style, "sr": self.sr,
            "zoom": zoom, "width": W, "dt": dt,
            "start": j_start, "end": j_end,
            "amp_l": camp_l, "amp_r": camp_r, "color": ccol,
        }
        self._dirty = True
        self.update()
        return True

    def _ensure_pix(self):
        if self._pix is not None and not self._dirty:
            return
        dpr = self.devicePixelRatioF()
        W = max(1, int(round(self.width() * dpr)))
        H = max(1, int(round(self.height() * dpr)))
        arr = np.zeros((H, W, 3), np.uint8)
        if getattr(self, "pixel_hell", False):
            mode = 1
        else:
            mode = getattr(self, "human_mode", 0)
        if mode == 2:
            base = np.array([255.0, 255.0, 255.0], np.float32)
            grad = np.ones((H, 1, 1), dtype=np.float32)
        elif mode != 0:
            base = np.array([0.0, 0.0, 0.0], np.float32)
            grad = np.ones((H, 1, 1), dtype=np.float32)
        elif self.waveform_style in ("serato", "x_waveform"):
            # Fondo de Serato segun el JSON (negro puro).
            base = SERATO_BG
            grad = np.ones((H, 1, 1), dtype=np.float32)
        else:
            # Fondo con degradado vertical sutil (estilo Serato kRGBWaveformGradient).
            base = np.array([8.0, 8.0, 13.0], np.float32)
            grad = np.linspace(0.78, 1.18, H, dtype=np.float32)[:, None, None]
        arr[:, :] = np.clip(base[None, None, :] * grad, 0, 255).astype(np.uint8)
        a = self.analysis
        strip_h = 0
        top = 0
        if a is not None and self.duration > 0 and self.pcm is not None:
            sr = self.sr
            strip_h = int(round(20 * dpr))
            top = strip_h
            avail = max(1, H - strip_h)
            gap = max(1, int(round(dpr)))
            yc = top + avail // 2
            half = max(1, min(yc - top, H - gap - yc) - int(round(4 * dpr)))
            span = self.duration / self.zoom
            gain = 1.25
            amp_l = amp_r = None
            col = None
            cache = self._column_cache_for(a, W)
            if cache is not None:
                dt = cache["dt"]
                cs, ce = cache["start"], cache["end"]
                j0 = int(round(self.view_start / dt))
                if j0 < cs:
                    j0 = cs
                if j0 + W > ce:
                    j0 = ce - W
                if cs <= j0 and j0 + W <= ce:
                    rel = j0 - cs
                    amp_l = cache["amp_l"][rel:rel + W]
                    amp_r = cache["amp_r"][rel:rel + W]
                    col = cache["color"][rel:rel + W]
            if col is None:
                edges = np.linspace(self.view_start * sr,
                                     (self.view_start + span) * sr, W + 1)
                amp_l, amp_r = self._amps_from_edges(edges, a, span, ncol_ref=W)
                col = self._colors_for_mids(a, edges, amp_l, amp_r)

            if self.waveform_style == "x_waveform":
                cur_peak = float(np.max(np.concatenate([amp_l, amp_r]))) if amp_l.size else 0.0
                self._x_agc_peak = max(self._x_agc_peak * 0.99, cur_peak)
                agc_peak = max(self._x_agc_peak, 1e-4)
                auto_gain = 0.95 / agc_peak
                amp_l = np.clip(amp_l * auto_gain, 0.0, 1.2)
                amp_r = np.clip(amp_r * auto_gain, 0.0, 1.2)

            if mode == 2:
                col = np.full((W, 3), 0, dtype=np.uint8)
            elif mode in HUMAN_COLORS:
                c = HUMAN_COLORS[mode]
                col = np.tile(np.array([c], dtype=np.uint8), (W, 1))
            elif mode != 0:
                col = np.full((W, 3), 255, dtype=np.uint8)

            y_off = np.arange(top, H, dtype=np.float32)[:, None]
            al = (amp_l.astype(np.float32) * np.float32(half * gain))[None, :]
            ar = (amp_r.astype(np.float32) * np.float32(half * gain))[None, :]
            yc_r = yc + gap
            mask_l = (y_off >= (yc - al)) & (y_off < yc) & (al > 0.05)
            mask_r = (y_off >= yc_r) & (y_off < (yc_r + ar)) & (ar > 0.05)
            mask = mask_l | mask_r
            if mask.any():
                region = arr[top:H]
                bcol = np.broadcast_to(col[None, :, :], (avail, W, 3))
                if self.waveform_style in ("serato", "x_waveform") and mode == 0:
                    # Brillo tipo Serato: maximo en el centro del canal y algo
                    # mas apagado hacia las puntas (gamma visual del waveform).
                    dl = np.clip((yc - y_off) / np.maximum(al, 1e-6), 0.0, 1.0)
                    dr = np.clip((y_off - yc_r) / np.maximum(ar, 1e-6), 0.0, 1.0)
                    fade = np.where(mask_l, 1.0 - SERATO_TIP_DARK * dl ** SERATO_TIP_CURVE,
                                    np.where(mask_r, 1.0 - SERATO_TIP_DARK * dr ** SERATO_TIP_CURVE, 1.0))
                    region[mask] = np.clip(bcol[mask] * fade[mask][:, None], 0, 255).astype(np.uint8)
                else:
                    region[mask] = bcol[mask]

        img = QImage(arr.tobytes(), W, H, W * 3, QImage.Format_RGB888)
        pm = QPixmap.fromImage(img)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, False)
        if a is not None and self.duration > 0:
            self._paint_beats(p, a, W, H, top, strip_h, self._span(), dpr)
            # linea central sutil
            p.setPen(QPen(QColor(255, 255, 255, 16), 1))
            ycl = top + max(1, H - top) // 2
            p.drawLine(0, ycl, W, ycl)
        p.end()
        # Pixel Hell: pixelar el waveform renderizado a resolucion completa,
        # sin cambiar su tamano final.
        if getattr(self, "pixel_hell", False):
            scale = 6
            small_w = max(1, W // scale)
            small_h = max(1, H // scale)
            small = pm.scaled(small_w, small_h, Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.FastTransformation)
            pm = small.scaled(W, H, Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.FastTransformation)
        pm.setDevicePixelRatio(dpr)
        self._pix = pm
        self._dirty = False

    def _paint_beats(self, p, a, W, H, top, strip_h, span, dpr):
        mode = 1 if getattr(self, "pixel_hell", False) else getattr(self, "human_mode", 0)
        beats = a.beats
        if beats is None or len(beats) == 0:
            return
        x0 = self.view_start
        lo = int(np.searchsorted(beats, x0 - 1e-4))
        hi = int(np.searchsorted(beats, x0 + span + 1e-4))
        period = a.beat_period or 0.5
        tick_w = max(1, int(round(dpr)))
        for i in range(lo, hi):
            t = float(beats[i])
            xi = int(round((t - x0) / span * W))
            if xi < 0 or xi >= W:
                continue
            bar = (i % 4 == 0)
            # Lineas de grid sin etiquetas y con la misma opacidad.
            if mode == 2:
                grid_col = QColor(0, 0, 0, 70)
            else:
                grid_col = QColor(255, 255, 255, 70)
            p.setPen(QPen(grid_col, 1))
            p.drawLine(xi, top, xi, H)
            if mode == 1:
                tick_col = QColor(255, 255, 255) if bar else QColor(180, 180, 180)
            elif mode == 2:
                tick_col = QColor(0, 0, 0) if bar else QColor(90, 90, 90)
            else:
                tick_col = QColor("#ff2d95") if bar else QColor("#8a8aa2")
            p.setPen(QPen(tick_col, tick_w + (1 if bar else 0)))
            p.drawLine(xi, max(top, strip_h - int(round(8 * dpr))), xi, strip_h - 1)

    def paintEvent(self, ev):
        self._ensure_pix()
        p = QPainter(self)
        p.drawPixmap(0, 0, self._pix)
        mode = 1 if getattr(self, "pixel_hell", False) else getattr(self, "human_mode", 0)
        ink = QColor(0, 0, 0) if mode == 2 else QColor(255, 255, 255)
        if getattr(self, "pixel_hell", False):
            ink = QColor(255, 255, 255)
        if self.waveform_style == "x_waveform":
            # Playhead blanco y delgado (estilo Serato), sin brillo grueso.
            ph_col = QColor(255, 255, 255)
            thin_only = True
        else:
            ph_col = QColor(255, 45, 149)
            thin_only = False
        if self.analysis is None or self.duration <= 0:
            p.setPen(QColor("#55556a"))
            f = QFont(self.font())
            f.setPixelSize(11)
            p.setFont(f)
            p.drawText(self.rect(), int(Qt.AlignCenter),
                       "Waveform estilo Serato — abre una pista para verla")
            p.end()
            return
        span = self._span()
        w = float(self.width())
        h = float(self.height())
        xp = (self.playhead - self.view_start) / span * w
        if -3.0 <= xp <= w + 3.0:
            p.setRenderHint(QPainter.Antialiasing, True)
            if not thin_only:
                p.setPen(QPen(ph_col, 6))
                p.drawLine(QPointF(xp, 0), QPointF(xp, h))
            line_col = QColor(255, 255, 255) if thin_only else ink
            p.setPen(QPen(line_col, 1.6))
            p.drawLine(QPointF(xp, 0), QPointF(xp, h))
            p.setPen(Qt.NoPen)
            p.setBrush(line_col)
            p.drawPolygon(QPolygonF([QPointF(xp - 5, 0), QPointF(xp + 5, 0), QPointF(xp, 8)]))
        p.end()

    # ------------------------------------------------------------------ raton
    def _clamp_view(self, v):
        span = self._span()
        return min(max(0.0, v), max(0.0, self.duration - span))

    def _playhead_x(self):
        if self.analysis is None or self.duration <= 0:
            return None
        span = self._span()
        if self.playhead < self.view_start or self.playhead > self.view_start + span:
            return None
        return (self.playhead - self.view_start) / span * float(self.width())

    def _near_playhead(self, x, y=None):
        px = self._playhead_x()
        if px is None:
            return False
        if abs(x - px) > 16.0:
            return False
        if y is not None and y <= 14.0:
            return True
        return abs(x - px) <= 12.0

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.analysis is not None:
            self._press_x = ev.position().x()
            self._press_view = self.view_start
            self._drag_moved = False
            self.setCursor(Qt.ClosedHandCursor)
        elif ev.button() == Qt.RightButton and self.analysis is not None:
            # Clic derecho: arrastrar para recorrer la vista; clic sin
            # arrastre mueve el playhead (seek) a la posicion indicada.
            self._pan_x = ev.position().x()
            self._pan_view = self.view_start
            self._pan_moved = False
            self.follow = False
            self.setCursor(Qt.ClosedHandCursor)
            ev.accept()
            return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._press_x is not None and (ev.buttons() & Qt.LeftButton):
            dx = ev.position().x() - self._press_x
            if abs(dx) > 3 and self.zoom > 1.0001:
                self._drag_moved = True
                self.follow = False
                px_per_s = self.width() / self._span()
                self.view_start = self._clamp_view(self._press_view - dx / max(px_per_s, 1e-6))
                self.invalidate()
        elif self._pan_x is not None and (ev.buttons() & Qt.RightButton):
            dx = ev.position().x() - self._pan_x
            if abs(dx) > 3:
                self._pan_moved = True
            px_per_s = self.width() / self._span()
            self.follow = False
            self.view_start = self._clamp_view(self._pan_view - dx / max(px_per_s, 1e-6))
            self.invalidate()
        elif self._press_x is None and self._pan_x is None:
            if self._near_playhead(ev.position().x(), ev.position().y()):
                self.setCursor(Qt.OpenHandCursor)
            else:
                self.setCursor(Qt.PointingHandCursor)
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if self._press_x is not None and ev.button() == Qt.LeftButton:
            moved = self._drag_moved
            self._press_x = None
            self._drag_moved = False
            self.setCursor(Qt.PointingHandCursor)
            if not moved and self.analysis is not None:
                x = ev.position().x()
                frac = x / max(1.0, float(self.width()))
                t = self.view_start + frac * self._span()
                if 0.0 <= t <= self.duration:
                    self.follow = True
                    self.seekRequested.emit(float(t))
        elif ev.button() == Qt.RightButton and self._pan_x is not None:
            moved = self._pan_moved
            px = self._pan_x
            self._pan_x = None
            self._pan_moved = False
            self.setCursor(Qt.PointingHandCursor)
            if not moved and self.analysis is not None:
                frac = px / max(1.0, float(self.width()))
                t = self.view_start + frac * self._span()
                if 0.0 <= t <= self.duration:
                    self.follow = True
                    self.seekRequested.emit(float(t))
            ev.accept()
            return
        super().mouseReleaseEvent(ev)

    def wheelEvent(self, ev):
        if self.analysis is None or self.duration <= 0:
            return
        delta = ev.angleDelta().y() or ev.angleDelta().x()
        if delta == 0:
            return
        if ev.modifiers() & Qt.ControlModifier:
            frac = ev.position().x() / max(1.0, float(self.width()))
            frac = min(max(frac, 0.0), 1.0)
            self.set_zoom(self.zoom * (1.25 ** (delta / 120.0)), frac)
        elif self.zoom > 1.0001:
            self.follow = False
            self.view_start = self._clamp_view(self.view_start - (delta / 120.0) * self._span() * 0.12)
            self.invalidate()
        ev.accept()
