import ctypes
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from . import APP_NAME
from .theme import GLOBAL_QSS, dark_palette, skull_icon_pixmap
from .ui.main_window import MainWindow

SERVER_NAME = "XPlayerSingleInstance"


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CXB.XPlayer.1")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("CXB & Dark Lord Releases")
    app.setStyle("Fusion")
    app.setPalette(dark_palette())
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(QIcon(skull_icon_pixmap(128)))
    app.setStyleSheet(GLOBAL_QSS)

    files = [a for a in sys.argv[1:] if os.path.exists(a)]

    # Instancia unica: intentar hablar con una instancia ya corriendo.
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        if files:
            sock.write(("\n".join(files)).encode("utf-8"))
            sock.flush()
        # Esperar acuse de recibo; si no llega, la tuberia estaba huerfana.
        got_reply = sock.waitForReadyRead(500)
        sock.disconnectFromServer()
        if got_reply:
            sys.exit(0)

    # Sin instancia viva (o tuberia huerfana): limpiar y levantar servidor.
    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    win = MainWindow()
    win.show()

    if files:
        QTimer.singleShot(60, lambda: win.add_files(files, play_first=True))

    def on_new_connection():
        conn = server.nextPendingConnection()
        if conn is None:
            return
        conn.waitForReadyRead(1000)
        try:
            data = bytes(conn.readAll()).decode("utf-8", "replace")
        except Exception:
            data = ""
        new_files = [f for f in data.splitlines() if f.strip() and os.path.exists(f.strip())]
        if new_files:
            QTimer.singleShot(0, lambda fs=new_files: (win.add_files(fs, play_first=True),
                                                       win.activateWindow(),
                                                       win.raise_()))
        # Acuse de recibo para que el cliente sepa que hay instancia viva.
        try:
            conn.write(b"OK")
            conn.flush()
            conn.waitForBytesWritten(500)
        except Exception:
            pass
        conn.close()

    server.newConnection.connect(on_new_connection)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
