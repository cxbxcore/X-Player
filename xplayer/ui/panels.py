"""Paneles estilo MiniMeters: espectrograma, osciloscopio, espectro y estereometro.

Van juntos, sin titulo ni marco: el fondo es el mismo y solo los separan los
divisores (QSplitter) de la ventana principal."""
import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPolygonF, QPixmap)
from PySide6.QtWidgets import QSizePolicy, QWidget

PANEL_BG = (8, 8, 13)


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

class MeterPanel(QWidget):
    def __init__(self, analyzer, parent=None):
        super().__init__(parent)
        self.analyzer = analyzer
        self.human_mode = 0
        self.pixel_hell = False
        self.setMinimumWidth(90)
        self.setMinimumHeight(80)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(240, 150)

    def content_rect(self):
        return QRectF(0.0, 0.0, max(1.0, float(self.width())), max(1.0, float(self.height())))

    def _eff_mode(self):
        if getattr(self, "pixel_hell", False):
            return 1
        return getattr(self, "human_mode", 0)

    def _bg_color(self):
        if getattr(self, "pixel_hell", False):
            return (0, 0, 0)
        mode = getattr(self, "human_mode", 0)
        if mode == 2:
            return (255, 255, 255)
        return (0, 0, 0) if mode != 0 else PANEL_BG

    def _ink_color(self):
        if getattr(self, "pixel_hell", False):
            return (255, 255, 255)
        mode = getattr(self, "human_mode", 0)
        if mode == 1:
            return (255, 255, 255)
        if mode == 2:
            return (0, 0, 0)
        if mode in HUMAN_COLORS:
            return HUMAN_COLORS[mode]
        return (255, 255, 255)

    def paintEvent(self, ev):
        w, h = self.width(), self.height()
        bg = self._bg_color()
        if getattr(self, "pixel_hell", False):
            scale = 6
            sw = max(1, w // scale)
            sh = max(1, h // scale)
            off = QPixmap(sw, sh)
            off.fill(QColor(*bg))
            pp = QPainter(off)
            pp.setRenderHint(QPainter.Antialiasing, False)
            cr = QRectF(0.0, 0.0, float(sw), float(sh))
            pp.setClipRect(cr)
            if self.analyzer.last_pos is not None:
                self.paint_content(pp, cr)
            pp.end()
            p = QPainter(self)
            p.setRenderHint(QPainter.SmoothPixmapTransform, False)
            p.drawPixmap(self.rect(), off)
            p.end()
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), QColor(*bg))
        cr = self.content_rect()
        p.save()
        p.setClipRect(cr)
        if self.analyzer.last_pos is not None:
            self.paint_content(p, cr)
        p.restore()
        p.end()

    def paint_content(self, p, cr):
        pass


class OscilloscopePanel(MeterPanel):
    def paint_content(self, p, cr):
        w, h = cr.width(), cr.height()
        cy = cr.center().y()
        half = h * 0.44
        mode = self._eff_mode()
        if mode == 2:
            grid_col = QColor(0, 0, 0, 20)
            line_col = QColor(0, 0, 0)
        elif mode != 0:
            c = self._ink_color()
            grid_col = QColor(*c, 20)
            line_col = QColor(*c)
        else:
            grid_col = QColor(255, 255, 255, 14)
            line_col = None
        p.setPen(QPen(grid_col, 1))
        p.drawLine(QPointF(cr.left(), cy), QPointF(cr.right(), cy))
        p.setPen(QPen(grid_col, 1))
        for k in (-0.5, 0.5):
            p.drawLine(QPointF(cr.left(), cy - k * half), QPointF(cr.right(), cy - k * half))
        osc = self.analyzer.osc
        n = len(osc)
        if n < 2:
            return
        npts = int(min(n, max(64, w * 2)))
        idx = np.linspace(0, n - 1, npts).astype(np.int32)
        v = np.clip(osc[idx] * 1.15, -1.0, 1.0)
        path = QPainterPath()
        xs = np.linspace(cr.left(), cr.right(), npts)
        ys = cy - v * half
        path.moveTo(float(xs[0]), float(ys[0]))
        for i in range(1, npts):
            path.lineTo(float(xs[i]), float(ys[i]))
        p.setBrush(Qt.NoBrush)
        if mode != 0:
            p.setPen(QPen(line_col, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
        else:
            p.setPen(QPen(QColor(80, 170, 255, 60), 5.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
            p.setPen(QPen(QColor(214, 235, 255, 255), 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)


def _smooth(v, passes=1):
    v = np.asarray(v, np.float32)
    for _ in range(passes):
        if len(v) < 3:
            break
        pad = np.concatenate(([v[0]], v, [v[-1]]))
        v = 0.25 * pad[:-2] + 0.5 * pad[1:-1] + 0.25 * pad[2:]
    return v


class SpectrumPanel(MeterPanel):
    """Espectro tipo MiniMeters: curva suave rellena con degradado, linea
    brillante y linea de picos (peak hold)."""

    def paint_content(self, p, cr):
        w, h = cr.width(), cr.height()
        mode = self._eff_mode()
        db = self.analyzer.spec_disp
        pk = self.analyzer.spec_peak
        nb = len(db)
        if nb < 2:
            return
        floor_db, ceil_db = -82.0, -4.0
        scale = 1.0 / (ceil_db - floor_db)
        v = np.clip((db - floor_db) * scale, 0.0, 1.0)
        vp = np.clip((pk - floor_db) * scale, 0.0, 1.0)

        if mode == 2:
            gcol = QColor(0, 0, 0, 14)
        elif mode != 0:
            c = self._ink_color()
            gcol = QColor(*c, 14)
        else:
            gcol = QColor(255, 255, 255, 10)
        p.setPen(QPen(gcol, 1))
        for frac in (0.25, 0.5, 0.75):
            y = cr.bottom() - h * frac
            p.drawLine(QPointF(cr.left(), y), QPointF(cr.right(), y))

        # Curva densa y suavizada
        npts = max(128, int(w))
        centers = cr.left() + (np.arange(nb) + 0.5) / nb * w
        xs = np.linspace(cr.left(), cr.right(), npts)
        ys_v = _smooth(np.interp(xs, centers, v), 2)
        ys_p = _smooth(np.interp(xs, centers, vp), 2)
        ys_v = np.clip(ys_v, 0.0, 1.0)
        ys_p = np.clip(ys_p, 0.0, 1.0)
        ys = cr.bottom() - ys_v * h
        yp = cr.bottom() - ys_p * h

        top_path = QPainterPath()
        top_path.moveTo(float(xs[0]), float(ys[0]))
        for i in range(1, npts):
            top_path.lineTo(float(xs[i]), float(ys[i]))

        # Relleno: base tenue con degradado horizontal y brillo junto a la curva.
        fill = QPainterPath()
        fill.moveTo(float(xs[0]), cr.bottom())
        for i in range(npts):
            fill.lineTo(float(xs[i]), float(ys[i]))
        fill.lineTo(float(xs[-1]), cr.bottom())
        fill.closeSubpath()
        p.save()
        p.setClipPath(fill)
        p.setPen(Qt.NoPen)
        if mode == 0:
            base = QLinearGradient(0.0, cr.bottom(), 0.0, cr.top())
            base.setColorAt(0.0, QColor(8, 4, 30, 90))
            base.setColorAt(0.25, QColor(74, 10, 105, 100))
            base.setColorAt(0.5, QColor(140, 24, 112, 110))
            base.setColorAt(0.72, QColor(244, 86, 62, 120))
            base.setColorAt(0.9, QColor(252, 214, 86, 130))
            base.setColorAt(1.0, QColor(255, 250, 220, 140))
            p.fillRect(cr, base)
            p.setBrush(Qt.NoBrush)
            for lw, alpha in ((8.0, 60), (4.0, 130)):
                pen = QPen(QColor(255, 255, 255, alpha), lw)
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                p.setPen(pen)
                p.drawPath(top_path)
        else:
            c = self._ink_color()
            p.fillRect(cr, QColor(*c, 30))
        p.restore()

        p.setBrush(Qt.NoBrush)
        if mode != 0:
            c = self._ink_color()
            p.setPen(QPen(QColor(*c), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(top_path)
        else:
            hgrad = QLinearGradient(0.0, cr.bottom(), 0.0, cr.top())
            hgrad.setColorAt(0.0, QColor(120, 60, 180))
            hgrad.setColorAt(0.5, QColor(244, 86, 62))
            hgrad.setColorAt(1.0, QColor(255, 250, 220))
            line_pen = QPen(QColor(255, 255, 255))
            line_pen.setWidthF(1.8)
            line_pen.setCapStyle(Qt.RoundCap)
            line_pen.setJoinStyle(Qt.RoundJoin)
            line_pen.setBrush(hgrad)
            p.setPen(line_pen)
            p.drawPath(top_path)

        # Peak hold: linea fina blanca semitransparente
        peak_path = QPainterPath()
        peak_path.moveTo(float(xs[0]), float(yp[0]))
        for i in range(1, npts):
            peak_path.lineTo(float(xs[i]), float(yp[i]))
        if mode == 2:
            pk_col = QColor(0, 0, 0, 120)
        elif mode != 0:
            c = self._ink_color()
            pk_col = QColor(*c, 120)
        else:
            pk_col = QColor(255, 255, 255, 120)
        p.setPen(QPen(pk_col, 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(peak_path)


class SpectrogramPanel(MeterPanel):
    def paint_content(self, p, cr):
        w, h = cr.width(), cr.height()
        dpr = self.devicePixelRatioF()
        px_w = int(max(8, min(self.analyzer.spec_cap, round(w * dpr))))
        arr = self.analyzer.spectrogram_rgb(px_w)
        mode = self._eff_mode()
        if mode != 0:
            lum = (0.299 * arr[:, :, 0].astype(np.float32)
                   + 0.587 * arr[:, :, 1].astype(np.float32)
                   + 0.114 * arr[:, :, 2].astype(np.float32))
            if mode == 2:
                lum = 255.0 - lum
            lum = np.clip(lum, 0, 255).astype(np.uint8)
            if mode == 2 or mode == 1 or mode not in HUMAN_COLORS:
                arr = np.ascontiguousarray(np.stack([lum, lum, lum], axis=-1))
            else:
                c = HUMAN_COLORS[mode]
                out = np.empty((lum.shape[0], lum.shape[1], 3), dtype=np.uint8)
                out[:, :, 0] = (lum.astype(np.float32) * c[0] / 255.0).astype(np.uint8)
                out[:, :, 1] = (lum.astype(np.float32) * c[1] / 255.0).astype(np.uint8)
                out[:, :, 2] = (lum.astype(np.float32) * c[2] / 255.0).astype(np.uint8)
                arr = np.ascontiguousarray(out)
        Hh, Ww, _ = arr.shape
        img = QImage(arr.tobytes(), Ww, Hh, Ww * 3, QImage.Format_RGB888)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.drawImage(cr, img)


class StereometerPanel(MeterPanel):
    def paint_content(self, p, cr):
        mode = self._eff_mode()
        ic = self._ink_color()
        side = min(cr.width(), cr.height())
        cx = cr.center().x()
        cy = cr.center().y()
        arr = self.analyzer.stereo_rgb()
        if mode != 0:
            lum = (0.299 * arr[:, :, 0].astype(np.float32)
                   + 0.587 * arr[:, :, 1].astype(np.float32)
                   + 0.114 * arr[:, :, 2].astype(np.float32))
            if mode == 2:
                lum = 255.0 - lum
            lum = np.clip(lum, 0, 255).astype(np.uint8)
            if mode == 2 or mode == 1 or mode not in HUMAN_COLORS:
                arr = np.ascontiguousarray(np.stack([lum, lum, lum], axis=-1))
            else:
                c = HUMAN_COLORS[mode]
                out = np.empty((lum.shape[0], lum.shape[1], 3), dtype=np.uint8)
                out[:, :, 0] = (lum.astype(np.float32) * c[0] / 255.0).astype(np.uint8)
                out[:, :, 1] = (lum.astype(np.float32) * c[1] / 255.0).astype(np.uint8)
                out[:, :, 2] = (lum.astype(np.float32) * c[2] / 255.0).astype(np.uint8)
                arr = np.ascontiguousarray(out)
                ic = c
        S = arr.shape[0]
        img = QImage(arr.tobytes(), S, S, S * 3, QImage.Format_RGB888)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.drawImage(QRectF(cx - side / 2.0, cy - side / 2.0, side, side), img)
        r = side * 0.46
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(*ic, 26), 1))
        p.drawEllipse(QPointF(cx, cy), r, r)
        # Cruz: vertical = mono, horizontal = estereo
        p.setPen(QPen(QColor(*ic, 34), 1))
        p.drawLine(QPointF(cx, cy - r), QPointF(cx, cy + r))
        p.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
        # Diagonales L / R
        d = r * 0.7071
        p.setPen(QPen(QColor(*ic, 16), 1))
        p.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
        p.drawLine(QPointF(cx - d, cy + d), QPointF(cx + d, cy - d))
        # Etiquetas: M arriba (mono), S a la derecha (estereo), L y R en esquinas
        f = QFont(self.font())
        f.setPixelSize(8)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor(*ic, 90))
        p.drawText(QRectF(cx - 20, cr.top() + 2, 40, 10), int(Qt.AlignHCenter | Qt.AlignVCenter), "M")
        p.drawText(QRectF(cr.right() - 22, cy - 5, 20, 10), int(Qt.AlignRight | Qt.AlignVCenter), "S")
        p.setPen(QColor(*ic, 55))
        p.drawText(QRectF(cx - d - 12, cy - d - 6, 12, 10), int(Qt.AlignRight | Qt.AlignVCenter), "R")
        p.drawText(QRectF(cx + d, cy - d - 6, 12, 10), int(Qt.AlignLeft | Qt.AlignVCenter), "L")
