<p align="center">
  <img src="xplayerlogox.png" alt="X-PLAYER" width="160">
</p>

<h1 align="center">X-PLAYER</h1>

[Versión en español](README.md)

<p align="center">
  <strong>Local audio player with a Serato-style waveform, BPM, Camelot KEY, MiniMeters-style panels and a video recorder with audio.</strong>
</p>

<p align="center">
  <img src="docs/screenshots/main.png" alt="X-PLAYER" width="900">
</p>

## What is it?

X-PLAYER is a local audio player for Windows and macOS, made for people who make music and for people who like to look at it as much as listen to it.

It was born from something very simple: I am a musician and I wanted to create content for my social media showing my own songs with a waveform, meters and the cover artwork, like the videos that circulate everywhere. The options I found were Serato or Rekordbox, which are DJ programs, heavy and full of things I didn't need, or MiniMeters, which shows the meters but does not play or record. So I built the tool I was missing: a simple, lightweight player that brings everything together in one place.

You open a folder, play a song and X-PLAYER draws its waveform in Serato style, detects its BPM and KEY, shows you the audio panels and, if you want, records it all as a video with sound ready to upload to your social media. Everything runs on your computer: there are no accounts, no cloud, and your music never leaves your machine.

## Features

- **Serato-style waveform**: four styles (classic, red, violet and minimalist), with zoom, a 0 to 100 scale, a playhead, and a waveform overview with a window for navigating through the song.
- **BPM and KEY detection**: automatic analysis with a beatgrid aligned to the transients, Camelot notation with colors, and manual editing (BPM ×2 and ÷2, tap tempo, shift the grid by 1 beat, move the offset by ±10 ms, change the KEY). The analysis is saved in a local database so it does not have to be repeated.
- **HUMAN MODE**: a mode that lets you move the BPM, KEY and beatgrid freely, like a DJ program, to match the waveform exactly as you want it.
- **MiniMeters-style panels**: Peak, RMS, LUFS (integrated, short-term and momentary), spectrum (FFT), spectrogram, stereo width, goniometer, correlation and more. The panels are floating and can be arranged however you like.
- **Video recorder with audio**: record the waveform, the label, the artwork and the meters in MP4 with sound. Resolution of 1280, 1920 or 2048 px wide, 30 fps. The waveform is always recorded; Label, Artwork and Meters can be turned on or off.
- **Library**: open a folder or drag your songs onto the window; X-PLAYER lists them with their cover, title and artist, and remembers the last folder.
- **Playback**: play, pause, stop, previous, next, seek, volume, mute, loop and repeat.
- **Customization**: dark and light themes, waveform styles, accent colors, and a configurable layout of panels and sections.

## Screenshots

| Classic waveform | Red waveform |
|---|---|
| ![Classic waveform](docs/screenshots/waveform-clasico.png) | ![Red waveform](docs/screenshots/waveform-rojo.png) |

| Violet waveform | Minimalist waveform |
|---|---|
| ![Violet waveform](docs/screenshots/waveform-violeta.png) | ![Minimalist waveform](docs/screenshots/waveform-minimalista.png) |

| MiniMeters-style panels | Player |
|---|---|
| ![MiniMeters-style panels](docs/screenshots/paneles.png) | ![Player](docs/screenshots/player.png) |

| Player in red | Player in gray |
|---|---|
| ![Player in red](docs/screenshots/player-rojo.png) | ![Player in gray](docs/screenshots/player-gris.png) |

## Download and installation

Download the latest version from the [Releases](https://github.com/cxbxcore/X-Player/releases) section of this repository.

### Windows

1. Download the portable `.zip` file from Releases.
2. Unzip it wherever you like (for example, on your Desktop or in Documents).
3. Open the folder and run `X-Player.exe`.
4. If Windows shows the SmartScreen warning because the application is not digitally signed, click **More info** and then **Run anyway**.

It does not need to be installed: it is a portable version, so you can even carry it on a USB drive. If you prefer, there is also an installer in Releases.

### macOS

1. Download the `.zip` file for your Mac from Releases: `arm64` for Apple Silicon (M1, M2, M3...) or `x64` for Intel.
2. Unzip it and drag `X-Player.app` to your Applications folder.
3. The first time, macOS may block the application because it is not signed with an Apple certificate. Right-click (or Control-click) on the app and choose **Open**, then confirm.
4. If it still doesn't open, open Terminal and run:

```bash
xattr -dr com.apple.quarantine /Applications/X-Player.app
```

Then try opening it again.

## Requirements

- **Windows**: Windows 10 or 11 (64-bit).
- **macOS**: macOS 12 (Monterey) or later, Apple Silicon or Intel depending on the version you download.
- **From source**: Python 3.12 or later and the dependencies in `requirements.txt`.

## Supported formats

WAV, MP3, FLAC, OGG, M4A, AAC, AIFF, WMA, OPUS, AMR, AWB, DVF, M4B, M4P, MMF, MP2, MPGA, RA, RM, VOC, VOX, 8SVX and CDA.

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` | Play / Pause |
| `S` | Stop |
| `R` | Restart the song |
| `X` | Next |
| `Z` | Previous |
| `B` | Loop |
| `Ctrl+O` | Open a file |
| `Ctrl+L` | Open a folder |
| `Ctrl+D` | Open the editor |
| `←` / `→` | Back / forward 5 seconds |
| `↑` / `↓` | Volume up / down |

## Quick start

1. Open X-PLAYER.
2. Click **Open folder** or drag your songs onto the window.
3. Double-click a song in the list to play it.
4. Wait a few seconds while the BPM, KEY and waveform are analyzed.
5. If you want to record a video, open the recorder, choose the resolution and what you want to show, and press record.

## Build from source

```bash
# 1. Clone the repository
git clone https://github.com/cxbxcore/X-Player.git
cd X-Player

# 2. Create and activate the virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1   # Windows (PowerShell)
source .venv/bin/activate      # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run it
python xplayer_launcher.py
```

### Create the executable

```bash
# Windows
pyinstaller --noconfirm --clean --windowed --name X-Player --icon xplayer.ico xplayer_launcher.py

# macOS
pyinstaller --noconfirm --clean --windowed --name X-Player xplayer_launcher.py
```

The result is left in the `dist/` folder. On Windows, the installer is created with Inno Setup using the `installer.iss` file in the root of the project.

### Build for macOS

The macOS versions are built automatically with GitHub Actions when a version tag is published, for both Apple Silicon and Intel, and are uploaded to Releases.

## Project structure

```
X-Player/
├── xplayer/                  # Application code
│   ├── core/                 # Player engine, BPM/KEY analysis and recorder
│   ├── ui/                   # Interface: window, waveform and panels
│   └── utils/                # Utilities
├── build_tools/              # Packaging scripts and tools
├── docs/
│   └── screenshots/          # Images for this README
├── xplayer_launcher.py       # Entry point
├── installer.iss             # Windows installer (Inno Setup)
├── requirements.txt          # Python dependencies
└── README.md
```

## Technologies

- [Python](https://www.python.org/)
- [PySide6](https://doc.qt.io/qtforpython-6/) for the interface
- [PyAV](https://pyav.org/) for audio and video
- [NumPy](https://numpy.org/) and [SciPy](https://scipy.org/) for analysis
- [Pillow](https://python-pillow.org/) for images
- [mutagen](https://mutagen.readthedocs.io/) for metadata
- [pyKeyFinder](https://github.com/andreacm/pyKeyFinder) for key detection
- [PyInstaller](https://pyinstaller.org/) and [Inno Setup](https://jrsoftware.org/isinfo.php) for packaging
- [GitHub Actions](https://github.com/features/actions) for macOS builds

## Known issues

- The Windows and macOS applications are not digitally signed, so the system may show warnings the first time you open them (see installation).
- BPM and KEY analysis may be inaccurate on some songs. It can be corrected manually from the editor and is saved in the local database.
- On macOS, video recording may depend on the codecs available on the system.

## Frequently asked questions

### Why do Windows or Mac warn that the app is not signed? Is it safe?

The application is completely safe. The warning appears because it is not digitally signed, not because there is anything bad about it.

### Is it free and will it stay free?

Yes, it is open source.

### How is it different from Serato, Rekordbox or MiniMeters?

Serato and Rekordbox are DJ programs. X-PLAYER is a simple, straightforward player, so that it doesn't use so much RAM. MiniMeters helps you when you want to see the meters while playing in another program, for example while using FL Studio, Ableton or any DAW. X-PLAYER already brings everything together: if you only want to see your music or record it, X-PLAYER is what you need. They are two alternatives.

### Can I record only the waveform?

Yes. You can select whether or not to record the label area, the artwork area and the meters. For now the waveform is the only one that cannot be turned off; the others can be turned on or off at will.

### What do I do if the BPM or the key are analyzed incorrectly?

The instructions on how to edit them are right there. If the program doesn't detect the key you worked on your song in, or the BPM, correctly, you edit it and it's ready.

### Will there be an Android version? And iOS?

Yes, there will be an Android version, and I will look for a way to make it possible on iOS too.

### Can I use the videos I record for my social media, even if the music is by another artist?

Yes. In fact, I had the idea of creating this program to make it easier for me to make content, the videos and everything, whatever the music may be, because there are people who like to make content doing tops, using meters, waveforms and more.

### Does the program upload my music anywhere?

No, it is entirely local.

### Can I modify the program and share my version?

Yes, and I would like you to send me the new versions to see what other ideas you are adding to it.

### I found a bug, where do I report it?

In the Issues section on GitHub.

## From an artist for artists

X-PLAYER is not a product from a big company: it is a tool made by a musician, for musicians, DJs, producers and creators who want to show their music in a different way.

If you use it to record your videos, to look at your songs or simply to enjoy your library, it has already fulfilled its purpose. And if you have ideas to improve it, they are welcome.

## Platforms

- **Windows**: ready and available in Releases (portable version and installer).
- **macOS**: available in Releases for Apple Silicon and Intel.
- **Android**: in development. The reduced Android version is coming before New Year.
- **iOS**: a possible future version, with no dates promised.

## License

This project is under the MIT License. See the [LICENSE](LICENSE) file for more details.

## Author

Made by **CXB & Dark Lord Releases**.

- Instagram: https://instagram.com/cxb.core
- SoundCloud: https://soundcloud.com/cxbxcore
- Spotify: https://open.spotify.com/artist/5gcwcJitEUrfcz32kiSyIp
- Linktree: https://linktr.ee/cxbxcore
- TikTok: https://tiktok.com/@cxbxcore
- X: https://twitter.com/Iamcxb
- YouTube: https://www.youtube.com/@cxbxcore
- Discord: https://discord.gg/AdPUXS4cKF

Support the project: http://paypal.me/saul.dxsgn
