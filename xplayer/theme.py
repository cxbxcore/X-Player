"""Tema oscuro, paleta Camelot e icono de calavera de X-PLAYER."""
import os
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QBrush, QPalette)

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOGO_FILE = os.path.join(_BASE_DIR, "xplayerlogox.png")


def _full_logo_pixmap():
    return QPixmap(_LOGO_FILE)


def icon_pixmap(size=128):
    """Icono del programa: parte izquierda de xplayerlogox.png."""
    full = _full_logo_pixmap()
    if full.isNull():
        return skull_icon_pixmap(size)
    # Region del icono (izquierda).
    pm = full.copy(88, 232, 527, 526)
    if pm.isNull():
        return skull_icon_pixmap(size)
    return pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                     Qt.TransformationMode.SmoothTransformation)


def logo_pixmap():
    """Logo: parte derecha de xplayerlogox.png."""
    full = _full_logo_pixmap()
    if full.isNull():
        return QPixmap()
    return full.copy(635, 179, 871, 615)

APP_NAME = "X-PLAYER"
AUTHOR = "CXB & Dark Lord Releases"
VERSION = "1.0.0"

COL_BG = "#060609"
COL_PANEL = "#0b0b10"
COL_BORDER = "#1b1b26"
COL_TEXT = "#ececf4"
COL_TEXT_DIM = "#8f8fa3"
COL_ACCENT = "#ff2d95"
COL_CYAN = "#22d3ee"

# Colores Camelot (1..12); la variante B es un poco mas clara que la A.
CAMELOT_PALETTE = {
    1: "#ff4d4d", 2: "#ff8a3d", 3: "#ffb300", 4: "#ffe600",
    5: "#b6e33b", 6: "#3ddc84", 7: "#1de9b6", 8: "#00d2ff",
    9: "#3d7bff", 10: "#8b5cf6", 11: "#d24dff", 12: "#ff4da6",
}


def camelot_color(code):
    if not code or len(code) < 2:
        return QColor("#55555f")
    try:
        n = int(code[:-1])
        letter = code[-1].upper()
    except ValueError:
        return QColor("#55555f")
    c = QColor(CAMELOT_PALETTE.get(n, "#888888"))
    return c.lighter(118) if letter == "B" else c


def paint_skull(p: QPainter, cx: float, cy: float, size: float):
    """Calavera gris con degradado, centrada en (cx, cy), altura ~size."""
    p.save()
    p.translate(cx, cy)
    s = float(size)

    grad = QLinearGradient(0, -0.5 * s, 0, 0.5 * s)
    grad.setColorAt(0.0, QColor("#c9c9d1"))
    grad.setColorAt(0.45, QColor("#9a9aa4"))
    grad.setColorAt(1.0, QColor("#6a6a74"))

    body = QPainterPath()
    body.addEllipse(QRectF(-0.43 * s, -0.49 * s, 0.86 * s, 0.70 * s))
    body.addRoundedRect(QRectF(-0.27 * s, 0.05 * s, 0.54 * s, 0.44 * s), 0.12 * s, 0.12 * s)
    body.addEllipse(QRectF(-0.42 * s, 0.0, 0.30 * s, 0.26 * s))
    body.addEllipse(QRectF(0.12 * s, 0.0, 0.30 * s, 0.26 * s))
    body = body.simplified()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(grad))
    p.drawPath(body)

    # Cuencas
    p.setBrush(QColor("#050507"))
    for sign in (-1, 1):
        p.save()
        p.translate(sign * 0.175 * s, -0.085 * s)
        p.rotate(sign * 10)
        p.drawEllipse(QRectF(-0.105 * s, -0.115 * s, 0.21 * s, 0.23 * s))
        p.restore()

    # Nariz
    nose = QPainterPath()
    nose.moveTo(0, 0.045 * s)
    nose.cubicTo(-0.03 * s, 0.10 * s, -0.085 * s, 0.16 * s, -0.07 * s, 0.205 * s)
    nose.lineTo(0.07 * s, 0.205 * s)
    nose.cubicTo(0.085 * s, 0.16 * s, 0.03 * s, 0.10 * s, 0, 0.045 * s)
    p.drawPath(nose)

    # Dientes
    pen = QPen(QColor("#0a0a0d"))
    pen.setWidthF(0.022 * s)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    for x in (-0.135, -0.045, 0.045, 0.135):
        p.drawLine(QPointF(x * s, 0.30 * s), QPointF(x * s, 0.475 * s))
    p.drawLine(QPointF(-0.215 * s, 0.385 * s), QPointF(0.215 * s, 0.385 * s))

    # Grietas
    pen2 = QPen(QColor("#5a5a64"))
    pen2.setWidthF(0.018 * s)
    pen2.setCapStyle(Qt.RoundCap)
    p.setPen(pen2)
    p.drawPolyline([QPointF(-0.30 * s, -0.40 * s), QPointF(-0.24 * s, -0.32 * s),
                    QPointF(-0.28 * s, -0.26 * s)])
    p.drawPolyline([QPointF(0.27 * s, -0.36 * s), QPointF(0.23 * s, -0.29 * s),
                    QPointF(0.28 * s, -0.22 * s)])
    p.restore()


def skull_icon_pixmap(size=128):
    """Icono del reproductor: calavera gris sobre cuadrado negro redondeado."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    m = size * 0.02
    card = QPainterPath()
    card.addRoundedRect(QRectF(m, m, size - 2 * m, size - 2 * m), size * 0.2, size * 0.2)
    p.fillPath(card, QColor("#000000"))
    p.setPen(QPen(QColor("#2b2b36"), max(1.0, size * 0.02)))
    p.drawPath(card)
    paint_skull(p, size / 2, size / 2 + size * 0.01, size * 0.72)
    p.end()
    return pm


def dark_palette():
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(COL_BG))
    pal.setColor(QPalette.WindowText, QColor(COL_TEXT))
    pal.setColor(QPalette.Base, QColor("#0a0a0f"))
    pal.setColor(QPalette.AlternateBase, QColor("#101018"))
    pal.setColor(QPalette.Text, QColor(COL_TEXT))
    pal.setColor(QPalette.Button, QColor("#111119"))
    pal.setColor(QPalette.ButtonText, QColor(COL_TEXT))
    pal.setColor(QPalette.Highlight, QColor(COL_ACCENT))
    pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    pal.setColor(QPalette.ToolTipBase, QColor("#15151d"))
    pal.setColor(QPalette.ToolTipText, QColor(COL_TEXT))
    return pal


GLOBAL_QSS = """
QMainWindow, QWidget { background: #060609; color: #e6e6ee; }
QMenuBar { background: #060609; color: #cfcfdc; padding: 2px 6px; border-bottom: 1px solid #15151d; }
QMenuBar::item { background: transparent; padding: 4px 10px; border-radius: 4px; }
QMenuBar::item:selected { background: #1a1a26; color: #ffffff; }
QMenu { background: #0e0e15; color: #e2e2ee; border: 1px solid #262636; padding: 4px; }
QMenu::item { padding: 5px 26px 5px 14px; border-radius: 4px; }
QMenu::item:selected { background: #ff2d95; color: #ffffff; }
QMenu::separator { height: 1px; background: #23232f; margin: 4px 8px; }
QToolTip { background: #15151d; color: #e6e6ee; border: 1px solid #2c2c3c; padding: 3px 6px; }
QToolButton { background: transparent; border: none; border-radius: 6px; padding: 4px; }
QToolButton:hover { background: #1a1a26; }
QToolButton:pressed { background: #252536; }
QToolButton:checked { background: #241323; }
QSplitter#vizSplitter { background: #08080d; }
QSplitter#vizSplitter::handle { background: #14141d; }
QSplitter#vizSplitter::handle:hover { background: #2a2a3d; }
QSplitter#vizSplitter::handle:pressed { background: #ff2d95; }
QDockWidget { color: #cfcfdc; font-weight: 600; }
QDockWidget::title { background: #0b0b11; padding: 6px 8px; border: 1px solid #1b1b26; }
QListWidget { background: #09090d; color: #d4d4e2; border: 1px solid #1b1b26;
    outline: none; font-size: 9.5pt; }
QListWidget::item { padding: 5px 8px; border-bottom: 1px solid #101017; }
QListWidget::item:selected { background: #2a1022; color: #ffffff; border-left: 3px solid #ff2d95; }
QSlider::groove:horizontal { height: 4px; background: #1e1e2a; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #ff2d95; border-radius: 2px; }
QSlider::handle:horizontal { width: 12px; height: 12px; margin: -5px 0;
    border-radius: 6px; background: #ffffff; }
QLabel { background: transparent; color: #b9b9cc; }
QLineEdit { background: #0f0f17; color: #e2e2ee; border: 1px solid #262636;
    border-radius: 5px; padding: 4px 8px; }
QCheckBox { color: #d4d4e2; spacing: 6px; background: transparent; }
QWidget#videoTabBar { background: #060609; }
QToolButton#videoTab { color: #cfcfdc; padding: 4px 16px; background: #0b0b11;
    border: 1px solid #1b1b26; border-bottom: none; border-radius: 6px 6px 0 0; }
QToolButton#videoTab:hover { background: #15151f; color: #ffffff; }
QToolButton#videoTab:checked { color: #ffffff; background: #241323; border-color: #ff2d95; }
QFrame#videoPanel { background: #0b0b11; border-bottom: 1px solid #1b1b26; }
QLabel#timeLabel { color: #a9a9bd; font-size: 9.5pt; }
"""
