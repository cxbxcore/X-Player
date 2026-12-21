"""Genera xplayer.ico a partir del icono (region izquierda de xplayerlogox.png)."""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = Image.open(os.path.join(ROOT, "xplayerlogox.png")).convert("RGBA")
crop = src.crop((88, 232, 88 + 527, 232 + 526))
w, h = crop.size
side = max(w, h)
sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
sq.paste(crop, ((side - w) // 2, (side - h) // 2))
sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)]
sq.save(os.path.join(ROOT, "xplayer.ico"), format="ICO", sizes=sizes)
print("OK xplayer.ico", os.path.getsize(os.path.join(ROOT, "xplayer.ico")))
