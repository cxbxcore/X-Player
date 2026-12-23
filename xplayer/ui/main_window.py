"""Ventana principal de X-PLAYER (estilo MPC-HC, modo oscuro)."""
import os
import threading
import time
import numpy as np

from PySide6.QtCore import Qt, QTimer, Signal, QRectF, QPointF
from PySide6.QtGui import (QAction, QColor, QFont, QIcon, QImage, QKeySequence,
                           QPainter, QPixmap)
from PySide6.QtWidgets import (QCheckBox, QDockWidget, QDoubleSpinBox, QFileDialog,
                               QFrame, QHBoxLayout, QLabel, QInputDialog, QLineEdit,
                               QListWidget, QListWidgetItem, QMainWindow, QMenu,
                               QMessageBox, QProgressBar, QSlider, QSplitter, QToolButton,
                               QVBoxLayout, QWidget)

from .. import AUTHOR, APP_NAME, __version__
from ..audio.analysis import analyze_file, default_cache_dir
from ..audio.decoder import AUDIO_EXTS, TARGET_SR, decode_file, is_audio_file
from ..audio.dsp import Analyzer
from ..audio.engine import PlayerEngine
from ..audio.metadata import read_metadata
from ..theme import paint_skull, skull_icon_pixmap, icon_pixmap, logo_pixmap
from .header import HeaderBar
from .icons import make_pixmap
from .panels import (OscilloscopePanel, SpectrogramPanel, SpectrumPanel,
                     StereometerPanel)
from .recorder import VideoRecorder
from .seekbar import SeekBar
from .waveform import WaveformWidget


def fmt_time(s):
    s = max(0.0, float(s))
    m = int(s // 60)
    sec = int(s - m * 60)
    return f"{m}:{sec:02d}"


class CoverWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(120)
        self.cover = None
        self.show_hint = True
        self.logo = logo_pixmap()

    def set_cover(self, pm, has_track=True):
        self.cover = pm
        self.show_hint = not has_track
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor("#000000"))
        if self.cover is not None and not self.cover.isNull():
            avail_w = w - 48.0
            avail_h = h - 24.0
            if avail_w > 20 and avail_h > 20:
                pm = self.cover.scaled(int(avail_w), int(avail_h),
                                       Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                x = (w - pm.width()) / 2.0
                y = (h - pm.height()) / 2.0
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, 130))
                p.drawRoundedRect(QRectF(x - 7, y - 4, pm.width() + 14, pm.height() + 14), 8, 8)
                p.drawPixmap(QPointF(x, y), pm)
        else:
            if self.logo is not None and not self.logo.isNull():
                avail_w = w - 80.0
                avail_h = h - 80.0
                pm = self.logo.scaled(int(avail_w), int(avail_h),
                                      Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
                x = (w - pm.width()) / 2.0
                y = (h - pm.height()) / 2.0 - (18.0 if self.show_hint else 0.0)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawPixmap(QPointF(x, y), pm)
                if self.show_hint:
                    f = QFont(self.font())
                    f.setPixelSize(13)
                    p.setFont(f)
                    p.setPen(QColor("#6e6e84"))
                    p.drawText(QRectF(0, y + pm.height() + 12, w, 22),
                               int(Qt.AlignHCenter | Qt.AlignVCenter),
                               "Abre un archivo de audio (Ctrl+O) o arrástralo aquí")
                    f.setPixelSize(10)
                    p.setFont(f)
                    p.setPen(QColor("#4c4c60"))
                    p.drawText(QRectF(0, y + pm.height() + 36, w, 18),
                               int(Qt.AlignHCenter | Qt.AlignVCenter), AUTHOR)
            else:
                size = min(w, h) * (0.50 if self.show_hint else 0.62)
                cy = h / 2.0 - (16.0 if self.show_hint else 0.0)
                paint_skull(p, w / 2.0, cy, size)
                if self.show_hint:
                    f = QFont(self.font())
                    f.setPixelSize(13)
                    p.setFont(f)
                    p.setPen(QColor("#6e6e84"))
                    p.drawText(QRectF(0, cy + size * 0.52 + 14, w, 22),
                               int(Qt.AlignHCenter | Qt.AlignVCenter),
                               "Abre un archivo de audio (Ctrl+O) o arrástralo aquí")
                    f.setPixelSize(10)
                    p.setFont(f)
                    p.setPen(QColor("#4c4c60"))
                    p.drawText(QRectF(0, cy + size * 0.52 + 38, w, 18),
                               int(Qt.AlignHCenter | Qt.AlignVCenter), AUTHOR)
        p.end()


class MainWindow(QMainWindow):
    sig_loaded = Signal(int, object)
    sig_peaks = Signal(int, object)
    sig_music = Signal(int, object)
    sig_failed = Signal(int, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(icon_pixmap(128)))
        self.resize(1180, 840)
        self.setMinimumSize(940, 680)
        self.setAcceptDrops(True)

        self.sr = TARGET_SR
        self.engine = PlayerEngine(self.sr)
        self.analyzer = Analyzer(self.sr)
        cache = default_cache_dir()
        try:
            os.makedirs(cache, exist_ok=True)
            self.cache_dir = cache
        except Exception:
            self.cache_dir = None

        self.pcm = None
        self.analysis = None
        self.meta = None
        self._token = 0
        self._autoplay_token = -1
        self._dirty_frames = True
        self._muted = False
        self.playlist_paths = []
        self.current_index = -1

        self._build_ui()
        self._build_menus()
        self._load_settings()

        self.sig_loaded.connect(self._on_loaded)
        self.sig_peaks.connect(self._on_peaks)
        self.sig_music.connect(self._on_music)
        self.sig_failed.connect(self._on_failed)

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

        self._recorder = None
        self._rec_path = None
        self._rec_timer = QTimer(self)
        self._rec_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._rec_timer.timeout.connect(self._record_tick)
        self._rec_preparing = False
        self._rec_cancel_prep = False

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Configuracion de video: sin panel superior; se gestiona desde el menu "Video".
        self.video_dir = os.path.join(os.path.expanduser("~"), "Videos")
        if not os.path.isdir(self.video_dir):
            self.video_dir = os.path.expanduser("~")
        self.video_dir_edit = None
        self.video_record_flags = {"label": True, "artwork": True,
                                   "meters": True, "waveform": True}
        self.video_checks = {}
        self.video_resolution = 1280
        self.human_mode = 0
        self.pixel_hell = False
        self.video_aspect = QLabel("")
        self.video_status = QLabel("Listo para grabar.")
        self._update_video_aspect()

        self.header = HeaderBar()
        self.header.keyChanged.connect(self._on_key_changed)
        self.header.bpmChanged.connect(self._on_bpm_changed)

        self.cover = CoverWidget()

        # Visualizadores juntos, sin titulo: 4 paneles arriba (divisores
        # horizontales) y waveform abajo (divisor vertical).
        self.p_spectrogram = SpectrogramPanel(self.analyzer)
        self.p_osc = OscilloscopePanel(self.analyzer)
        self.p_spectrum = SpectrumPanel(self.analyzer)
        self.p_stereo = StereometerPanel(self.analyzer)
        self.panels = [self.p_spectrogram, self.p_osc, self.p_spectrum, self.p_stereo]

        self.meter_split = QSplitter(Qt.Orientation.Horizontal)
        self.meter_split.setObjectName("vizSplitter")
        self.meter_split.setHandleWidth(3)
        self.meter_split.setChildrenCollapsible(False)
        for pnl in self.panels:
            self.meter_split.addWidget(pnl)
        self.meter_split.setSizes([300, 300, 300, 300])

        self.wave = WaveformWidget()
        self.wave.setToolTip(
            "Clic: saltar  ·  Rueda: desplazar  ·  Ctrl+rueda: zoom  ·  "
            "Clic derecho sobre la línea: recorrer la vista  ·  Teclas + / −: zoom")
        self.wave.seekRequested.connect(self._on_wave_seek)

        self.viz_split = QSplitter(Qt.Orientation.Vertical)
        self.viz_split.setObjectName("vizSplitter")
        self.viz_split.setHandleWidth(3)
        self.viz_split.setChildrenCollapsible(False)
        self.viz_split.addWidget(self.meter_split)
        self.viz_split.addWidget(self.wave)
        self.viz_split.setSizes([160, 190])

        # Splitter vertical: cabecera (mini caratula/label) ajustable,
        # caratula y bloque de visualizadores, para dar prioridad a la portada.
        self.main_split = QSplitter(Qt.Orientation.Vertical)
        self.main_split.setObjectName("vizSplitter")
        self.main_split.setHandleWidth(3)
        self.main_split.setChildrenCollapsible(False)
        self.main_split.addWidget(self.header)
        self.main_split.addWidget(self.cover)
        self.main_split.addWidget(self.viz_split)
        self.main_split.setSizes([96, 260, 360])
        root.addWidget(self.main_split, 1)

        seek_host = QWidget()
        sl = QHBoxLayout(seek_host)
        sl.setContentsMargins(12, 2, 12, 2)
        sl.setSpacing(8)
        self.lbl_elapsed = QLabel("0:00")
        self.lbl_elapsed.setObjectName("timeLabel")
        self.lbl_elapsed.setMinimumWidth(42)
        self.lbl_elapsed.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.seekbar = SeekBar()
        self.seekbar.seekRequested.connect(self._on_seek_fraction)
        self.seekbar.scrub.connect(self._on_scrub)
        self.lbl_total = QLabel("0:00")
        self.lbl_total.setObjectName("timeLabel")
        self.lbl_total.setMinimumWidth(42)
        sl.addWidget(self.lbl_elapsed)
        sl.addWidget(self.seekbar, 1)
        sl.addWidget(self.lbl_total)
        root.addWidget(seek_host)

        trans = QWidget()
        tl = QHBoxLayout(trans)
        tl.setContentsMargins(12, 4, 14, 8)
        tl.setSpacing(2)

        def tb(name, tip, slot, color="#e6e6f0", sz=26):
            b = QToolButton()
            b.setIcon(QIcon(make_pixmap(name, 30, color)))
            b.setIconSize(self._sz(sz))
            b.setToolTip(tip)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.clicked.connect(slot)
            return b

        self.btn_open = tb("open", "Abrir archivo(s)  (Ctrl+O)", self.open_files_dialog, "#ff2d95")
        tl.addWidget(self.btn_open)
        tl.addSpacing(8)
        self.btn_prev = tb("prev", "Anterior", self.play_prev)
        tl.addWidget(self.btn_prev)
        self.btn_back = tb("back", "Retroceder 5 s  (←)", lambda: self.seek_relative(-5.0))
        tl.addWidget(self.btn_back)
        self.btn_play = tb("play", "Reproducir / Pausa  (Espacio)", self.toggle_play, "#ff2d95", 30)
        tl.addWidget(self.btn_play)
        self.btn_pause = tb("pause", "Pausa  (Espacio)", self.pause_play)
        tl.addWidget(self.btn_pause)
        self.btn_stop = tb("stop", "Detener", self.stop_play)
        tl.addWidget(self.btn_stop)
        self.btn_record = tb("record", "Grabar video", self.toggle_record, "#ff3b4a", 26)
        tl.addWidget(self.btn_record)
        self.btn_eject = tb("eject", "Expulsar canción", self.eject_track, "#e6e6f0", 26)
        tl.addWidget(self.btn_eject)
        self.btn_fwd = tb("fwd", "Avanzar 5 s  (→)", lambda: self.seek_relative(5.0))
        tl.addWidget(self.btn_fwd)
        self.btn_next = tb("next", "Siguiente", self.play_next)
        tl.addWidget(self.btn_next)
        tl.addSpacing(8)
        self.btn_grid = QToolButton()
        self.btn_grid.setText("Grid")
        self.btn_grid.setToolTip("Editar grilla (BPM y offset de beat)")
        self.btn_grid.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_grid.clicked.connect(self._edit_grid)
        tl.addWidget(self.btn_grid)
        # Contador de tiempo de grabacion de video (00:00 si no se graba).
        self.lbl_rec_time = QLabel("00:00")
        self.lbl_rec_time.setStyleSheet("color:#55556a; font-size:8.5pt;")
        self.lbl_rec_time.setMinimumWidth(44)
        self.lbl_rec_time.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tl.addWidget(self.lbl_rec_time)
        # Barra de progreso de pre-calentamiento (oculta normalmente).
        self.rec_progress = QProgressBar()
        self.rec_progress.setFixedWidth(60)
        self.rec_progress.setFixedHeight(10)
        self.rec_progress.setRange(0, 100)
        self.rec_progress.setValue(0)
        self.rec_progress.setTextVisible(False)
        self.rec_progress.setStyleSheet("QProgressBar{border:1px solid #3a3a4a;"
                                      "background:#1a1a24;border-radius:4px;}"
                                      "QProgressBar::chunk{background:#ff3b4a;border-radius:4px;}")
        self.rec_progress.hide()
        tl.addWidget(self.rec_progress)
        tl.addStretch(1)
        self.lbl_author = QLabel(AUTHOR)
        self.lbl_author.setStyleSheet("color:#55556a; font-size:8.5pt;")
        tl.addWidget(self.lbl_author)
        tl.addSpacing(8)
        self.lbl_time_info = QLabel("0:00 / 0:00")
        self.lbl_time_info.setStyleSheet("color:#55556a; font-size:8.5pt;")
        self.lbl_time_info.setMinimumWidth(90)
        tl.addWidget(self.lbl_time_info)
        tl.addSpacing(14)
        self.btn_mute = tb("volume", "Silenciar", self.toggle_mute)
        tl.addWidget(self.btn_mute)
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(100)
        self.vol_slider.setFixedWidth(110)
        self.vol_slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.vol_slider.valueChanged.connect(self._on_volume)
        tl.addWidget(self.vol_slider)
        self.lbl_vol = QLabel("100%")
        self.lbl_vol.setMinimumWidth(40)
        self.lbl_vol.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tl.addWidget(self.lbl_vol)
        root.addWidget(trans)

        self.setCentralWidget(central)

        self.playlist_dock = QDockWidget("Lista de reproducción", self)
        self.playlist_dock.setObjectName("playlistDock")
        self.playlist_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea |
                                           Qt.DockWidgetArea.RightDockWidgetArea)
        self.playlist = QListWidget()
        self.playlist.itemDoubleClicked.connect(self._on_playlist_activated)
        self.playlist_dock.setWidget(self.playlist)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.playlist_dock)
        self.playlist_dock.hide()
        self.playlist_dock.visibilityChanged.connect(self._on_dock_visibility)

    @staticmethod
    def _sz(px):
        from PySide6.QtCore import QSize
        return QSize(px, px)

    def _act(self, menu, text, slot, shortcut=None):
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
            act.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def _build_menus(self):
        mb = self.menuBar()
        m = mb.addMenu("&Archivo")
        self._act(m, "Abrir archivo(s)…", self.open_files_dialog, "Ctrl+O")
        self._act(m, "Abrir carpeta…", self.open_folder_dialog, "Ctrl+D")
        m.addSeparator()
        self._act(m, "Salir", self.close, "Ctrl+Q")
        m = mb.addMenu("&Ver")
        self._act(m, "Zoom + (waveform)", self.waveform_zoom_in, "+")
        self._act(m, "Zoom + (waveform)", self.waveform_zoom_in, "=")
        self._act(m, "Zoom + (waveform)", self.waveform_zoom_in, "Shift+=")
        self._act(m, "Zoom − (waveform)", self.waveform_zoom_out, "-")
        m.addSeparator()
        self.act_panels = {}
        for pnl, label in ((self.p_spectrogram, "Espectrograma"),
                           (self.p_osc, "Osciloscopio"),
                           (self.p_spectrum, "Espectro"),
                           (self.p_stereo, "Estereómetro")):
            act = QAction(label, self)
            act.setCheckable(True)
            act.setChecked(True)
            act.triggered.connect(lambda checked, p=pnl: self._toggle_panel(p, checked))
            m.addAction(act)
            self.act_panels[pnl] = act
        m.addSeparator()
        # Estilo de waveform (Serato / Rekordbox / Osciloscopio)
        wm = QMenu("Estilo de waveform", self)
        wm.addAction("Serato", lambda: self._set_waveform_style("serato"))
        wm.addAction("Rekordbox", lambda: self._set_waveform_style("rekordbox"))
        wm.addAction("Osciloscopio", lambda: self._set_waveform_style("oscilloscope"))
        wm.addAction("MiniMeters", lambda: self._set_waveform_style("minimeters"))
        wm.addAction("X WAVEFORM", lambda: self._set_waveform_style("x_waveform"))
        m.addMenu(wm)
        self._act(m, "Cambiar estilo de waveform", self._cycle_waveform_style, "X")
        self._act(m, "BORING HUMAN MODE", self._cycle_human_mode, "Z")
        self._act(m, "PIXEL HELL", self._toggle_pixel_hell, "C")
        # Expulsar canción
        self._act(m, "Expulsar canción", self.eject_track, "Ctrl+Shift+E")
        m.addSeparator()
        self.act_playlist = QAction("Lista de reproducción", self)
        self.act_playlist.setCheckable(True)
        self.act_playlist.setShortcut(QKeySequence("Ctrl+L"))
        self.act_playlist.triggered.connect(self._toggle_playlist)
        m.addAction(self.act_playlist)
        self._act(m, "Pantalla completa", self._toggle_fullscreen, "F11")
        m = mb.addMenu("&Video")
        self._act(m, "Cambiar carpeta de guardado…", self._choose_video_dir)
        m.addSeparator()
        # Resolucion de captura (hasta 2K).
        rm = QMenu("Resolución de video", self)
        self._video_res_actions = []
        for w in (1280, 1920, 2048):
            act = QAction(f"{w} px de ancho", self)
            act.setCheckable(True)
            act.setChecked(w == self.video_resolution)
            act.triggered.connect(lambda checked, val=w: self._set_video_resolution(val))
            rm.addAction(act)
            self._video_res_actions.append((w, act))
        m.addMenu(rm)
        m.addSeparator()
        for key, label in (("label", "Label"), ("artwork", "Artwork"),
                           ("meters", "Meters")):
            act = QAction(f"Grabar {label}", self)
            act.setCheckable(True)
            act.setChecked(True)
            act.triggered.connect(lambda checked, k=key: self._set_video_flag(k, checked))
            m.addAction(act)
        actw = QAction("Grabar Waveform (fijo)", self)
        actw.setCheckable(True)
        actw.setChecked(True)
        actw.setEnabled(False)
        m.addAction(actw)
        m.addSeparator()
        self._act(m, "Grabar / Detener video", self.toggle_record, "R")
        m = mb.addMenu("&Reproducción")
        self._act(m, "Reproducir / Pausa", self.toggle_play, "Space")
        self._act(m, "Detener", self.stop_play)
        m.addSeparator()
        self._act(m, "Anterior", self.play_prev, "Ctrl+Left")
        self._act(m, "Siguiente", self.play_next, "Ctrl+Right")
        self._act(m, "Retroceder 5 s", lambda: self.seek_relative(-5.0), "Left")
        self._act(m, "Avanzar 5 s", lambda: self.seek_relative(5.0), "Right")
        m.addSeparator()
        self._act(m, "Alternar BPM (×2 / ÷2)", self.toggle_bpm, "B")
        m = mb.addMenu("A&yuda")
        self._act(m, "Acerca de X-PLAYER", self.show_about)

    # ------------------------------------------------------------------ archivos
    def _start_dir(self):
        if 0 <= self.current_index < len(self.playlist_paths):
            return os.path.dirname(self.playlist_paths[self.current_index])
        return os.path.expanduser("~")

    def open_files_dialog(self):
        exts = " ".join("*" + e for e in sorted(AUDIO_EXTS))
        files, _ = QFileDialog.getOpenFileNames(
            self, "Abrir archivo de audio", self._start_dir(),
            f"Audio ({exts});;Todos los archivos (*)")
        if files:
            self.add_files(files, play_first=True)

    def open_folder_dialog(self):
        d = QFileDialog.getExistingDirectory(self, "Abrir carpeta", self._start_dir())
        if not d:
            return
        files = []
        try:
            for name in sorted(os.listdir(d)):
                p = os.path.join(d, name)
                if os.path.isfile(p) and is_audio_file(p):
                    files.append(p)
        except Exception:
            pass
        if files:
            self.add_files(files, play_first=True)
        else:
            QMessageBox.information(self, APP_NAME, "La carpeta no tiene archivos de audio compatibles.")

    def add_files(self, files, play_first=False):
        added = []
        for f in files:
            if os.path.isfile(f):
                added.append(f)
            elif os.path.isdir(f):
                try:
                    for name in sorted(os.listdir(f)):
                        q = os.path.join(f, name)
                        if os.path.isfile(q) and is_audio_file(q):
                            added.append(q)
                except Exception:
                    pass
        if not added:
            return
        first_new = len(self.playlist_paths)
        for f in added:
            self.playlist_paths.append(f)
            it = QListWidgetItem(os.path.basename(f))
            it.setData(Qt.ItemDataRole.UserRole, f)
            it.setToolTip(f)
            self.playlist.addItem(it)
        if len(self.playlist_paths) > 1 or self.playlist_dock.isVisible():
            self.playlist_dock.show()
            self.resizeDocks([self.playlist_dock], [270], Qt.Orientation.Horizontal)
        if play_first:
            self.play_index(first_new)

    # ------------------------------------------------------------------ carga
    def play_index(self, index):
        if not (0 <= index < len(self.playlist_paths)):
            return
        self.current_index = index
        self.playlist.setCurrentRow(index)
        self.load_track(self.playlist_paths[index], autoplay=True)

    def load_track(self, path, autoplay=True):
        self._token += 1
        token = self._token
        self._autoplay_token = token if autoplay else -1
        self.engine.stop()
        self.engine.set_pcm(None)
        self.pcm = None
        self.analysis = None
        self.analyzer.reset()
        self.wave.set_track(None, None, self.sr, 0.0)
        self.seekbar.set_value(0.0)
        self.lbl_elapsed.setText("0:00")
        self.lbl_total.setText("0:00")
        self._dirty_frames = True

        try:
            meta = read_metadata(path)
        except Exception:
            meta = {"title": os.path.splitext(os.path.basename(path))[0],
                    "artist": "Desconocido", "album": None, "cover": None}
        self.meta = meta
        cover = None
        if meta.get("cover"):
            pm = QPixmap()
            if pm.loadFromData(meta["cover"]):
                cover = pm
        self.cover.set_cover(cover, has_track=True)
        self.header.set_track(meta.get("title"), meta.get("artist"), cover)
        self.header.set_analysis(None, "", "--")
        self.header.set_time_text(f"0:00 / 0:00")
        self.lbl_time_info.setText("0:00 / 0:00")
        self.setWindowTitle(f"{APP_NAME} - {os.path.basename(path)}")

        t = threading.Thread(target=self._worker, args=(token, path), daemon=True)
        t.start()

    def _worker(self, token, path):
        try:
            pcm = decode_file(path, self.sr)
        except Exception as exc:
            self.sig_failed.emit(token, str(exc))
            return
        if token != self._token:
            return
        self.sig_loaded.emit(token, pcm)
        try:
            analyze_file(path, pcm, self.sr, cache_dir=self.cache_dir,
                         on_peaks=lambda r: self.sig_peaks.emit(token, r),
                         on_music=lambda r: self.sig_music.emit(token, r))
        except Exception as exc:
            self.sig_failed.emit(token, f"Error de análisis: {exc}")

    def _on_loaded(self, token, pcm):
        if token != self._token:
            return
        self.pcm = pcm
        self.engine.set_pcm(pcm)
        self.lbl_total.setText(fmt_time(len(pcm) / float(self.sr)))
        self.analyzer.reset()
        self._dirty_frames = True
        if token == self._autoplay_token:
            self.engine.play()

    def _on_peaks(self, token, res):
        if token != self._token:
            return
        self.analysis = res
        self.wave.set_track(res, self.pcm, self.sr, res.duration)
        self.wave.set_playhead(self.engine.position())
        self._dirty_frames = True

    def _on_music(self, token, res):
        if token != self._token:
            return
        self._refresh_music_header()

    def _on_failed(self, token, msg):
        if token != self._token:
            return
        QMessageBox.warning(self, APP_NAME, f"No se pudo reproducir el archivo:\n\n{msg}")

    def _refresh_music_header(self):
        a = self.analysis
        if a is None:
            self.header.set_analysis(None, "", "--")
            return
        self.header.set_analysis(a.key, a.key_name, a.bpm_display())

    def _on_key_changed(self, code):
        if self.analysis is None:
            return
        from ..audio.analysis import camelot_to_name
        self.analysis.key = code
        self.analysis.key_name = camelot_to_name(code)

    def _on_bpm_changed(self, value):
        if self.analysis is None:
            return
        a = self.analysis
        if value is None:
            a.toggle_bpm()
        elif value == "x2":
            if a.bpm:
                a.bpm *= 2
                a.beat_period = (a.beat_period / 2.0) if a.beat_period else (60.0 / a.bpm)
                a._rebuild_beats()
        elif value == "div2":
            if a.bpm:
                a.bpm /= 2
                a.beat_period = (a.beat_period * 2.0) if a.beat_period else (60.0 / a.bpm)
                a._rebuild_beats()
        else:
            try:
                a.set_bpm(float(value))
            except (TypeError, ValueError):
                return
        self._refresh_music_header()
        self.wave.invalidate()

    # ------------------------------------------------------------------ bucle UI
    def _tick(self):
        self.engine.tick()
        if self.engine.eof:
            # Detener la grabacion en cuanto termina la pista, sin esperar
            # al siguiente tick del timer (evita cuadros congelados al final).
            if self._recorder is not None:
                self._stop_recording()
            self.engine.clear_eof()
            self._on_eof()
            return
        playing = self.engine.playing
        pos = self.engine.position()
        dur = self.engine.duration
        pcm = self.pcm
        if pcm is not None and (playing or self._dirty_frames):
            self.analyzer.update(pcm, int(pos * self.sr), advance=True,
                                 dt=0.016 if playing else 0.0)
            self._dirty_frames = False
                                    # Durante la grabacion se actualizan los paneles cada ciclo para
            # que los medidores no se vean laggeados en el video.
            do_panels = True
            if do_panels:
                for pnl in self.panels:
                    pnl.update()

        self.header.set_time_text(f"{fmt_time(pos)} / {fmt_time(dur)}")
        self.lbl_time_info.setText(f"{fmt_time(pos)} / {fmt_time(dur)}")
        if not self.seekbar.dragging:
            self.seekbar.set_value(pos / dur if dur > 0 else 0.0)
            self.lbl_elapsed.setText(fmt_time(pos))
            self.lbl_total.setText(fmt_time(dur))
        if self._recorder is None:
            self.wave.set_playhead(pos)
        else:
            try:
                self.wave.set_playhead(getattr(self, "_rec_playhead_smooth", pos))
            except Exception:
                pass
        self._update_video_aspect()

    def _on_eof(self):
        if self.current_index + 1 < len(self.playlist_paths):
            self.play_index(self.current_index + 1)
        else:
            self.engine.stop()
            self._dirty_frames = True
            self.wave.set_playhead(0.0)

    # ------------------------------------------------------------------ transporte
    def toggle_play(self):
        if not self.engine.has_pcm:
            if not self.playlist_paths:
                self.open_files_dialog()
            elif self.current_index >= 0:
                self.engine.play()
            return
        if self.engine.playing:
            self.engine.pause()
        else:
            self.wave.follow = True
            self.engine.play()
        self._dirty_frames = True

    def pause_play(self):
        if self.engine.playing:
            self.engine.pause()
            self._dirty_frames = True

    def stop_play(self):
        self.engine.stop()
        self._dirty_frames = True
        self.wave.follow = True
        self.wave.set_playhead(0.0)

    def eject_track(self):
        # Expulsa la canción actual y deja el programa limpio.
        self.engine.stop()
        self.engine.set_pcm(None)
        self.pcm = None
        self.analysis = None
        self.analyzer.reset()
        self.wave.set_track(None, None, self.sr, 0.0)
        self.seekbar.set_value(0.0)
        self.lbl_elapsed.setText("0:00")
        self.lbl_total.setText("0:00")
        self._dirty_frames = True
        self.meta = None
        self.cover.set_cover(None, has_track=False)
        self.header.set_track("X-PLAYER", "", None)
        self.header.set_analysis(None, "", "--")
        self.header.set_time_text("0:00 / 0:00")
        self.setWindowTitle(APP_NAME)
        self.current_index = -1
        try:
            self.playlist.setCurrentRow(-1)
        except Exception:
            pass

    def _set_waveform_style(self, style):
        self.wave.set_style(style)

    def _cycle_waveform_style(self):
        styles = ["serato", "rekordbox", "oscilloscope", "minimeters", "x_waveform"]
        cur = getattr(self.wave, "waveform_style", "serato")
        idx = (styles.index(cur) + 1) % len(styles) if cur in styles else 0
        self._set_waveform_style(styles[idx])

    def _cycle_human_mode(self):
        # 0 normal, 1 B&W, 2 W&B, 3..10 perfiles monocromaticos.
        self.human_mode = (self.human_mode + 1) % 11
        self.wave.human_mode = self.human_mode
        self.wave.invalidate()
        for pnl in getattr(self, "panels", []):
            pnl.human_mode = self.human_mode
            pnl.update()

    def _toggle_pixel_hell(self):
        self.pixel_hell = not self.pixel_hell
        self.wave.pixel_hell = self.pixel_hell
        self.wave.pixel_scale = 4 if self.pixel_hell else 1
        self.wave.invalidate()
        for pnl in getattr(self, "panels", []):
            pnl.pixel_hell = self.pixel_hell
            pnl.update()

    def play_prev(self):
        if not self.playlist_paths:
            return
        if self.current_index > 0:
            self.play_index(self.current_index - 1)
        elif self.engine.has_pcm:
            self._seek_to(0.0)

    def play_next(self):
        if self.current_index + 1 < len(self.playlist_paths):
            self.play_index(self.current_index + 1)

    def _seek_to(self, t):
        if self.pcm is None:
            return
        dur = self.engine.duration
        self.engine.seek(min(max(0.0, t), max(0.0, dur - 0.01)))
        self._dirty_frames = True

    def seek_relative(self, dt):
        if self.pcm is None:
            return
        self._seek_to(self.engine.position() + dt)

    def _on_seek_fraction(self, frac):
        if self.pcm is None:
            return
        self._seek_to(frac * self.engine.duration)

    def _on_scrub(self, frac):
        if self.pcm is None:
            return
        self.lbl_elapsed.setText(fmt_time(frac * self.engine.duration))

    def _on_wave_seek(self, t):
        self._seek_to(t)
        self.wave.follow = True

    # ------------------------------------------------------------------ waveform / BPM
    def waveform_zoom_in(self):
        self.wave.zoom_in()

    def waveform_zoom_out(self):
        self.wave.zoom_out()

    def waveform_zoom_fit(self):
        self.wave.zoom_fit()

    def _edit_grid(self):
        if self.analysis is None:
            return
        # Popup minimalista: solo flechas para mover la grilla.
        if getattr(self, "_grid_popup", None) is not None:
            try:
                self._grid_popup.close()
            except Exception:
                pass
        pop = QFrame(self, Qt.WindowType.Popup)
        pop.setObjectName("gridPopup")
        pop.setStyleSheet("QFrame#gridPopup { background:#0e0e15; border:1px solid #262636; border-radius:8px; }")
        layout = QHBoxLayout(pop)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        def nudge(delta_beats):
            a = self.analysis
            if a is None or not a.beat_period:
                return
            delta = delta_beats * a.beat_period
            a.beat_origin = (a.beat_origin + delta) % a.beat_period
            a._rebuild_beats()
            self.wave.invalidate()

        b1 = QToolButton(); b1.setText("◀")
        b1.setToolTip("Mover grilla -0.020 beat")
        b1.clicked.connect(lambda: nudge(-0.020))
        b2 = QToolButton(); b2.setText("▶")
        b2.setToolTip("Mover grilla +0.020 beat")
        b2.clicked.connect(lambda: nudge(0.020))
        b3 = QToolButton(); b3.setText("◀◀")
        b3.setToolTip("Mover grilla -0.100 beat")
        b3.clicked.connect(lambda: nudge(-0.100))
        b4 = QToolButton(); b4.setText("▶▶")
        b4.setToolTip("Mover grilla +0.100 beat")
        b4.clicked.connect(lambda: nudge(0.100))
        for b in (b1, b2, b3, b4):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            layout.addWidget(b)

        # Enter aplica (ya aplicado) y cierra el popup.
        from PySide6.QtGui import QShortcut, QKeySequence
        sc = QShortcut(QKeySequence("Return"), pop)
        sc.activated.connect(pop.close)
        sc2 = QShortcut(QKeySequence("Enter"), pop)
        sc2.activated.connect(pop.close)

        pop.adjustSize()
        pos = self.btn_grid.mapToGlobal(self.btn_grid.rect().bottomLeft())
        pop.move(pos)
        self._grid_popup = pop
        pop.show()

    def _nudge_grid(self, direction):
        a = self.analysis
        if a is None or not a.beat_period:
            return
        step = a.beat_period / 8.0
        a.beat_origin = (a.beat_origin + direction * step) % a.beat_period
        a._rebuild_beats()
        self.wave.invalidate()

    def _adjust_grid_dialog(self):
        if self.analysis is None:
            return
        a = self.analysis
        bpm, ok = QInputDialog.getDouble(
            self, "Editar grilla", "BPM de la grilla:", a.bpm or 120.0, 1.0, 400.0, 2)
        if not ok:
            return
        offset, ok2 = QInputDialog.getDouble(
            self, "Editar grilla", "Offset de beat (s):", float(a.beat_origin),
            0.0, max(0.01, a.duration), 3)
        if not ok2:
            return
        a.set_bpm(bpm)
        if a.beat_period:
            a.beat_origin = offset % a.beat_period
        a._rebuild_beats()
        self._refresh_music_header()
        self.wave.invalidate()

    def toggle_bpm(self):
        if self.analysis is None or not self.analysis.bpm:
            return
        self.analysis.toggle_bpm()
        self._refresh_music_header()
        self.wave.invalidate()

    # ------------------------------------------------------------------ video
    _VIDEO_W = 1280

    _VIDEO_DEFAULT_H = {"label": 90, "artwork": 480, "meters": 240,
                       "waveform": 320}

    def _video_widget(self, key):
        return {"label": getattr(self, "header", None),
                "artwork": getattr(self, "cover", None),
                "meters": getattr(self, "meter_split", None),
                "waveform": getattr(self, "wave", None)}.get(key)

    def _video_block_height(self, key):
        # La altura de cada bloque se ajusta al tamano real del widget,
        # conservando su proporcion respecto al ancho de captura (1280 px).
        wgt = self._video_widget(key)
        if wgt is None:
            return self._VIDEO_DEFAULT_H.get(key, 240)
        scale = self.video_resolution / max(100, float(wgt.width() or 1))
        h = int(round(float(wgt.height() or 1) * scale))
        if key == "artwork":
            # La portada se recorta a un cuadrado centrado.
            side = min(self.video_resolution, max(80, h))
            return side
        return max(40, h)

    def _video_selection(self):
        sel = [k for k in ("label", "artwork", "meters", "waveform")
               if k == "waveform" or self.video_record_flags.get(k, False)]
        if "waveform" not in sel:
            sel.append("waveform")
        # Mantener el orden canonico.
        return [k for k in ("label", "artwork", "meters", "waveform") if k in sel]

    def _video_size(self):
        sel = self._video_selection()
        h = sum(self._video_block_height(k) for k in sel)
        if h < 40:
            h = self._video_block_height("waveform")
        if h % 2:
            h += 1
        return self.video_resolution, h

    def _update_video_aspect(self, *args):
        w, h = self._video_size()
        ratio = w / float(h)
        self.video_aspect.setText(f"Aspecto del video: {w}×{h}  ({ratio:.2f}:1)")

    def _set_video_flag(self, key, checked):
        self.video_record_flags[key] = bool(checked)
        self._update_video_aspect()

    def _set_video_resolution(self, w):
        self.video_resolution = int(w)
        for val, act in getattr(self, "_video_res_actions", []):
            act.setChecked(val == self.video_resolution)
        self._update_video_aspect()

    def _settings_path(self):
        if not getattr(self, "cache_dir", None):
            return None
        return os.path.join(self.cache_dir, "settings.json")

    def _load_settings(self):
        p = self._settings_path()
        if not p or not os.path.isfile(p):
            return
        try:
            import json
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return
        vd = data.get("video_dir")
        if isinstance(vd, str) and os.path.isdir(vd):
            self.video_dir = vd

    def _save_settings(self):
        p = self._settings_path()
        if not p:
            return
        try:
            import json
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"video_dir": self.video_dir}, f)
        except Exception:
            pass

    def _choose_video_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta para guardar videos",
                                             self.video_dir or os.path.expanduser("~"))
        if d:
            self.video_dir = d
            self._save_settings()

    def _compose_video_frame(self):
        W, H = self._video_size()
        # Los medidores se capturan en cada fotograma para que no se vean
        # a 15 fps en el video.
        pm = QPixmap(W, H)
        pm.fill(QColor("#060609"))
        p = QPainter(pm)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        y = 0
        for key in self._video_selection():
            bh = self._video_block_height(key)
            if key == "label":
                # Cachear el header; solo re-capturar si cambio el texto de tiempo.
                cur_txt = getattr(self.header, "time_text", "")
                if (getattr(self, "_rec_header_src", None) is None or
                        getattr(self, "_rec_header_text", None) != cur_txt):
                    self._rec_header_src = self.header.grab()
                    self._rec_header_text = cur_txt
                src = self._rec_header_src
                p.drawPixmap(QRectF(0, y, W, bh), src, QRectF(src.rect()))
            elif key == "artwork":
                side = int(min(W, bh))
                x = (W - side) // 2
                if getattr(self, "_rec_cover_src", None) is None:
                    self._rec_cover_src = self.cover.grab()
                src = self._rec_cover_src
                sw, sh = max(1, src.width()), max(1, src.height())
                if sw >= sh:
                    crop = QRectF((sw - sh) / 2.0, 0, sh, sh)
                else:
                    crop = QRectF(0, (sh - sw) / 2.0, sw, sw)
                p.drawPixmap(QRectF(x, y, side, side), src, crop)
            elif key == "meters":
                self._rec_meters_src = self.meter_split.grab()
                src = self._rec_meters_src
                p.drawPixmap(QRectF(0, y, W, bh), src, QRectF(src.rect()))
            elif key == "waveform":
                # grab() repinta el widget (pixmap cacheado + playhead); no
                # hace falta un repaint() extra antes.
                src = self.wave.grab()
                p.drawPixmap(QRectF(0, y, W, bh), src, QRectF(src.rect()))
            y += bh
        p.end()
        return pm

    def _prepare_recording(self):
        """Analiza la pista al zoom actual antes de grabar. La barra de
        progreso muestra el avance real de este analisis."""
        from PySide6.QtWidgets import QApplication
        # Esperar brevemente si el analisis de la pista aun no esta listo.
        t0 = time.time()
        while self.pcm is not None and self.analysis is None:
            if getattr(self, "_rec_cancel_prep", False):
                return False
            if time.time() - t0 > 10.0:
                break
            QApplication.processEvents()
            time.sleep(0.02)
        token = self._token
        pcm = self.pcm
        if pcm is None or self.analysis is None:
            QApplication.processEvents()
            return not getattr(self, "_rec_cancel_prep", False)

        def progress(frac):
            if getattr(self, "_rec_cancel_prep", False):
                return
            v = int(max(0.0, min(1.0, frac)) * 100)
            if v > self.rec_progress.value():
                self.rec_progress.setValue(v)
                QApplication.processEvents()

        def keep_going():
            return (not getattr(self, "_rec_cancel_prep", False)
                    and token == self._token and self.analysis is not None
                    and self.pcm is pcm)

        try:
            self.wave.precompute_columns(on_progress=progress,
                                         should_continue=keep_going)
        except Exception:
            pass
        if getattr(self, "_rec_cancel_prep", False):
            return False
        self.rec_progress.setValue(100)
        QApplication.processEvents()
        try:
            self.wave.repaint()
        except Exception:
            pass
        return True

    def toggle_record(self):
        if getattr(self, "_rec_preparing", False):
            self._rec_cancel_prep = True
            return
        if self._recorder is not None:
            self._stop_recording()
            return
        if not self._video_selection():
            QMessageBox.information(
                self, APP_NAME,
                                "Selecciona al menos una ventana para grabar: Label, Artwork, Meters o Waveform.")
            return

        d = (self.video_dir or os.path.expanduser("~")).strip()

        if not d:
            d = os.path.expanduser("~")
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            d = os.path.expanduser("~")
            try:
                os.makedirs(d, exist_ok=True)
            except Exception:
                pass
        if not os.path.isdir(d):
            d = os.path.expanduser("~")
        # Nombre: ARTISTA_PISTA_DD-MM-AAAA_HH-MM-SS.mp4 (caracteres seguros).
        def _safe(s):
            s = (s or "").strip()
            for ch in '<>:"/\\|?*':
                s = s.replace(ch, "")
            # Eliminar caracteres de control y puntos/espacios finales (invalidos en Windows).
            s = "".join(c for c in s if c >= " " and c not in '\\/:*?"<>|')
            s = s.strip(". ")
            return "_".join(s.split()) or "X-Player"

        artist = _safe((self.meta or {}).get("artist")) if getattr(self, "meta", None) else "X-Player"
        title = _safe((self.meta or {}).get("title")) if getattr(self, "meta", None) else "track"
        if not artist or artist == "Desconocido":
            artist = "X-Player"
        if not title:
            title = "track"
        stamp = time.strftime("%d-%m-%Y_%H-%M-%S")
        name = f"{artist}_{title}_{stamp}.mp4"
        path = os.path.normpath(os.path.join(d, name))

        W, H = self._video_size()
        has_audio = self.pcm is not None
        # Preparacion: analizar la pista al zoom actual antes de grabar,
        # con la barra de progreso mostrando el avance real.
        from PySide6.QtWidgets import QApplication
        self._rec_cancel_prep = False
        self._rec_preparing = True
        self.btn_record.setIcon(QIcon(make_pixmap("stop", 30, "#ff3b4a")))
        self.btn_record.setToolTip("Cancelar preparación")
        self.video_status.setText("Analizando pista…")
        self.rec_progress.show()
        self.rec_progress.setValue(0)
        QApplication.processEvents()
        try:
            ready = self._prepare_recording()
        finally:
            self._rec_preparing = False
        if not ready:
            self.rec_progress.hide()
            self.btn_record.setIcon(QIcon(make_pixmap("record", 30, "#ff3b4a")))
            self.btn_record.setToolTip("Grabar video")
            self.video_status.setText("Grabación cancelada.")
            return

        rec = VideoRecorder(path, W, H, fps=30, audio_sr=self.sr,
                           has_audio=has_audio)
        try:
            rec.start()
        except Exception as exc:
            self.rec_progress.hide()
            self.btn_record.setIcon(QIcon(make_pixmap("record", 30, "#ff3b4a")))
            self.btn_record.setToolTip("Grabar video")
            QMessageBox.warning(self, APP_NAME,
                                f"No se pudo iniciar la grabación:\n\n{exc}")
            return
        self._recorder = rec
        self._rec_path = path
        self._rec_pcm = self.pcm
        self._rec_last_frame = None
        self._rec_eof = False
        # No se fuerza el zoom: la grabacion debe ser fiel a lo que se ve,
        # incluso en el maximo de zoom.
        try:
            self.wave.follow = True
        except Exception:
            pass
        # Desactivar el recolector de basura durante la grabacion para evitar
        # pausas de ~100 ms que rompen los 30 fps.
        try:
            import gc as _gc
            _gc.disable()
            self._gc_was_enabled = True
        except Exception:
            self._gc_was_enabled = False
        self.btn_record.setToolTip("Detener grabación de video")
        self.video_status.setText(f"Grabando… → {path}")
        self._rec_meters_counter = 0
        self._rec_meters_src = None
        self._rec_header_src = None
        self._rec_header_text = None
        self._rec_cover_src = None
        # Pre-calentamiento breve de los widgets antes de capturar.
        try:
            self.wave._ensure_pix()
            self.wave.repaint()
            self.header.repaint()
            self.cover.repaint()
            self.meter_split.repaint()
        except Exception:
            pass
        # Posicion de audio desde la que se graba (capturada despues del
        # pre-calentamiento para evitar desfase por el render inicial).
        self._rec_audio_pos = int(self.engine.position() * self.sr) if self.pcm is not None else 0
        self._rec_playhead_smooth = self.engine.position() if self.pcm is not None else 0.0
        if self.pcm is not None:
            n = len(self.pcm)
            self._rec_audio_pos = max(0, min(self._rec_audio_pos, n))
        self._rec_audio_start = self._rec_audio_pos
        self.rec_progress.setValue(100)
        QApplication.processEvents()
        self.rec_progress.hide()
        self.lbl_rec_time.setText("DONE")
        QApplication.processEvents()
        # Iniciar el timer tras un breve instante para que se vea DONE.
        from PySide6.QtCore import QTimer
        QTimer.singleShot(400, self._start_rec_timer)

    def _start_rec_timer(self):
        self._rec_start_time = time.time()
        # Reajustar el origen de audio/playhead tras el pre-calentamiento,
        # para no incluir los ~400 ms previos en el audio grabado.
        self._rec_start_playhead = self.engine.position() if self.pcm is not None else 0.0
        self._rec_playhead_smooth = self._rec_start_playhead
        if self.pcm is not None:
            n = len(self.pcm)
            self._rec_audio_pos = max(0, min(int(self._rec_start_playhead * self.sr), n))
        else:
            self._rec_audio_pos = 0
        self.lbl_rec_time.setText("00:00")
        self._rec_timer.start(33)

    def _record_tick(self):
        rec = self._recorder
        if rec is None:
            return
        # Detener si la pista cambio o termino (evita cola de frames congelados).
        if getattr(self, "_rec_eof", False):
            self._rec_eof = False
            self._stop_recording()
            return
        if self.pcm is None or getattr(self, "_rec_pcm", None) is not self.pcm:
            self._stop_recording()
            return
        # La pausa no se graba: simplemente no se captura cuadro ni audio.
        if not self.engine.playing:
            return
        # Sincronizar el playhead con la posicion real del audio, para que
        # el video no se desfase del sonido.
        try:
            self.wave.follow = True
            playhead = self.engine.position()
            dur = self.engine.duration
            if dur and dur > 0 and playhead > dur:
                playhead = dur
            # Suavizado ligero sin adelantarse al audio.
            prev = getattr(self, "_rec_playhead_smooth", playhead)
            smooth = prev * 0.7 + playhead * 0.3
            if smooth > playhead:
                smooth = playhead
            self._rec_playhead_smooth = smooth
            self.wave.set_playhead(smooth)
        except Exception:
            pass
        # Contador de tiempo de grabacion.
        try:
            elapsed = time.time() - getattr(self, "_rec_start_time", time.time())
            m = int(elapsed // 60)
            s = int(elapsed - m * 60)
            self.lbl_rec_time.setText(f"{m:02d}:{s:02d}")
        except Exception:
            pass
        try:
            pm = self._compose_video_frame()
            img = pm.toImage().convertToFormat(QImage.Format.Format_RGB888)
            w, h = img.width(), img.height()
            bpl = img.bytesPerLine()
            arr = np.frombuffer(img.constBits(), dtype=np.uint8).reshape(h, bpl)[:, :w * 3].reshape(h, w, 3)

            self._rec_last_frame = np.array(arr, dtype=np.uint8, copy=True)

            # Tiempo de video relativo al inicio de la grabacion (no al
            # minuto de la canción), para que coincida con el audio.
            start_ph = getattr(self, "_rec_start_playhead", 0.0)
            pts = getattr(self, "_rec_playhead_smooth", self.engine.position()) - start_ph
            if pts < 0:
                pts = 0.0
            rec.write_rgb(arr, pts)

            # Audio: capturar el tramo de PCM que corresponde al avance de reproduccion.
            if self.pcm is not None:
                try:
                    pos = int(self.engine.position() * self.sr)
                    n = len(self.pcm)
                    pos = max(0, min(pos, n))
                    start = getattr(self, "_rec_audio_pos", 0)
                    # Si hubo seek o un hueco grande, reiniciar el origen de audio
                    # para no acumular un tramo incorrecto.
                    if pos < start or (pos - start) > int(self.sr * 1.0):
                        self._rec_audio_pos = pos
                    else:
                        if pos > start:
                            chunk = self.pcm[start:pos]
                            rec.write_audio(chunk)
                        self._rec_audio_pos = pos
                except Exception:
                    pass
        except Exception as exc:
            self._stop_recording(error=str(exc))
            return
        if rec._error:
            self._stop_recording(error=rec._error)

    def _stop_recording(self, error=None):
        self._rec_timer.stop()
        # Reactivar el recolector de basura.
        try:
            if getattr(self, "_gc_was_enabled", False):
                import gc as _gc
                _gc.enable()
        except Exception:
            pass
        rec = self._recorder
        self._recorder = None
        path = self._rec_path
        frames = rec.frames if rec is not None else 0
        err = error or (rec._error if rec is not None else None)
                # No rellenar con el ultimo frame: evita que el video se congele
        # varios segundos al final. La duracion del video queda determinada
        # por los fotogramas realmente capturados.
        pass
        if rec is not None:
            rec.close()
        self.btn_record.setIcon(QIcon(make_pixmap("record", 30, "#ff3b4a")))
        self.btn_record.setToolTip("Grabar video")
        try:
            self.lbl_rec_time.setText("00:00")
        except Exception:
            pass
        if err:
            self.video_status.setText(f"Error al grabar: {err}")
            QMessageBox.warning(self, APP_NAME,
                                f"La grabación terminó con un error:\n\n{err}")
        else:
            self.video_status.setText(f"Video guardado: {path}  ({frames} cuadros)")

    # ------------------------------------------------------------------ volumen
    def _on_volume(self, v):
        # Curva exponencial para que el cambio de volumen se note mas.
        self.engine.set_volume((v / 100.0) ** 2)
        self.lbl_vol.setText(f"{int(v)}%")

    def toggle_mute(self):
        self._muted = not self._muted
        self.engine.set_muted(self._muted)
        name = "mute" if self._muted else "volume"
        color = "#ff2d95" if self._muted else "#e6e6f0"
        self.btn_mute.setIcon(QIcon(make_pixmap(name, 30, color)))

    # ------------------------------------------------------------------ lista / vistas
    def _toggle_playlist(self, checked):
        self.playlist_dock.setVisible(bool(checked) if checked else not self.playlist_dock.isVisible())

    def _toggle_panel(self, panel, visible):
        panel.setVisible(bool(visible))
        if hasattr(self, "act_panels"):
            for p, act in self.act_panels.items():
                if p is panel:
                    act.setChecked(bool(visible))

    def _on_dock_visibility(self, visible):
        if hasattr(self, "act_playlist"):
            self.act_playlist.setChecked(bool(visible))

    def _on_playlist_activated(self, item):
        row = self.playlist.row(item)
        if row >= 0:
            self.play_index(row)

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def show_about(self):
        QMessageBox.about(
            self, f"Acerca de {APP_NAME}",
            f"<h3>{APP_NAME} {__version__}</h3>"
            "<p>Reproductor de música local con waveform estilo Serato y visualizaciones "
            "de audio estilo MiniMeters.</p>"
            f"<p><b>Autor:</b> {AUTHOR}</p>"
            "<p>Interfaz inspirada en Media Player Classic - Home Cinema (MPC-HC).<br>"
            "Decodificación con FFmpeg (PyAV). Código original.</p>")

    # ------------------------------------------------------------------ drag & drop
    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            for u in ev.mimeData().urls():
                if u.isLocalFile():
                    ev.acceptProposedAction()
                    return

    def dropEvent(self, ev):
        files = []
        for u in ev.mimeData().urls():
            if not u.isLocalFile():
                continue
            p = u.toLocalFile()
            if os.path.isdir(p):
                try:
                    for name in sorted(os.listdir(p)):
                        q = os.path.join(p, name)
                        if os.path.isfile(q) and is_audio_file(q):
                            files.append(q)
                except Exception:
                    pass
            elif is_audio_file(p):
                files.append(p)
        if files:
            self.add_files(files, play_first=True)

    def keyPressEvent(self, ev):
        # Respaldo por si el atajo no coincide (p. ej. Shift+"=" en Windows).
        k = ev.key()
        if k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.waveform_zoom_in()
            ev.accept()
            return
        if k == Qt.Key.Key_Minus:
            self.waveform_zoom_out()
            ev.accept()
            return
        if k == Qt.Key.Key_C:
            self._toggle_pixel_hell()
            ev.accept()
            return
        super().keyPressEvent(ev)

    def closeEvent(self, ev):
        if self._recorder is not None:
            self._stop_recording()
        self._timer.stop()
        self.engine.shutdown()
        super().closeEvent(ev)
