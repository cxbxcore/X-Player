<p align="center">
  <img src="docs/logo.png" alt="X-PLAYER" width="340">
</p>

<h1 align="center">X-PLAYER</h1>

[English version](README.en.md) · **Versión actual: v1.5.0**

<p align="center">
  Reproductor de audio local para DJ y uso en escritorio, con waveform estilo Serato,<br>
  análisis de BPM y KEY Camelot, paneles tipo MiniMeters y grabador de video con audio.<br>
  <b>CXB &amp; Dark Lord Releases</b>
</p>

> **También de CXB:** [X-PLAYER Android](https://github.com/cxbxcore/X-PLAYER-Mobile) · [X WAVEFORM](https://github.com/cxbxcore/X-WAVEFORM)

---

Soy músico, no programador. No sé programar y no tenía recursos para pagarle a un desarrollador, así que hice este programa con inteligencia artificial, como mejor pude, desde una idea que tenía hace tiempo: no quería abrir MiniMeters, Serato y OBS solo para grabar el espectro de una canción. Lo que más me importaba era reconstruir el waveform al estilo de Serato, y eso es el corazón de X-PLAYER. El resto, el estilo Rekordbox, los meters tipo MiniMeters y Mega Oscilloscope, es un plus. Los meters son genéricos, funcionan, pero no son copia exacta de nada. Es código abierto porque así debe ser. Úsalo, mejóralo, hazlo tuyo.


## Capturas y demo

![X-PLAYER en PC reproduciendo una pista, con waveform estilo Serato, BPM y key Camelot](assets/screenshots/x-player-pc-screenshot.png)

![X-PLAYER en PC con paneles tipo MiniMeters y waveform rosa](assets/screenshots/x-player-pc-demo.png)

![Demo animada de X-PLAYER cambiando estilos y colores de waveform](assets/screenshots/x-player-pc-demo.gif)

## Qué es X-PLAYER

X-PLAYER es un reproductor de música local para Windows y macOS, con tema oscuro. Muestra el
waveform detallado de la pista, calcula BPM y tonalidad en formato Camelot, dibuja
visualizadores en tiempo real y permite grabar un video de lo que suena y se ve en
pantalla, listo para compartir.

> X-PLAYER es un proyecto independiente. No usa código de Serato, MiniMeters ni
> Rekordbox, y no está afiliado a ninguna de esas marcas.

## Características

- **Waveform detallado estilo Serato**: 8 bandas de frecuencia por columna de píxel,
  colores por banda (graves carmesí, medios cálidos, agudos azules y violetas) y
  paleta ajustable en `xplayer/ui/serato_waveform.json`.
- **Grid de beats**: líneas finas y dobles, sin etiquetas, con la misma opacidad.
- **5 estilos de waveform**: Serato, Rekordbox, Osciloscopio, MiniMeters y [X WAVEFORM](https://github.com/cxbxcore/X-WAVEFORM) (tecla `X`), el perfil de color incluido en X-PLAYER de ese plugin VST aparte del mismo autor.
- **BORING HUMAN MODE**: 11 perfiles de color monocromático (tecla `Z`).
- **PIXEL HELL**: aspecto pixeleado para meters y waveform (tecla `C`).
- **Análisis de pista**: BPM con detección de beats y KEY en notación Camelot,
  en un hilo aparte y con caché en disco para abrir rápido la próxima vez.
- **Paneles tipo MiniMeters**: espectrograma, osciloscopio, espectro y medidor estéreo.
  Se pueden activar o desactivar desde el menú **Ver**.
- **Metadatos y portada**: lee etiquetas del archivo. Si un MP3 no tiene portada,
  muestra el logo de X-PLAYER.
- **Lista de reproducción**: agrega archivos (`Ctrl+O`) o una carpeta completa (`Ctrl+D`); se muestra u oculta con `Ctrl+L`.
- **Instancia única**: si X-PLAYER ya está abierto y abres otra canción, se carga en
  la misma ventana.
- **Grabador de video tipo screen record**: graba en MP4 con el audio incluido.
  El waveform siempre se graba; Label, Artwork y Meters se pueden activar o desactivar.
  Resolución de 1280, 1920 o 2048 px de ancho, 30 fps.
  El archivo se guarda como `ARTISTA_PISTA_DD-MM-AAAA_HH-MM-SS.mp4` en la carpeta de Videos.
- **Atajos rápidos** para todo: ver la tabla abajo.
- **Instalador en español** para Windows, por usuario, sin permisos de administrador.
- **Corrección manual de KEY y BPM** si el análisis no es exacto.
- **Editor de grid visual** estilo Serato.
- **Ligero**: unos 140 MB de RAM en PC.

## Errores corregidos en la v1.5.0 (frente a la v1.4.2) — [release v1.5.0](https://github.com/cxbxcore/X-Player/releases/tag/v1.5.0)

- **Video desincronizado**: el video y el playhead ahora siguen la reproducción real y el audio grabado.
- **Congelamiento al final**: el video ya no congela la imagen durante varios segundos antes de terminar.
- **Error al escribir el MP4**: corregido el fallo `Invalid argument ... returned 22` de FFmpeg/PyAV causado por marcas de tiempo no válidas.
- **Lag en los meters**: los paneles se actualizan en cada ciclo, sin saltos en el video.
- **Grabación en zoom extremo**: el waveform ya no se recalcula en cada fotograma; la pista se pre-analiza antes de grabar con una barra de progreso (zoom mínimo y máximo).
- **Desfase por el pre-calentamiento**: el audio y el playhead se reajustan al empezar la grabación real.
- **Nombres de archivo inválidos en Windows**: se eliminan caracteres de control y puntos o espacios finales del nombre del video.
- **Fin de pista**: la grabación se detiene sola al terminar la canción, sin cuadros extra congelados.

## Capturas

![Vista principal de X-PLAYER](docs/screenshots/main.png)

| Waveform clásico | Waveform rojo |
|---|---|
| ![Waveform clásico](docs/screenshots/waveform-clasico.png) | ![Waveform rojo](docs/screenshots/waveform-rojo.png) |
| ![Waveform violeta](docs/screenshots/waveform-violeta.png) | ![Waveform minimalista](docs/screenshots/waveform-minimal.png) |

![Paneles MiniMeters y waveform](docs/screenshots/paneles.png)

<p align="center">
  <img src="docs/screenshots/player.png" alt="Reproductor con paneles" width="49%">
  <img src="docs/screenshots/player-rojo.png" alt="Reproductor con waveform rojo" width="49%">
</p>

<p align="center">
  <img src="docs/screenshots/player-gris.png" alt="Modo de color gris (HUMAN MODE)" width="70%">
</p>

## Descarga e instalación

### Windows

1. Descarga el instalador desde la sección **Releases** de este repositorio:
   `X-Player-Setup.exe`.
2. Ejecútalo y sigue los pasos del asistente. Se instala en tu carpeta de usuario,
   no necesita permisos de administrador.
3. Abre X-PLAYER desde el menú Inicio o desde el acceso directo del escritorio.

También existe la versión portable `X-Player.exe`, que no requiere instalación.

### macOS

1. Descarga el ZIP según tu procesador desde [Releases](https://github.com/cxbxcore/X-Player/releases): `X-Player-macOS-x64.zip` (Mac con Intel) o `X-Player-macOS-arm64.zip` (Apple Silicon).
2. Descomprime el ZIP y arrastra `X-Player.app` a la carpeta **Aplicaciones**.
3. La primera vez, haz clic derecho sobre `X-Player.app` y elige **Abrir**. Si macOS
   lo bloquea, ejecuta una vez en Terminal:
   `xattr -dr com.apple.quarantine /Applications/X-Player.app`

La app de macOS no está firmada ni notarizada, por eso aparece el aviso de Gatekeeper.

### Requisitos

- Windows 10 u 11 de 64 bits, o macOS 12 o superior (Apple Silicon o Intel).
- Tarjeta de sonido o salida de audio activa.
- Para compilar desde el código: Python 3.12 o superior.

### Formatos de audio compatibles

MP3, WAV, FLAC, OGG, OGA, OPUS, M4A, M4B, AAC, WMA, AIFF, AIF, APE, WV, MPC, MKA,
AC3 y DTS. La decodificación usa FFmpeg a través de PyAV.

## Atajos de teclado

| Tecla | Acción |
|---|---|
| `Espacio` | Reproducir / Pausa |
| `R` | Grabar / Detener video |
| `X` | Cambiar estilo de waveform |
| `Z` | BORING HUMAN MODE (11 perfiles monocromáticos) |
| `C` | PIXEL HELL |
| `B` | Alternar BPM (×2 / ÷2) |
| `←` / `→` | Retroceder / avanzar 5 segundos |
| `Ctrl+←` / `Ctrl+→` | Pista anterior / siguiente |
| `Ctrl+O` | Abrir archivo(s) |
| `Ctrl+D` | Abrir carpeta |
| `Ctrl+L` | Mostrar u ocultar la lista de reproducción |
| `Ctrl+Shift+E` | Expulsar canción |
| `+` / `=` / `-` | Zoom del waveform |
| `F11` | Pantalla completa |
| `Ctrl+Q` | Salir |

## Uso rápido

1. Abre una canción con `Ctrl+O` o arrastra archivos a la ventana.
2. Espera un momento mientras se analiza el BPM y la tonalidad. La próxima vez que
   abras esa pista, se carga desde la caché.
3. Elige el estilo de waveform con `X` y el modo de color con `Z`.
4. Pulsa `R` para empezar a grabar el video y `R` otra vez para detenerlo.
5. El video queda en tu carpeta de Videos del usuario. Puedes cambiar la carpeta
   desde el menú **Video**.

## Compilar desde el código

```bash
# 1. Clonar el repositorio
git clone https://github.com/cxbxcore/X-Player.git
cd X-Player

# 2. Crear el entorno virtual e instalar dependencias
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller

# 3. Ejecutar sin compilar
.venv\Scripts\python.exe -m xplayer
# o con run.bat
```

### Crear el ejecutable y el instalador

```bash
# Ejecutable portable (se genera en dist/X-Player.exe)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "X-Player" --icon xplayer.ico ^
  --add-data "xplayerlogox.png;." ^
  --add-data "xplayer/ui/serato_waveform.json;xplayer/ui" ^
  --collect-all av --collect-all sounddevice xplayer_launcher.py

# Instalador (requiere Inno Setup 6; se genera en dist/X-Player-Setup.exe)
build_tools\InnoSetup\ISCC.exe installer.iss
```

Para subir la versión, cambia el número en `xplayer/__init__.py` y en `installer.iss`,
compila y adjunta `dist/X-Player-Setup.exe` a un nuevo Release.

### Compilar para macOS

El `.app` de macOS se compila en un runner de macOS con GitHub Actions (el workflow
`.github/workflows/build-macos.yml`). No se puede compilar desde Windows.

- Se ejecuta a mano desde **Actions → Build macOS → Run workflow** (indica el tag del
  Release, por ejemplo `v1.5.0`), o automáticamente al subir un tag `v*`.
- Genera `X-Player-macOS-arm64.zip` (Apple Silicon) y `X-Player-macOS-x64.zip` (Intel),
  y los adjunta al Release indicado.

## Estructura del proyecto

```
X-Player/
├─ xplayer/
│  ├─ __main__.py          Inicio de la app e instancia única
│  ├─ theme.py             Tema oscuro, colores Camelot e icono
│  ├─ audio/
│  │  ├─ decoder.py        Decodificación con PyAV
│  │  ├─ engine.py         Motor de reproducción (sounddevice)
│  │  ├─ analysis.py       BPM, beats, KEY Camelot, picos y bandas
│  │  ├─ dsp.py            Procesamiento de señal
│  │  └─ metadata.py       Lectura y escritura de etiquetas y portada
│  └─ ui/
│     ├─ main_window.py    Ventana principal, menús y atajos
│     ├─ waveform.py       Waveform y modelos de color
│     ├─ serato_waveform.json  Ajustes del waveform y la paleta
│     ├─ panels.py         Espectrograma, osciloscopio, espectro, estéreo
│     ├─ recorder.py       Grabador de video MP4 con audio
│     ├─ seekbar.py        Barra de progreso
│     ├─ header.py         Encabezado
│     └─ icons.py          Iconos dibujados en código
├─ docs/                   Logo, icono y capturas de pantalla
├─ build_tools/            Utilidades para crear icono e instalar Inno Setup
├─ installer.iss           Script del instalador Inno Setup
├─ xplayer_launcher.py     Punto de entrada para PyInstaller
├─ requirements.txt        Dependencias de Python · run.bat                 · README.md / README.en.md / CHANGELOG.md · LICENSE (MIT)
```

La caché de análisis se guarda en `%LOCALAPPDATA%\X-Player\cache` en Windows y en `~/Library/Caches/X-Player/` en macOS.

## Tecnologías

- [Python](https://www.python.org/) y [PySide6](https://doc.qt.io/qtforpython-6/) para la interfaz.
- [PyAV](https://pyav.org/) (FFmpeg) para leer y escribir audio y video.
- [sounddevice](https://python-sounddevice.readthedocs.io/) para reproducir audio.
- [NumPy](https://numpy.org/) para el análisis y el waveform.
- [mutagen](https://mutagen.readthedocs.io/) para los metadatos.
- [Pillow](https://python-pillow.org/) para la utilidad que genera el icono.
- [PyInstaller](https://pyinstaller.org/) e [Inno Setup](https://jrsoftware.org/isinfo.php)
  para el ejecutable y el instalador.

## Problemas conocidos

- El primer análisis de una pista tarda unos segundos; después queda en caché.
- Si un archivo no se escucha, revisa la salida de audio seleccionada en Windows.
- La app no está firmada digitalmente, así que Windows puede mostrar un aviso al abrir
  el instalador. Elige "Más información" y "Ejecutar de todas formas".

## Preguntas frecuentes

### ¿Por qué Windows o Mac avisan que la app no está firmada? ¿Es segura?

El aviso aparece porque no está firmada digitalmente; descarga siempre desde Releases de este repositorio, no porque tenga algo malo.

### ¿Es gratis y va a seguir siendo gratis?

Sí, es de código abierto.

### ¿En qué se diferencia de Serato, Rekordbox o MiniMeters?

Serato y Rekordbox son programas de DJ. X-PLAYER es un reproductor simple y sencillo, para que no consuma tanta RAM. MiniMeters te ayuda cuando quieres ver los meters mientras reproduces en otro programa, por ejemplo mientras usas FL Studio, Ableton o cualquier DAW. X-PLAYER ya lo trae todo junto: si solo quieres ver tu música o grabarla, te sirve X-PLAYER. Son dos alternativas.

### ¿Puedo grabar solo el waveform?

Sí. Se puede seleccionar si grabar o no la zona de label, la zona de la carátula y los meters. Por el momento el waveform es el único que no se puede desactivar, los demás se activan o desactivan a voluntad.

### ¿Qué hago si el BPM o el key salen mal analizados?

Ahí están las instrucciones de cómo editarlos. Si el programa no detecta bien el key en el que trabajaste tu canción o el BPM, tú lo editas y ya queda listo.

### ¿Va a haber versión de Android? ¿Y de iOS?

Sí, ya hay una versión Android instalable, con funciones reducidas, en [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile). La versión iOS está en desarrollo en ese mismo repositorio.

### ¿Puedo usar los videos que grabo para mis redes, aunque la música sea de otro artista?

Sí. De hecho tuve la idea de crear este programa para que se me haga más fácil hacer contenido, los videos y todo, sea la música de lo que sea, porque hay gente que le gusta hacer contenido haciendo tops, usando meters, waveforms y demás.

### ¿El programa sube mi música a algún lado?

No, es enteramente local.

### ¿Puedo modificar el programa y compartir mi versión?

Sí, y quisiera que me pasen las versiones nuevas para ver qué otras ideas le están añadiendo.

### Encontré un error, ¿dónde lo reporto?

En la sección de Issues de GitHub.

## De un artista para artistas

X-PLAYER está hecho de un artista para artistas. Si quieres añadirle más cosas y herramientas, clona el repo y hazlo a tu gusto. Nomás compárteme cuando lo hagas, porque quiero ver cuánto cariño y desarrollo le dan a esta idea que tuve.

## Plataformas

- **Windows**: v1.5.0 disponible con instalador y portable en Releases.
- **macOS**: disponible para Intel y Apple Silicon en Releases (v1.5.0). Sin firmar; abrir con clic derecho la primera vez.
- **Android**: la versión móvil hoy es la de Android, reducida, disponible en el repositorio [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile).
- **iOS**: todavía sin versión; llegará después a ese mismo repositorio, [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile).



Historial de cambios: [CHANGELOG.md](CHANGELOG.md)

## Licencia

Publicado bajo la licencia MIT. Ver [LICENSE](LICENSE).

## Autor

**CXB & Dark Lord Releases**

- Instagram: https://instagram.com/cxb.core
- SoundCloud: https://soundcloud.com/cxbxcore
- Spotify: https://open.spotify.com/artist/5gcwcJitEUrfcz32kiSyIp
- Linktree: https://linktr.ee/cxbxcore
- TikTok: https://tiktok.com/@cxbxcore
- X: https://twitter.com/Iamcxb
- YouTube: https://www.youtube.com/channel/UCDb-eTr3iWKXv0ukQEW-Azg
- Discord: https://discord.gg/AdPUXS4cKF

Apoya el proyecto: https://paypal.me/saul.dxsgn
