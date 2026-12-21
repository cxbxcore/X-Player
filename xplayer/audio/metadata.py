"""Lectura de etiquetas y portada incrustada con mutagen."""
import base64
import os

from mutagen import File as MFile
from mutagen.apev2 import APEv2
from mutagen.asf import ASF
from mutagen.flac import Picture
from mutagen.id3 import ID3
from mutagen.mp4 import MP4


def _first_apic(tags):
    try:
        pics = tags.getall("APIC")
    except Exception:
        pics = []
    if not pics:
        return None
    pics.sort(key=lambda p: 0 if getattr(p, "type", 0) == 3 else 1)
    for p in pics:
        data = getattr(p, "data", None)
        if data:
            return bytes(data)
    return None


def _asf_picture(raw):
    """WM/Picture: BYTE type, DWORD len, MIME UTF-16LE\\0, desc UTF-16LE\\0, datos."""
    try:
        b = bytes(raw)
        if len(b) < 8:
            return None
        pos = 5
        # MIME
        end = pos
        while end + 1 < len(b) and not (b[end] == 0 and b[end + 1] == 0):
            end += 2
        pos = end + 2
        # Descripcion
        end = pos
        while end + 1 < len(b) and not (b[end] == 0 and b[end + 1] == 0):
            end += 2
        pos = end + 2
        data = b[pos:]
        return data if len(data) > 64 else None
    except Exception:
        return None


def read_metadata(path):
    meta = {"title": None, "artist": None, "album": None, "cover": None}
    f = None
    try:
        f = MFile(path)
    except Exception:
        f = None

    if f is not None:
        try:
            tags = f.tags
            # Texto
            if isinstance(f, MP4):
                t = f.tags or {}
                meta["title"] = (t.get("\xa9nam") or [None])[0]
                meta["artist"] = (t.get("\xa9ART") or [None])[0]
                meta["album"] = (t.get("\xa9alb") or [None])[0]
                covr = t.get("covr")
                if covr:
                    meta["cover"] = bytes(covr[0])
            elif hasattr(f, "pictures"):  # FLAC
                pics = f.pictures
                if pics:
                    meta["cover"] = bytes(pics[0].data)
                meta["title"] = _first_value(f, "title")
                meta["artist"] = _first_value(f, "artist")
                meta["album"] = _first_value(f, "album")
            elif isinstance(tags, ID3):
                meta["title"] = str(tags["TIT2"]) if "TIT2" in tags else None
                meta["artist"] = str(tags["TPE1"]) if "TPE1" in tags else None
                meta["album"] = str(tags["TALB"]) if "TALB" in tags else None
                meta["cover"] = _first_apic(tags)
            elif isinstance(tags, ASF):
                meta["title"] = _asf_text(tags, "Title")
                meta["artist"] = _asf_text(tags, "Author")
                meta["album"] = _asf_text(tags, "WM/AlbumTitle")
                pics = tags.get("WM/Picture") or []
                if pics:
                    meta["cover"] = _asf_picture(getattr(pics[0], "value", pics[0]))
            elif tags is not None and "metadata_block_picture" in tags:
                # Ogg Vorbis / Opus
                raw = tags.get("metadata_block_picture") or []
                for item in raw:
                    try:
                        pic = Picture(base64.b64decode(item))
                        if pic.data:
                            meta["cover"] = bytes(pic.data)
                            break
                    except Exception:
                        continue
                meta["title"] = _first_value(f, "title")
                meta["artist"] = _first_value(f, "artist")
                meta["album"] = _first_value(f, "album")
            elif isinstance(tags, APEv2):
                meta["title"] = _first_value(tags, "Title")
                meta["artist"] = _first_value(tags, "Artist")
                meta["album"] = _first_value(tags, "Album")
                raw = tags.get("Cover Art (Front)") or tags.get("Cover Art (Back)")
                if raw is not None:
                    b = bytes(raw.value) if hasattr(raw, "value") else bytes(raw)
                    idx = b.find(b"\x00")
                    meta["cover"] = b[idx + 1:] if idx >= 0 else b
            elif tags is not None:
                meta["title"] = _first_value(f, "title")
                meta["artist"] = _first_value(f, "artist")
                meta["album"] = _first_value(f, "album")
        except Exception:
            pass

        # Ultimo recurso para portada: si el objeto tiene 'pictures' o tags con APIC
        if not meta["cover"] and f is not None:
            try:
                t = f.tags
                if isinstance(t, ID3):
                    meta["cover"] = _first_apic(t)
            except Exception:
                pass

    stem = os.path.splitext(os.path.basename(path))[0]
    if not meta["title"]:
        meta["title"] = stem
    if not meta["artist"]:
        meta["artist"] = "Desconocido"
    return meta


def _first_value(obj, key):
    try:
        v = obj.get(key) if hasattr(obj, "get") else None
        if v is None:
            tags = getattr(obj, "tags", None)
            if tags is not None and hasattr(tags, "get"):
                v = tags.get(key)
        if v is None:
            return None
        if isinstance(v, (list, tuple)):
            v = v[0] if v else None
        if v is None:
            return None
        return str(v).strip() or None
    except Exception:
        return None


def _asf_text(tags, key):
    vals = tags.get(key)
    if not vals:
        return None
    try:
        return str(vals[0]).strip() or None
    except Exception:
        return None
