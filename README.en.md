<p align="center">
  <img src="docs/logo.png" alt="X-PLAYER" width="340">
</p>

<h1 align="center">X-PLAYER</h1>

[Versión en español](README.md) · **Current version: v1.5.0**

> **Also by CXB:** [X-PLAYER Android](https://github.com/cxbxcore/X-PLAYER-Mobile) · [X WAVEFORM](https://github.com/cxbxcore/X-WAVEFORM)

<p align="center">
  <strong>Local audio player with a Serato-style waveform, BPM, Camelot KEY, MiniMeters-style panels and a video recorder with audio. For Windows and macOS.</strong>
</p>

I am a musician, not a programmer. I don't know how to program and I didn't have the resources to pay a developer, so I made this program with artificial intelligence, as best I could, from an idea I had had for a long time: I didn't want to open MiniMeters, Serato and OBS just to record the spectrum of a song. What mattered most to me was reconstructing the waveform in Serato style, and that is the heart of X-PLAYER. The rest, the Rekordbox style, the MiniMeters-style meters and Mega Oscilloscope, is a plus. The meters are generic, they work, but they are not an exact copy of anything. It is open source because that is how it should be. Use it, improve it, make it yours.


## Screenshots and demo

![X-PLAYER on PC playing a track, with Serato-style waveform, BPM and Camelot key](assets/screenshots/x-player-pc-screenshot.png)

![X-PLAYER on PC with MiniMeters-style panels and pink waveform](assets/screenshots/x-player-pc-demo.png)

![Animated demo of X-PLAYER switching waveform styles and colors](assets/screenshots/x-player-pc-demo.gif)

## What is X-PLAYER?

X-PLAYER is a local music player for Windows and macOS, with a dark theme. It shows a detailed waveform of each song, calculates its BPM and KEY (Camelot notation), draws real-time visualizers and lets you record video of what is playing and what is seen on screen, ready to share.

> X-PLAYER is an independent project. It does not use code from Serato, MiniMeters or Rekordbox and is not affiliated with those brands; it is only inspired by their way of showing music.

## Features

- **Serato-style waveform** in five styles: Serato, Rekordbox, Oscilloscope, MiniMeters and [X WAVEFORM](https://github.com/cxbxcore/X-WAVEFORM) — the color profile included in X-PLAYER from that separate VST plugin by the same author — with zoom, beatgrid and hotcues.
- **Automatic BPM and KEY (Camelot) analysis**, with manual editing and a local database so the analysis is not repeated.
- **HUMAN MODE** to move the BPM, KEY and beatgrid freely, like a DJ program.
- **BORING HUMAN MODE**: 11 monochrome profiles (key `Z`).
- **PIXEL HELL**: pixelated visual mode (key `C`).
- **MiniMeters-style panels**: Peak, RMS, LUFS, spectrum, spectrogram, stereo width, goniometer and correlation, in floating panels.
- **Video recorder with audio**: record the waveform, the label, the artwork and the meters in MP4 with sound. Recordings are saved as `ARTISTA_PISTA_DD-MM-AAAA_HH-MM-SS.mp4`. Resolution of 1280, 1920 or 2048 px wide, 30 fps. The waveform is always recorded; Label, Artwork and Meters can be turned on or off.
- **Library** with folder browsing, search, drag and drop, album artwork and metadata.
- **Cues and hotcues**: cue points and 8 colored hotcues per track.
- **Pitch control** from 0.5x to 2x, with or without pitch lock.
- **Customization**: dark and light themes, accent colors and a configurable layout of panels and sections.
- **Update checker** on GitHub.

## Bugs fixed in v1.5.0 (compared to v1.4.2) — [release v1.5.0](https://github.com/cxbxcore/X-Player/releases/tag/v1.5.0)

- **Out-of-sync video**: video and playhead now follow the actual playback and recorded audio.
- **Freeze at the end**: the video no longer freezes on the last frame for several seconds before ending.
- **MP4 writing error**: fixed the FFmpeg/PyAV `Invalid argument ... returned 22` error caused by invalid timestamps.
- **Lagging meters**: panels now update on every cycle, with no jumps in the video.
- **Recording at extreme zoom**: the waveform is no longer rebuilt on every frame; the track is pre-analyzed before recording with a progress bar (minimum and maximum zoom).
- **Warm-up offset**: audio and playhead are re-aligned when real recording starts.
- **Invalid Windows filenames**: control characters and trailing dots or spaces are removed from the video name.
- **End of track**: recording stops by itself when the song ends, with no extra frozen frames.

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

**Windows:** download `X-Player-Setup.exe` (installer) or `X-Player.exe` (portable) from [Releases](https://github.com/cxbxcore/X-Player/releases), run it, and if SmartScreen appears choose **More info → Run anyway**. **macOS:** 1. Download the `.zip` for your processor from Releases: `X-Player-macOS-x64.zip` (Intel) or `X-Player-macOS-arm64.zip` (Apple Silicon).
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

MP3, WAV, FLAC, OGG, M4A/AAC, AIFF, WMA, OPUS, AMR, APE and more formats supported by the audio engine.

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` | Play / Pause |
| `S` | Stop |
| `R` | Record video |
| `X` | Change waveform style |
| `Z` | BORING HUMAN MODE (11 monochrome profiles) |
| `C` | PIXEL HELL |
| `B` | Next track |
| `Ctrl+O` | Open a file |
| `Ctrl+D` | Open a folder |
| `Ctrl+Shift+E` | Eject track |
| `Ctrl+L` | Show or hide the playlist |
| `←` / `→` | Back / forward 5 seconds |
| `↑` / `↓` | Volume up / down |

## Quick start

1. Open X-PLAYER and choose a folder with your music, or drag files onto the window.
2. Double-click a track to play it. The waveform is drawn and the BPM and KEY are analyzed automatically.
3. Open the panels you want (Peak, LUFS, spectrum, etc.) and arrange them to your liking.
4. To record a video, press `R` or open the recorder, choose the resolution and the elements to show, and press record. The MP4 is saved with the audio of the track.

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
├── xplayer/              # Application code
│   ├── audio/            # Decoder, engine, BPM/KEY analysis, DSP and metadata
│   ├── ui/               # Interface: window, waveform and panels
│   ├── theme.py          # Dark theme and Camelot colors · __main__.py entry point
├── build_tools/          # Packaging scripts and PyInstaller specs
├── docs/
│   └── screenshots/      # Images for this README
├── xplayer_launcher.py   # Entry point
├── installer.iss         # Windows installer (Inno Setup)
├── requirements.txt      # Python dependencies
└── README.md / README.en.md / CHANGELOG.md · LICENSE (MIT) · run.bat
```

The analysis cache and settings are saved in the user's folder (`%LOCALAPPDATA%\X-Player\cache` on Windows and `~/Library/Application Support/X-Player` on macOS).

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

- The application is not digitally signed, so Windows SmartScreen or macOS Gatekeeper may show warnings the first time (see installation).
- BPM and KEY analysis may be inaccurate on some tracks. It can be corrected manually from the editor and is saved in the local database.
- On macOS, video recording may depend on the codecs available on the system.

## Frequently asked questions

### Why do Windows or Mac warn that the app is not signed? Is it safe?

The warning appears because it is not digitally signed. Always download from this repository's Releases page.

### Is it free and will it stay free?

Yes, it is open source.

### How is it different from Serato, Rekordbox or MiniMeters?

Serato and Rekordbox are DJ programs. X-PLAYER is a simple, straightforward player, so that it doesn't use so much RAM. MiniMeters helps you when you want to see the meters while playing in another program, for example while using FL Studio, Ableton or any DAW. X-PLAYER already brings everything together: if you only want to see your music or record it, X-PLAYER is what you need. They are two alternatives.

### Can I record only the waveform?

Yes. You can select whether or not to record the label area, the artwork area and the meters. For now the waveform is the only one that cannot be turned off; the others can be turned on or off at will.

### What do I do if the BPM or the key are analyzed incorrectly?

The instructions on how to edit them are right there. If the program doesn't detect the key you worked on your song in, or the BPM, correctly, you edit it and it's ready.

### Will there be an Android version? And iOS?

Yes, there is already an installable Android version, with reduced features, in [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile). The iOS version is in development in that same repository.

### Can I use the videos I record for my social media, even if the music is by another artist?

Yes. In fact, I had the idea of creating this program to make it easier for me to make content, the videos and everything, whatever the music may be, because there are people who like to make content doing tops, using meters, waveforms and more.

### Does the program upload my music anywhere?

No, it is entirely local.

### Can I modify the program and share my version?

Yes, and I would like you to send me the new versions to see what other ideas you are adding to it.

### I found a bug, where do I report it?

In the Issues section on GitHub.

## From an artist for artists

X-PLAYER was made by an artist, for artists. It is not a product from a big company: it is a personal tool that I share because I believe it can help other musicians, DJs and creators show their music.

If you use it to record your videos, to look at your songs or simply to enjoy your library, it has already fulfilled its purpose. The code is open: clone it, study it, improve it and share your version.

## Platforms

- **Windows**: ready and available in Releases (installer and portable version).
- **macOS**: available for Intel and Apple Silicon in Releases (v1.5.0).
- **Android**: the mobile version today is the Android one, reduced, available in the [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile) repository.
- **iOS**: no version yet; it will come later to that same repository, [X-PLAYER-Mobile](https://github.com/cxbxcore/X-PLAYER-Mobile), with no dates promised.



Changelog: [CHANGELOG.md](CHANGELOG.md)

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
- YouTube: https://www.youtube.com/channel/UCDb-eTr3iWKXv0ukQEW-Azg
- Discord: https://discord.gg/AdPUXS4cKF

Support the project: https://paypal.me/saul.dxsgn
