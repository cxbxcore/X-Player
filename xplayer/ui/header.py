"""Cabecera: portada mini, titulo, artista, KEY en color, BPM y tiempo.

- Clic izquierdo sobre la KEY: alterna entre KEY CAMELOT (8B) y KEY CLASICA (C).
- Clic derecho sobre la KEY: menu para corregir la KEY a mano."""
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import (QAction, QColor, QFont, QFontMetrics, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import QInputDialog, QMenu, QWidget

from ..audio.analysis import camelot_to_name
from ..theme import camelot_color, paint_skull, icon_pixmap


def _all_keys():
    out = []
    for n in range(1, 13):
        out.append(f"{n}A")
        out.append(f"{n}B")
    return out


class HeaderBar(QWidget):
    keyChanged = Signal(str)
    bpmChanged = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(56)
        self.setMaximumHeight(72)
        self.setMouseTracking(True)
        self.title = "X-PLAYER"
        self.artist = ""
        self.cover = None
        self.key_code = None
        self.key_name = ""
        self.key_mode = "camelot"   # "camelot" o "classic"
        self.bpm_text = "--"
        self.time_text = "0:00 / 0:00"

    def set_track(self, title, artist, cover):
        self.title = title or "X-PLAYER"
        self.artist = artist or ""
        self.cover = cover
        self.update()

    def set_analysis(self, key_code, key_name, bpm_text):
        self.key_code = key_code
        self.key_name = key_name or (camelot_to_name(key_code) if key_code else "")
        self.bpm_text = bpm_text or "--"
        self.update()

    def set_key(self, key_code):
        self.key_code = key_code
        self.key_name = camelot_to_name(key_code) if key_code else ""
        self.update()

    def set_time_text(self, text):
        if text != self.time_text:
            self.time_text = text
            self.update()

    # ------------------------------------------------------------------ layout responsivo
    def _cover_size(self, w, h):
        cv = int(min(h - 12, max(36, min(84, w * 0.10))))
        return max(36, cv)

    def _cover_rect(self, w, h):
        cv = self._cover_size(w, h)
        return QRectF(12, max(6, (h - cv) / 2.0), cv, cv)

    def _right_reserve(self, w):
        return max(180, min(320, int(w * 0.28)))

    def _key_rect(self):
        w = float(self.width())
        h = float(self.height())
        rr = self._right_reserve(w)
        br_h = max(32, h - 12)
        br_y = max(6, (h - br_h) / 2.0)
        bpm_w = max(70, int(rr * 0.36))
        key_w = max(110, rr - bpm_w - 8)
        bpm_x = w - 12 - bpm_w
        key_x = bpm_x - 8 - key_w
        return QRectF(key_x, br_y, key_w, br_h)

    def _bpm_rect(self):
        w = float(self.width())
        h = float(self.height())
        rr = self._right_reserve(w)
        br_h = max(32, h - 12)
        br_y = max(6, (h - br_h) / 2.0)
        bpm_w = max(70, int(rr * 0.36))
        bpm_x = w - 12 - bpm_w
        return QRectF(bpm_x, br_y, bpm_w, br_h)

    def _key_display(self):
        """Devuelve (texto grande, texto pequeno) segun el modo activo."""
        if not self.key_code:
            return "--", "TONO"
        if self.key_mode == "camelot":
            return self.key_code, self.key_name or "KEY"
        return self.key_name or camelot_to_name(self.key_code), self.key_code

    def toggle_key_mode(self):
        self.key_mode = "classic" if self.key_mode == "camelot" else "camelot"
        self.update()

    def mouseMoveEvent(self, ev):
        if self._key_rect().contains(ev.position()) or self._bpm_rect().contains(ev.position()):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(ev)

    def mousePressEvent(self, ev):
        if self._key_rect().contains(ev.position()):
            if ev.button() == Qt.MouseButton.LeftButton:
                self.toggle_key_mode()
                ev.accept()
                return
            if ev.button() == Qt.MouseButton.RightButton:
                self._open_key_menu(ev.globalPosition().toPoint())
                ev.accept()
                return
        if self._bpm_rect().contains(ev.position()):
            if ev.button() == Qt.MouseButton.LeftButton:
                # Alternar x2 / /2 como la tecla B.
                self.bpmChanged.emit(None)
                ev.accept()
                return
            if ev.button() == Qt.MouseButton.RightButton:
                self._open_bpm_menu(ev.globalPosition().toPoint())
                ev.accept()
                return
        super().mousePressEvent(ev)

    def _open_key_menu(self, global_pos):
        menu = QMenu(self)
        title = QAction("CORREGIR KEY", menu)
        title.setEnabled(False)
        menu.addAction(title)
        menu.addSeparator()
        for code in _all_keys():
            name = camelot_to_name(code)
            act = QAction(f"{code}   ·   {name}", menu)
            act.setCheckable(True)
            act.setChecked(code == self.key_code)
            act.triggered.connect(lambda checked=False, c=code: self._choose_key(c))
            menu.addAction(act)
        menu.exec(global_pos)

    def _choose_key(self, code):
        self.set_key(code)
        self.keyChanged.emit(code)

    # ------------------------------------------------------------------ BPM
    def _open_bpm_menu(self, global_pos):
        menu = QMenu(self)
        title = QAction("MODIFICAR BPM", menu)
        title.setEnabled(False)
        menu.addAction(title)
        menu.addSeparator()
        act2 = QAction("×2 (doble)", menu)
        act2.triggered.connect(lambda: self.bpmChanged.emit("x2"))
        menu.addAction(act2)
        actd = QAction("÷2 (mitad)", menu)
        actd.triggered.connect(lambda: self.bpmChanged.emit("div2"))
        menu.addAction(actd)
        menu.addSeparator()
        acte = QAction("Editar BPM…", menu)
        acte.triggered.connect(self._edit_bpm)
        menu.addAction(acte)
        menu.exec(global_pos)

    def _edit_bpm(self):
        try:
            cur = float(self.bpm_text)
        except Exception:
            cur = 120.0
        val, ok = QInputDialog.getDouble(
            self, "Editar BPM", "BPM de la pista:", cur, 1.0, 400.0, 1)
        if ok:
            self.bpmChanged.emit(float(val))

    # ------------------------------------------------------------------ paint
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor("#050508"))
        p.setPen(QPen(QColor("#17171f"), 1))
        p.drawLine(0, int(h) - 1, int(w), int(h) - 1)

        # Portada mini
        tr = self._cover_rect(w, h)
        cv = tr.width()
        path = QPainterPath()
        path.addRoundedRect(tr, 7, 7)
        p.save()
        p.setClipPath(path)
        p.fillRect(tr, QColor("#000000"))
        if self.cover is not None and not self.cover.isNull():
            pm = self.cover.scaled(int(tr.width()), int(tr.height()),
                                   Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                   Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(QPointF(tr.center().x() - pm.width() / 2.0,
                                 tr.center().y() - pm.height() / 2.0), pm)
        else:
            ipm = icon_pixmap(int(tr.width()))
            if ipm is not None and not ipm.isNull():
                p.drawPixmap(QPointF(tr.left(), tr.top()),
                             ipm.scaled(int(tr.width()), int(tr.height()),
                                        Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation))
            else:
                paint_skull(p, tr.center().x(), tr.center().y(), 58)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#20202c"), 1))
        p.drawPath(path)

        # Titulo y artista
        tx = tr.right() + 12.0
        rr = self._right_reserve(w)
        tw = max(40.0, w - tx - rr - 10.0)
        scale = max(0.6, h / 64.0)
        f = QFont(self.font())
        f.setPixelSize(int(round(25 * scale)))
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        fm = QFontMetrics(f)
        p.setPen(QColor("#f4f4fa"))
        p.drawText(QRectF(tx, max(4, h * 0.18), tw, max(16, h * 0.42)),
                   int(Qt.AlignLeft | Qt.AlignVCenter),
                   fm.elidedText(self.title, Qt.TextElideMode.ElideRight, int(tw)))
        f2 = QFont(self.font())
        f2.setPixelSize(int(round(14 * scale)))
        p.setFont(f2)
        fm2 = QFontMetrics(f2)
        p.setPen(QColor("#9d9db2"))
        p.drawText(QRectF(tx, max(18, h * 0.52), tw, max(14, h * 0.34)),
                   int(Qt.AlignLeft | Qt.AlignVCenter),
                   fm2.elidedText(self.artist, Qt.TextElideMode.ElideRight, int(tw)))

        # KEY en color (Camelot o clasica) y BPM
        big, small = self._key_display()
        kr = self._key_rect()
        br = self._bpm_rect()
        p.setBrush(QColor(255, 255, 255, 10))
        p.setPen(QPen(QColor(255, 255, 255, 18), 1))
        p.drawRoundedRect(kr, 8, 8)
        p.setBrush(QColor(255, 255, 255, 6))
        p.setPen(QPen(QColor(255, 255, 255, 14), 1))
        p.drawRoundedRect(br, 8, 8)

        fk_px = int(round((34 if len(big) <= 3 else 30) * max(0.6, kr.height() / 66.0)))
        fk = QFont(self.font())
        fk.setPixelSize(fk_px)
        fk.setWeight(QFont.Weight.Bold)
        p.setFont(fk)
        kc = camelot_color(self.key_code) if self.key_code else QColor("#4a4a58")
        p.setPen(kc)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawText(QRectF(kr.left() + 6, kr.top() + 4, kr.width() - 12,
                          kr.height() * 0.62),
                   int(Qt.AlignHCenter | Qt.AlignVCenter), big)
        fks = QFont(self.font())
        fks.setPixelSize(int(round(11 * max(0.6, kr.height() / 66.0))))
        p.setFont(fks)
        p.setPen(QColor("#8f8fa6"))
        p.drawText(QRectF(kr.left() + 6, kr.bottom() - kr.height() * 0.30,
                          kr.width() - 12, kr.height() * 0.28),
                   int(Qt.AlignHCenter | Qt.AlignVCenter), small)

        p.setFont(fk)
        p.setPen(QColor("#f2f2f8"))
        p.drawText(QRectF(br.left() + 6, br.top() + 4, br.width() - 12,
                          br.height() * 0.62),
                   int(Qt.AlignHCenter | Qt.AlignVCenter), self.bpm_text)
        p.setFont(fks)
        p.setPen(QColor("#8f8fa6"))
        p.drawText(QRectF(br.left() + 6, br.bottom() - br.height() * 0.30,
                          br.width() - 12, br.height() * 0.28),
                   int(Qt.AlignHCenter | Qt.AlignVCenter), "BPM")

        p.end()