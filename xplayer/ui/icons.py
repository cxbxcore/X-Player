"""Iconos vectoriales dibujados con QPainter (sin archivos externos)."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF


def make_pixmap(name, size=28, color="#e8e8f0"):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    s = float(size)
    c = QColor(color)
    p.setPen(Qt.NoPen)
    p.setBrush(c)

    if name == "play":
        p.drawPolygon(QPolygonF([QPointF(0.30 * s, 0.20 * s), QPointF(0.80 * s, 0.50 * s),
                                 QPointF(0.30 * s, 0.80 * s)]))
    elif name == "pause":
        p.drawRoundedRect(QRectF(0.28 * s, 0.20 * s, 0.15 * s, 0.60 * s), 0.03 * s, 0.03 * s)
        p.drawRoundedRect(QRectF(0.57 * s, 0.20 * s, 0.15 * s, 0.60 * s), 0.03 * s, 0.03 * s)
    elif name == "stop":
        p.drawRoundedRect(QRectF(0.26 * s, 0.26 * s, 0.48 * s, 0.48 * s), 0.05 * s, 0.05 * s)
    elif name in ("prev", "next"):
        # Base: "next" (barra derecha + triangulo hacia la derecha); prev = espejo
        sgn = -1.0 if name == "prev" else 1.0
        p.save()
        p.translate(s / 2, s / 2)
        p.scale(sgn, 1.0)
        p.translate(-s / 2, -s / 2)
        p.drawRect(QRectF(0.69 * s, 0.24 * s, 0.09 * s, 0.52 * s))
        p.drawPolygon(QPolygonF([QPointF(0.20 * s, 0.22 * s), QPointF(0.20 * s, 0.78 * s),
                                 QPointF(0.60 * s, 0.50 * s)]))
        p.restore()
    elif name in ("back", "fwd"):
        # Base: "fwd" (dos triangulos hacia la derecha); back = espejo
        sgn = -1.0 if name == "back" else 1.0
        p.save()
        p.translate(s / 2, s / 2)
        p.scale(sgn, 1.0)
        p.translate(-s / 2, -s / 2)
        p.drawPolygon(QPolygonF([QPointF(0.18 * s, 0.24 * s), QPointF(0.18 * s, 0.76 * s),
                                 QPointF(0.50 * s, 0.50 * s)]))
        p.drawPolygon(QPolygonF([QPointF(0.52 * s, 0.24 * s), QPointF(0.52 * s, 0.76 * s),
                                 QPointF(0.84 * s, 0.50 * s)]))
        p.restore()
    elif name == "open":
        path = QPainterPath()
        path.moveTo(0.12 * s, 0.30 * s)
        path.lineTo(0.40 * s, 0.30 * s)
        path.lineTo(0.47 * s, 0.38 * s)
        path.lineTo(0.88 * s, 0.38 * s)
        path.lineTo(0.88 * s, 0.76 * s)
        path.lineTo(0.12 * s, 0.76 * s)
        path.closeSubpath()
        p.drawPath(path)
    elif name in ("volume", "mute"):
        p.drawRect(QRectF(0.14 * s, 0.40 * s, 0.13 * s, 0.20 * s))
        p.drawPolygon(QPolygonF([QPointF(0.27 * s, 0.50 * s), QPointF(0.48 * s, 0.28 * s),
                                 QPointF(0.48 * s, 0.72 * s)]))
        pen = QPen(c)
        pen.setWidthF(max(1.6, s * 0.065))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if name == "volume":
            p.drawArc(QRectF(0.40 * s, 0.36 * s, 0.30 * s, 0.28 * s), -50 * 16, 100 * 16)
            p.drawArc(QRectF(0.28 * s, 0.24 * s, 0.56 * s, 0.52 * s), -50 * 16, 100 * 16)
        else:
            p.drawLine(QPointF(0.62 * s, 0.38 * s), QPointF(0.84 * s, 0.62 * s))
            p.drawLine(QPointF(0.84 * s, 0.38 * s), QPointF(0.62 * s, 0.62 * s))
    elif name == "record":
        p.drawEllipse(QRectF(0.27 * s, 0.27 * s, 0.46 * s, 0.46 * s))
    elif name == "eject":
        # Flecha hacia arriba (estilo expulsar CD)
        p.drawPolygon(QPolygonF([QPointF(0.50 * s, 0.16 * s),
                                 QPointF(0.26 * s, 0.46 * s),
                                 QPointF(0.40 * s, 0.46 * s),
                                 QPointF(0.40 * s, 0.82 * s),
                                 QPointF(0.60 * s, 0.82 * s),
                                 QPointF(0.60 * s, 0.46 * s),
                                 QPointF(0.74 * s, 0.46 * s)]))
    p.end()
    return pm
