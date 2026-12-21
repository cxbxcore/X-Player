"""Barra de progreso (seek) personalizada con modo oscuro."""
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget


class SeekBar(QWidget):
    seekRequested = Signal(float)
    scrub = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.value = 0.0
        self.dragging = False
        self._hover = False

    def set_value(self, v):
        v = float(min(max(v, 0.0), 1.0))
        if not self.dragging and abs(v - self.value) > 1e-4:
            self.value = v
            self.update()

    def _val(self, x):
        m = 7.0
        w = max(1.0, self.width() - 2 * m)
        return float(min(max((x - m) / w, 0.0), 1.0))

    def _set_from_x(self, x):
        self.value = self._val(x)
        self.update()

    def enterEvent(self, ev):
        self._hover = True
        self.update()

    def leaveEvent(self, ev):
        self._hover = False
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        x0, x1 = 7.0, w - 7.0
        y = h / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#1c1c28"))
        p.drawRoundedRect(QRectF(x0, y - 2.5, x1 - x0, 5.0), 2.5, 2.5)
        xv = x0 + (x1 - x0) * self.value
        if xv > x0 + 0.5:
            g = QLinearGradient(x0, 0, x1, 0)
            g.setColorAt(0.0, QColor("#ff2d95"))
            g.setColorAt(1.0, QColor("#a855f7"))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(x0, y - 2.5, xv - x0, 5.0), 2.5, 2.5)
        r = 7.0 if (self._hover or self.dragging) else 5.5
        p.setBrush(QColor(255, 45, 149, 70))
        p.drawEllipse(QPointF(xv, y), r + 3.0, r + 3.0)
        p.setPen(QPen(QColor("#ff2d95"), 1.5))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(xv, y), r, r)
        p.end()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self._set_from_x(ev.position().x())
            self.scrub.emit(self.value)

    def mouseMoveEvent(self, ev):
        if self.dragging:
            self._set_from_x(ev.position().x())
            self.scrub.emit(self.value)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self.dragging:
            self.dragging = False
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self._set_from_x(ev.position().x())
            self.seekRequested.emit(self.value)
