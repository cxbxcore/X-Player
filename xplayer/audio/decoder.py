"""Decodificacion de audio con FFmpeg (PyAV) a PCM float32 estereo 44.1 kHz."""
import av
import numpy as np

TARGET_SR = 44100

AUDIO_EXTS = {
    ".mp3", ".wav", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".m4b", ".aac",
    ".wma", ".aiff", ".aif", ".ape", ".wv", ".mpc", ".mka", ".ac3", ".dts",
    ".dsf", ".tak", ".tta", ".ofr", ".spx", ".amr", ".caf", ".au",
    ".mp4", ".m4v", ".mov", ".mkv", ".avi", ".webm", ".flv", ".wmv",
}


class DecodeError(Exception):
    pass


def is_audio_file(path):
    return any(path.lower().endswith(ext) for ext in AUDIO_EXTS)


def decode_file(path, sr=TARGET_SR):
    """Devuelve un array (n, 2) float32 en [-1, 1] a `sr` Hz."""
    try:
        container = av.open(path)
    except Exception as exc:
        raise DecodeError(str(exc)) from exc

    with container:
        stream = next((s for s in container.streams if s.type == "audio"), None)
        if stream is None:
            raise DecodeError("El archivo no tiene pista de audio.")
        try:
            stream.thread_type = "AUTO"
        except Exception:
            pass
        resampler = av.AudioResampler(format="fltp", layout="stereo", rate=sr)
        parts = []
        try:
            for frame in container.decode(stream):
                for out in (resampler.resample(frame) or []):
                    parts.append(out.to_ndarray().astype(np.float32, copy=False))
            for out in (resampler.resample(None) or []):
                parts.append(out.to_ndarray().astype(np.float32, copy=False))
        except Exception as exc:
            if not parts:
                raise DecodeError(str(exc)) from exc
        if not parts:
            raise DecodeError("No se pudo decodificar el audio.")

    data = np.concatenate(parts, axis=1).T  # (n, 2)
    np.nan_to_num(data, copy=False)
    np.clip(data, -1.0, 1.0, out=data)
    return np.ascontiguousarray(data, dtype=np.float32)
