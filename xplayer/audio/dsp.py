"""DSP en tiempo real para el panel estilo MiniMeters (osciloscopio, espectro,
espectrograma y estereometro), sincronizado con la posicion de reproduccion."""
import numpy as np

SR = 44100


def make_colormap(stops, n=256):
    stops = np.asarray(stops, dtype=np.float32)
    xs = np.linspace(0.0, 1.0, n)
    out = np.empty((n, 3), np.uint8)
    for c in range(3):
        out[:, c] = np.clip(np.interp(xs, stops[:, 0], stops[:, c + 1]), 0, 255).astype(np.uint8)
    return out


# Mapa tipo "inferno": negro -> violeta -> magenta -> rojo -> naranja -> amarillo
HEAT_STOPS = [
    (0.00, 0, 0, 4), (0.12, 20, 4, 55), (0.28, 74, 10, 105), (0.45, 140, 24, 112),
    (0.58, 205, 44, 100), (0.70, 244, 86, 62), (0.82, 250, 146, 32),
    (0.92, 252, 214, 86), (1.00, 255, 250, 220),
]


def hsv_to_rgb(h, s, v):
    h6 = (h % 1.0) * 6.0
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


class Analyzer:
    def __init__(self, sr=SR):
        self.sr = sr
        self.n_osc = 1024
        self.n_fft = 4096
        self.hop = 512
        self.win = np.hanning(self.n_fft).astype(np.float32)
        self.win_gain = float(self.win.sum()) * 0.5
        self.freqs = np.fft.rfftfreq(self.n_fft, 1.0 / sr)

        # Espectro: 96 barras logaritmicas 25 Hz .. 20 kHz
        self.n_bars = 96
        edges = np.geomspace(25.0, min(20000.0, sr * 0.48), self.n_bars + 1)
        b_idx = np.searchsorted(self.freqs, edges)
        self.bar_slices = []
        for i in range(self.n_bars):
            b0 = int(np.clip(b_idx[i], 0, len(self.freqs) - 1))
            b1 = int(np.clip(max(b_idx[i + 1], b0 + 1), b0 + 1, len(self.freqs)))
            self.bar_slices.append((b0, b1))

        # Espectrograma: 128 filas logaritmicas 30 Hz .. 16 kHz
        self.spec_h = 128
        self.spec_cap = 1400
        row_edges = np.geomspace(30.0, min(16000.0, sr * 0.48), self.spec_h + 1)
        row_of_bin = np.full(len(self.freqs), -1, np.int32)
        for r in range(self.spec_h):
            b0 = int(np.searchsorted(self.freqs, row_edges[r]))
            b1 = max(b0 + 1, int(np.searchsorted(self.freqs, row_edges[r + 1])))
            row_of_bin[b0:min(b1, len(self.freqs))] = r
        valid = row_of_bin >= 0
        self.spec_bin_start = int(np.argmax(valid))
        self.spec_bin_end = int(len(valid) - np.argmax(valid[::-1]))
        self.spec_bin_rows = row_of_bin[valid]
        self.spec_row_counts = np.maximum(
            np.bincount(row_of_bin[valid], minlength=self.spec_h).astype(np.float32), 1.0)
        self.lut = make_colormap(HEAT_STOPS)

        # Estereometro
        self.stereo_size = 256
        self._init_stereo()
        self.reset()

    def _init_stereo(self):
        S = self.stereo_size
        ax = np.linspace(-1.0, 1.0, S, dtype=np.float32)
        X, Y = np.meshgrid(ax, -ax)
        angle = np.arctan2(Y, X)
        hue = (angle / (2.0 * np.pi) + 0.5) % 1.0
        self.st_hue_rgb = (hsv_to_rgb(hue, 0.88, 1.0) * 255.0).astype(np.float32)

    def reset(self):
        self.spec_buf = np.zeros((self.spec_h, self.spec_cap, 3), np.uint8)
        self.spec_next = None
        self.stereo_buf = np.zeros((self.stereo_size, self.stereo_size, 3), np.float32)
        self.spec_disp = np.full(self.n_bars, -90.0, np.float32)
        self.spec_peak = np.full(self.n_bars, -90.0, np.float32)
        self.osc = np.zeros(self.n_osc, np.float32)
        self.last_pos = None
        self._stereo_dirty = True
        self._stereo_rgb = np.zeros((self.stereo_size, self.stereo_size, 3), np.uint8)

    # ------------------------------------------------------------------ update
    def update(self, pcm, pos, advance=True, dt=1.0 / 60.0):
        if pcm is None:
            return
        n = len(pcm)
        if n == 0:
            return
        pos = int(max(0, min(pos, n)))

        jump = (self.last_pos is None) or (pos < self.last_pos - self.hop) or \
               (pos - self.last_pos > 0.35 * self.sr)
        if jump:
            if self.last_pos is not None:
                self.spec_buf[:] = 0
                self.stereo_buf[:] = 0
                self.spec_disp[:] = -90.0
                self.spec_peak[:] = -90.0
                # Rellenar el historial reciente para que el espectrograma no
                # aparezca vacio despues de un salto.
                n_back = min(260, self.spec_cap - 1)
                start = pos - (n_back - 1) * self.hop
                for k in range(n_back):
                    s = start + k * self.hop
                    if s >= 0:
                        self._push_spec_col(pcm, min(s, n))
                self.spec_next = pos + self.hop
            else:
                self.spec_next = pos

        self._update_osc(pcm, pos)
        self._update_spectrum(pcm, pos)

        if advance:
            added = 0
            while self.spec_next is not None and self.spec_next <= pos and added < 16:
                self._push_spec_col(pcm, self.spec_next)
                self.spec_next += self.hop
                added += 1
            if self.spec_next is not None and pos - self.spec_next > self.hop * 30:
                self.spec_next = pos
        if dt > 0:
            self.stereo_buf *= float(0.55 ** (dt * 60.0))
        self._update_stereo(pcm, pos)
        self._stereo_dirty = True
        self.last_pos = pos

    def _update_osc(self, pcm, pos):
        n = len(pcm)
        a = max(0, pos - 2048)
        seg = pcm[a:pos].mean(axis=1).astype(np.float32, copy=False)
        out = np.zeros(self.n_osc, np.float32)
        m = len(seg)
        if m == 0:
            self.osc = out
            return
        if m <= self.n_osc:
            out[self.n_osc - m:] = seg
            self.osc = out
            return
        # Disparo: ultimo cruce ascendente por cero que deja n_osc muestras
        s = seg[:m - self.n_osc]
        if len(s) > 1:
            cross = np.nonzero((s[:-1] < 0.0) & (s[1:] >= 0.0))[0]
            start = int(cross[-1]) + 1 if len(cross) else (m - self.n_osc)
        else:
            start = m - self.n_osc
        out[:] = seg[start:start + self.n_osc]
        self.osc = out

    def _update_spectrum(self, pcm, pos):
        n = len(pcm)
        a = max(0, pos - self.n_fft)
        seg = pcm[a:pos].mean(axis=1).astype(np.float32, copy=False)
        x = np.zeros(self.n_fft, np.float32)
        if len(seg):
            x[self.n_fft - len(seg):] = seg
        spec = np.abs(np.fft.rfft(x * self.win)) / self.win_gain
        cur = np.empty(self.n_bars, np.float32)
        for i, (b0, b1) in enumerate(self.bar_slices):
            p = spec[b0:b1]
            cur[i] = 20.0 * np.log10(np.sqrt(np.mean(p * p)) + 1e-9)
        self.spec_disp = np.maximum(cur, self.spec_disp - 2.5)
        self.spec_peak = np.maximum(self.spec_disp, self.spec_peak - 1.2)

    def _push_spec_col(self, pcm, s):
        n = len(pcm)
        a = max(0, s - self.n_fft)
        b = min(n, s)
        if b <= a:
            return
        x = np.zeros(self.n_fft, np.float32)
        seg = pcm[a:b].mean(axis=1).astype(np.float32, copy=False)
        x[self.n_fft - len(seg):] = seg
        spec = np.abs(np.fft.rfft(x * self.win)) / self.win_gain
        sub = spec[self.spec_bin_start:self.spec_bin_end]
        rows = np.bincount(self.spec_bin_rows, weights=sub, minlength=self.spec_h) / self.spec_row_counts
        db = 20.0 * np.log10(rows + 1e-9)
        v = np.clip((db + 80.0) / 75.0, 0.0, 1.0) ** 0.85
        idx = (v * 255.0).astype(np.uint8)
        col = self.lut[idx]
        self.spec_buf[:, :-1] = self.spec_buf[:, 1:]
        self.spec_buf[:, -1] = col

    def _update_stereo(self, pcm, pos):
        S = self.stereo_size
        a = max(0, pos - 2048)
        seg = pcm[a:pos]
        if len(seg) == 0:
            return
        L = seg[:, 0]
        R = seg[:, 1]
        mid = (L + R) * 0.70710678
        side = (L - R) * 0.70710678
        scale = 0.80
        # Color por banda dominante (graves rojos, medios verdes, agudos azules).
        mono = (L + R) * 0.5
        try:
            w = np.hanning(len(mono)).astype(np.float32)
            spec = np.abs(np.fft.rfft(mono * w))
            freqs = np.fft.rfftfreq(len(mono), 1.0 / self.sr)
            e_lo = spec[freqs < 220.0].sum() if np.any(freqs < 220.0) else 0.0
            e_mi = spec[(freqs >= 220.0) & (freqs < 2200.0)].sum()
            e_hi = spec[freqs >= 2200.0].sum()
            e = np.array([e_lo, e_mi, e_hi], np.float64)
            band = int(np.argmax(e))
        except Exception:
            band = 1
        col = np.array([[255, 55, 45], [55, 235, 95], [70, 135, 255]], np.float32)[band]
        # Eje vertical = mono (mid), eje horizontal = estereo (side).
        px = ((side * scale + 1.0) * 0.5) * (S - 1)
        py = ((1.0 - mid * scale) * 0.5) * (S - 1)
        xi = np.rint(px).astype(np.int32)
        yi = np.rint(py).astype(np.int32)
        m = (xi >= 0) & (xi < S) & (yi >= 0) & (yi < S)
        if np.any(m):
            np.add.at(self.stereo_buf, (yi[m], xi[m]), col * 0.10)

    # ------------------------------------------------------------------ vistas
    def spectrogram_rgb(self, width):
        width = int(max(1, min(self.spec_cap, width)))
        return np.ascontiguousarray(self.spec_buf[:, -width:])

    def stereo_rgb(self):
        if self._stereo_dirty:
            v = np.clip(self.stereo_buf, 0.0, 1.0)
            v = np.power(v, 0.75)
            img = np.clip(v * 255.0, 0, 255).astype(np.uint8)
            self._stereo_rgb = np.ascontiguousarray(img)
            self._stereo_dirty = False
        return self._stereo_rgb
