"""Analisis de pista: picos multirresolucion, color por bandas, BPM/beats y KEY Camelot."""
import hashlib
import json
import os

import numpy as np

ANALYSIS_VERSION = 5
PEAK_BLOCK = 16
BAND_HOP = 1024
# Waveform Serato DJ Pro 2: 8 bandas de frecuencia por columna, salto corto
# (5.8 ms a 44.1 kHz) para que el color sea tan detallado como el pico.
BAND8_HOP = 256
BAND8_NFFT = 2048
BAND8_GAIN = 4.0
BAND8_EDGES = [20.0, 80.0, 160.0, 320.0, 640.0, 1280.0, 2560.0, 5120.0, 16000.0]
SR_DEFAULT = 44100

CAMELOT_MAJOR = ["8B", "3B", "10B", "5B", "12B", "7B", "2B", "9B", "4B", "11B", "6B", "1B"]
CAMELOT_MINOR = ["5A", "12A", "7A", "2A", "9A", "4A", "11A", "6A", "1A", "8A", "3A", "10A"]
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def camelot_to_name(code):
    if not code:
        return ""
    try:
        letter = code[-1].upper()
        if letter == "B":
            return NOTE_NAMES[CAMELOT_MAJOR.index(code)]
        return NOTE_NAMES[CAMELOT_MINOR.index(code)] + "m"
    except Exception:
        return ""


def default_cache_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache")
    return os.path.join(base, "X-Player", "cache")


class AnalysisResult:
    def __init__(self, path, sr, duration):
        self.path = path
        self.sr = sr
        self.duration = float(duration)
        self.levels = []                 # lista de arrays (n, 4) float32: loL, hiL, loR, hiR
        self.bands = np.zeros((1, 3), np.float32)   # pesos low/mid/high por bloque de 1024
        self.bands8 = np.zeros((1, 8), np.uint8)    # 8 bandas (grave->agudo) por bloque de 256
        self.bpm = None
        self.beat_origin = 0.0
        self.beat_period = None
        self.beats = np.empty(0, np.float32)
        self.key = None
        self.key_name = ""

    def set_tempo(self, bpm, origin, period):
        self.bpm = float(bpm)
        self.beat_origin = float(origin)
        self.beat_period = float(period)
        self._rebuild_beats()

    def _rebuild_beats(self):
        if not self.beat_period or self.beat_period <= 0:
            self.beats = np.empty(0, np.float32)
            return
        k_max = int(max(0.0, self.duration - self.beat_origin) / self.beat_period) + 1
        k = np.arange(0, k_max + 1, dtype=np.float64)
        b = self.beat_origin + k * self.beat_period
        self.beats = b[(b >= 0) & (b <= self.duration + 1e-6)].astype(np.float32)

    def toggle_bpm(self):
        if not self.bpm or not self.beat_period:
            return
        if self.bpm <= 102:
            self.bpm *= 2
            self.beat_period /= 2
        else:
            self.bpm /= 2
            self.beat_period *= 2
        self.beat_origin = self.beat_origin % self.beat_period if self.beat_period else 0.0
        self._rebuild_beats()

    def set_bpm(self, bpm):
        bpm = float(bpm)
        if bpm <= 0:
            return
        self.bpm = bpm
        self.beat_period = 60.0 / bpm
        self.beat_origin = self.beat_origin % self.beat_period if self.beat_period else 0.0
        self._rebuild_beats()

    def bpm_display(self):
        if not self.bpm:
            return "--"
        r = round(self.bpm)
        return str(int(r)) if abs(self.bpm - r) < 0.2 else f"{self.bpm:.1f}"


# --------------------------------------------------------------------------- picos
def compute_peaks_bands(pcm, sr):
    n = len(pcm)
    if n == 0:
        return [np.zeros((1, 4), np.float32)], np.zeros((1, 3), np.float32)

    nb = (n + PEAK_BLOCK - 1) // PEAK_BLOCK
    pad = nb * PEAK_BLOCK - n
    p = np.pad(pcm, ((0, pad), (0, 0))) if pad else pcm
    blocks = p.reshape(nb, PEAK_BLOCK, 2)
    lo = blocks.min(axis=1)
    hi = blocks.max(axis=1)
    L0 = np.empty((nb, 4), np.float32)
    L0[:, 0] = lo[:, 0]
    L0[:, 1] = hi[:, 0]
    L0[:, 2] = lo[:, 1]
    L0[:, 3] = hi[:, 1]
    levels = [L0]
    while len(levels[-1]) > 32:
        a = levels[-1]
        m = (len(a) // 2) * 2
        pr = a[:m].reshape(-1, 2, 4)
        nx = np.empty((m // 2, 4), np.float32)
        nx[:, 0] = pr[:, :, 0].min(axis=1)
        nx[:, 1] = pr[:, :, 1].max(axis=1)
        nx[:, 2] = pr[:, :, 2].min(axis=1)
        nx[:, 3] = pr[:, :, 3].max(axis=1)
        levels.append(nx)

    nh = max(1, n // BAND_HOP)
    win = np.hanning(BAND_HOP).astype(np.float32)
    freqs = np.fft.rfftfreq(BAND_HOP, 1.0 / sr)
    m_lo = freqs < 220.0
    m_hi = freqs >= 2200.0
    m_mid = ~(m_lo | m_hi)
    bands = np.zeros((nh, 3), np.float32)
    chunk = 1024
    for start in range(0, nh, chunk):
        end = min(start + chunk, nh)
        seg = pcm[start * BAND_HOP:end * BAND_HOP]
        need = (end - start) * BAND_HOP
        if len(seg) < need:
            seg = np.pad(seg, ((0, need - len(seg)), (0, 0)))
        seg = seg.reshape(end - start, BAND_HOP, 2) * win[None, :, None]
        pw = np.abs(np.fft.rfft(seg, axis=1)) ** 2
        pw = pw.sum(axis=2)
        e = np.stack([pw[:, m_lo].sum(axis=1), pw[:, m_mid].sum(axis=1),
                      pw[:, m_hi].sum(axis=1)], axis=1).astype(np.float64)
        w = np.sqrt(np.maximum(e, 0.0))
        tot = w.sum(axis=1, keepdims=True)
        w = np.where(tot > 1e-12, w / np.maximum(tot, 1e-12), np.array([[0.34, 0.33, 0.33]]))
        bands[start:end] = w.astype(np.float32)
    return levels, bands


def compute_bands8(pcm, sr):
    """8 bandas de frecuencia (grave -> agudo) por bloque de BAND8_HOP muestras.

    Modelo de Serato DJ Pro 2: banda = amplitud RMS de la banda en 0..255.
    """
    n = len(pcm)
    if n == 0:
        return np.zeros((1, 8), np.uint8)
    mono = pcm.mean(axis=1).astype(np.float32) if pcm.ndim > 1 else pcm.astype(np.float32)
    if n < BAND8_NFFT:
        mono = np.pad(mono, (0, BAND8_NFFT - n))
        n = len(mono)
    nf = 1 + (n - BAND8_NFFT) // BAND8_HOP
    win = np.hanning(BAND8_NFFT).astype(np.float32)
    freqs = np.fft.rfftfreq(BAND8_NFFT, 1.0 / sr)
    nbins = len(freqs)
    masks = np.zeros((nbins, 8), np.float32)
    edges = BAND8_EDGES
    prev = 0
    for b in range(8):
        lo = int(np.searchsorted(freqs, edges[b]))
        hi = int(np.searchsorted(freqs, edges[b + 1])) if b < 7 else nbins
        lo = max(lo, prev)
        hi = max(hi, lo + 1)
        hi = min(hi, nbins)
        if lo >= nbins:
            lo = nbins - 1
            hi = nbins
        masks[lo:hi, b] = 1.0
        prev = hi
    norm = 2.0 / (BAND8_NFFT * float(np.sum(win.astype(np.float64) ** 2)))
    view = np.lib.stride_tricks.sliding_window_view(mono, BAND8_NFFT)[::BAND8_HOP][:nf]
    out = np.empty((nf, 8), np.float32)
    chunk = 512
    for start in range(0, nf, chunk):
        end = min(start + chunk, nf)
        seg = view[start:end] * win[None, :]
        X = np.fft.rfft(seg, axis=1)
        P = (X.real ** 2 + X.imag ** 2) * norm
        bp = P @ masks
        amp = np.sqrt(np.maximum(bp, 0.0) * 2.0) * BAND8_GAIN
        out[start:end] = amp
    out = np.clip(out, 0.0, 1.0)
    return np.rint(out * 255.0).astype(np.uint8)


# --------------------------------------------------------------------------- BPM
def detect_tempo(mono, sr, hop=512, nfft=2048):
    n = len(mono)
    if n < sr * 2 or n < nfft * 4:
        return None, 0.0, None
    n_frames = 1 + (n - nfft) // hop
    win = np.hanning(nfft).astype(np.float32)
    flux = np.zeros(n_frames, np.float32)
    chunk = 512
    prev = None
    for start in range(0, n_frames, chunk):
        cnt = min(chunk, n_frames - start)
        base = start * hop
        idx = base + np.arange(cnt)[:, None] * hop + np.arange(nfft)[None, :]
        mag = np.abs(np.fft.rfft(mono[idx] * win[None, :], axis=1))
        if prev is not None:
            d = np.maximum(mag - prev[None, :], 0).sum(axis=1)
        else:
            d = np.zeros(cnt, np.float32)
            if cnt > 1:
                d[1:] = np.maximum(mag[1:] - mag[:-1], 0).sum(axis=1)
        flux[start:start + cnt] = d
        prev = mag[-1]

    fps = sr / hop
    w = max(3, int(round(fps * 0.5)) | 1)
    local = np.convolve(flux, np.ones(w, np.float32) / w, mode="same")
    env = np.maximum(flux - local, 0).astype(np.float64)
    if env.max() <= 0:
        return None, 0.0, None
    env = env / (env.std() + 1e-9)

    e = env - env.mean()
    nfft2 = 1 << int(np.ceil(np.log2(2 * n_frames)))
    F = np.fft.rfft(e, nfft2)
    ac = np.fft.irfft(F * np.conj(F), nfft2)[:n_frames]
    if ac[0] <= 0:
        return None, 0.0, None
    ac = ac / ac[0]

    lmin = max(2, int(np.floor(fps * 60.0 / 200.0)))
    lmax = min(n_frames - 2, int(np.ceil(fps * 60.0 / 58.0)))
    if lmax <= lmin + 2:
        return None, 0.0, None
    lags = np.arange(lmin, lmax + 1)
    bpms = 60.0 * fps / lags
    prior = np.exp(-0.5 * (np.log2(bpms / 120.0) / 0.9) ** 2)
    score = ac[lags] * prior
    L = int(lags[int(np.argmax(score))])
    a, b, c = ac[L - 1], ac[L], ac[L + 1]
    den = a - 2 * b + c
    delta = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
    Lf = L + float(np.clip(delta, -0.5, 0.5))
    bpm = 60.0 * fps / Lf

    k = np.arange(int(np.ceil(n_frames / Lf)) + 1)

    def phase_score(phi):
        idx = np.rint(phi + k * Lf).astype(int)
        idx = idx[(idx >= 0) & (idx < n_frames)]
        return env[idx].sum()

    phis = np.linspace(0, Lf, 96, endpoint=False)
    phi0 = phis[int(np.argmax([phase_score(p) for p in phis]))]
    fine = np.linspace(phi0 - Lf / 32.0, phi0 + Lf / 32.0, 65)
    phi = float(fine[int(np.argmax([phase_score(p) for p in fine]))]) % Lf
    period = 60.0 / bpm
    origin = ((phi * hop + nfft * 0.5) / sr) % period
    return float(bpm), float(origin), float(period)


# --------------------------------------------------------------------------- KEY
def detect_key(mono, sr, nfft=8192):
    n = len(mono)
    if n < nfft:
        mono = np.pad(mono, (0, nfft - n))
        n = len(mono)
    hop = nfft // 2
    n_frames = 1 + (n - nfft) // hop
    win = np.hanning(nfft).astype(np.float32)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    mask = (freqs >= 60.0) & (freqs <= 2000.0)
    pc = np.round(69 + 12 * np.log2(freqs[mask] / 440.0)).astype(int) % 12
    chroma = np.zeros(12, np.float64)
    chunk = 128
    for start in range(0, n_frames, chunk):
        cnt = min(chunk, n_frames - start)
        idx = start * hop + np.arange(cnt)[:, None] * hop + np.arange(nfft)[None, :]
        mag = np.abs(np.fft.rfft(mono[idx] * win[None, :], axis=1))[:, mask]
        chroma += np.bincount(pc, weights=mag.sum(axis=0), minlength=12)
    if chroma.sum() <= 0 or not np.isfinite(chroma).all():
        return None
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best = (-2.0, None)
    for tonic in range(12):
        for mode, prof in (("B", major), ("A", minor)):
            r = np.corrcoef(chroma, np.roll(prof, tonic))[0, 1]
            if np.isfinite(r) and r > best[0]:
                best = (float(r), (tonic, mode))
    if best[1] is None:
        return None
    tonic, mode = best[1]
    return (CAMELOT_MAJOR if mode == "B" else CAMELOT_MINOR)[tonic]


# --------------------------------------------------------------------------- global
def compute_analysis(path, pcm, sr, on_peaks=None, on_music=None):
    res = AnalysisResult(path, sr, len(pcm) / float(sr))
    res.levels, res.bands = compute_peaks_bands(pcm, sr)
    res.bands8 = compute_bands8(pcm, sr)
    if on_peaks:
        on_peaks(res)
    mono = np.ascontiguousarray(pcm.mean(axis=1), dtype=np.float32)
    try:
        bpm, origin, period = detect_tempo(mono, sr)
    except Exception:
        bpm, origin, period = None, 0.0, None
    if bpm:
        res.set_tempo(bpm, origin, period)
    try:
        key = detect_key(mono, sr)
    except Exception:
        key = None
    if key:
        res.key = key
        res.key_name = camelot_to_name(key)
    if on_music:
        on_music(res)
    return res


def cache_key(path, sr):
    st = os.stat(path)
    raw = f"{os.path.abspath(path)}|{st.st_size}|{st.st_mtime_ns}|{sr}|v{ANALYSIS_VERSION}"
    return hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()[:20]


def load_cache(path, cache_dir, sr=SR_DEFAULT):
    try:
        fp = os.path.join(cache_dir, cache_key(path, sr) + ".npz")
        if not os.path.exists(fp):
            return None
        z = np.load(fp, allow_pickle=False)
        meta = json.loads(str(z["meta"][()]))
        if meta.get("version") != ANALYSIS_VERSION:
            return None
        res = AnalysisResult(path, sr, meta["duration"])
        res.levels = [z[f"L{i}"].astype(np.float32) for i in range(int(meta["n_levels"]))]
        res.bands = z["bands"].astype(np.float32)
        if "bands8" in z.files:
            res.bands8 = z["bands8"].astype(np.uint8)
        if meta.get("bpm"):
            res.set_tempo(meta["bpm"], meta["beat_origin"], meta["beat_period"])
        res.key = meta.get("key")
        res.key_name = camelot_to_name(res.key) if res.key else ""
        return res
    except Exception:
        return None


def save_cache(res, cache_dir, sr=SR_DEFAULT):
    try:
        os.makedirs(cache_dir, exist_ok=True)
        fp = os.path.join(cache_dir, cache_key(res.path, sr) + ".npz")
        meta = {
            "version": ANALYSIS_VERSION, "duration": res.duration,
            "n_levels": len(res.levels), "bpm": res.bpm,
            "beat_origin": res.beat_origin, "beat_period": res.beat_period,
            "key": res.key,
        }
        arrays = {f"L{i}": lv.astype(np.float16) for i, lv in enumerate(res.levels)}
        arrays["bands"] = res.bands.astype(np.float16)
        arrays["bands8"] = res.bands8.astype(np.uint8)
        arrays["meta"] = np.array(json.dumps(meta))
        tmp = os.path.join(cache_dir, f"tmp_{os.getpid()}_{cache_key(res.path, sr)}.npz")
        np.savez(tmp, **arrays)
        os.replace(tmp, fp)
    except Exception:
        pass


def analyze_file(path, pcm, sr=SR_DEFAULT, cache_dir=None, on_peaks=None, on_music=None):
    if cache_dir:
        cached = load_cache(path, cache_dir, sr)
        if cached is not None:
            if on_peaks:
                on_peaks(cached)
            if on_music:
                on_music(cached)
            return cached
    res = compute_analysis(path, pcm, sr, on_peaks=on_peaks, on_music=on_music)
    if cache_dir:
        save_cache(res, cache_dir, sr)
    return res
