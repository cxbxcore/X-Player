<p align="center">
  <img src="xplayerlogox.png" alt="X-PLAYER" width="160">
</p>

<h1 align="center">X-PLAYER</h1>

[Versión en español](README.md)

<p align="center">
  <strong>Local audio player with a Serato-style waveform, BPM, Camelot KEY, MiniMeters-style panels and a video recorder with audio.</strong>
</p>

X-PLAYER is a local audio player designed for DJs, producers and music lovers who want to see their music, not just hear it. It was born from the need of a musician who wanted to create content for his social media, but who didn't find the right tool: Serato and Rekordbox are heavy, complex DJ programs, and MiniMeters shows the meters but doesn't play or record. X-PLAYER brings everything together in a single, lightweight application: it plays your local library, draws a Serato-style waveform, detects BPM and KEY, shows professional audio meters and lets you record videos with audio ready to share.

Everything runs locally, with no cloud and no accounts. Your music never leaves your computer.

## Features

- **Serato-style waveform**: zoomable waveform in three styles (violet, green and minimalist) with beatgrid, hotcues and a beat counter.
- **BPM and KEY analysis**: automatic detection of tempo and key in Camelot notation, with manual editing and saving of the analysis in a local database.
- **MiniMeters-style panels**: Peak, RMS, LUFS, spectrum, spectrogram, stereo width, goniometer and correlation, in floating panels that you can arrange however you like.
- **Video recorder with audio**: record the waveform, the artwork, the label and the meters in MP4, with a resolution of 1280, 1920 or 2048 px wide, 30 fps.
- **Library**: folder browser with search, drag and drop, album artwork and metadata reading (title, artist, album, genre).
- **Cues and hotcues**: cue points and 8 colored hotcues per track, saved in the database.
- **Pitch control**: speed control from 0.5x to 2x without changing the pitch, or with pitch lock.
- **Customization**: themes (dark, light, violet, green), accent colors, waveform styles and a customizable layout of panels and sections.
- **Update checker**: checks whether there is a new version on GitHub and shows you the changelog.

## Screenshots

| Violet waveform | Minimalist waveform |
| --- | --- |
| ![Violet waveform](docs/screenshots/waveform-violeta.png) | ![Minimalist waveform](docs/screenshots/waveform-minimalista.png) |

| MiniMeters-style panels | Video recorder |
| --- | --- |
| ![MiniMeters-style panels](docs/screenshots/paneles-minimeters.png) | ![Video recorder](docs/screenshots/grabador-video.png) |

## Download and installation

Download the latest version from the [Releases](https://github.com/cxbxcore/X-Player/releases) section.

### Windows

1. Download `X-Player-Setup.exe` from Releases.
2. Run the installer and follow the steps. It installs like any program, with shortcuts on the Desktop and in the Start menu.
3. If Windows shows the SmartScreen warning because the application is not digitally signed, click **More info** and then **Run anyway**.

### macOS

1. Download `X-Player-macOS.zip` from Releases.
2. Unzip it and drag `X-Player.app` to your Applications folder.
3. The first time, macOS may block the application because it is not signed with an Apple certificate. Right-click (or Control-click) on the app and choose **Open**, then confirm. If it still doesn't open, go to **System Settings > Privacy & Security** and click **Open Anyway**.

## Requirements

- **Windows**: Windows 10 or 11 (64-bit).
- **macOS**: macOS 12 (Monterey) or later, Intel or Apple Silicon.
- **From source**: Python 3.11 or later and the dependencies in `requirements.txt`.

## Supported formats

MP3, WAV, FLAC, OGG, M4A/AAC and AIFF.

## Keyboard shortcuts

| Action | Key |
| --- | --- |
| Play / pause | `Space` |
| Stop | `S` |
| Back 5 seconds / Forward 5 seconds | `←` / `→` |
| Previous / Next track | `↑` / `↓` |
| Open file | `Ctrl+O` |
| Open folder | `Ctrl+Shift+O` |
| Go to the selected track | `Enter` |
| Exit fullscreen / close dialogs | `Esc` |
| Seek in the waveform | Click on the waveform |
| Adjust volume | Mouse wheel over the volume control |
| Zoom waveform (time axis) | `Ctrl` + mouse wheel over the waveform |

## Quick start

1. Open X-PLAYER and choose a folder with your music, or drag files to the window.
2. Double-click a track to play it. The waveform is drawn and the BPM and KEY are analyzed automatically.
3. Open the panels you want (Peak, LUFS, spectrum, etc.) and arrange them to your liking.
4. To record a video, open the recorder, choose the resolution and the elements to show, and press record. The MP4 is saved with the audio of the track.

## Build from source

```bash
# Clone the repository
git clone https://github.com/cxbxcore/X-Player.git
cd X-Player

# Create and activate the virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Run the application
python xplayer_launcher.py
```

To build the executable:

```bash
# Windows
python -m PyInstaller build_tools/xplayer.spec

# macOS
python -m PyInstaller build_tools/xplayer_macos.spec
```

The installer for Windows is built with Inno Setup using `installer.iss`, and the macOS app is packaged with the scripts in `build_tools/`.

## Project structure

```
X-Player/
├── xplayer/              # Application source code
│   ├── core/             # Audio engine, analysis, database and recorder
│   ├── ui/               # Interface: window, panels and waveform
│   └── utils/            # Utilities
├── build_tools/          # Packaging scripts and PyInstaller specs
├── docs/                 # Documentation and screenshots
├── xplayer_launcher.py   # Entry point
├── installer.iss         # Windows installer (Inno Setup)
└── requirements.txt      # Python dependencies
```

## Technologies

- **Python** with **PyQt6** for the interface.
- **librosa** and **numpy** for audio analysis (BPM, KEY, waveform).
- **sounddevice** for audio playback and output.
- **mutagen** for reading metadata and artwork.
- **OpenCV** and **imageio-ffmpeg** for recording video with audio.
- **SQLite** for the local analysis database.
- **PyInstaller** and **Inno Setup** for packaging.

## Known issues

- The Windows and macOS applications are not digitally signed, so the system may show security warnings on first launch (see installation).
- BPM and KEY analysis may be inaccurate on some tracks; it can be corrected manually and is saved in the database.
- On macOS, some video recording features may depend on the codecs available on the system.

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

X-PLAYER is made by a musician, for musicians, DJs and creators. If you use it to show your music, record your videos or simply enjoy your library in a different way, it has already fulfilled its purpose.

## Platforms

- **Windows**: available (installer in Releases).
- **macOS**: available (app in Releases).
- **Android**: in development. The reduced Android version is coming before New Year.
- **iOS**: under consideration.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for more details.

## Author

Created by **CXB** (cxbxcore).

- Instagram: https://instagram.com/cxb.core
- SoundCloud: https://soundcloud.com/cxbxcore
- Spotify: https://open.spotify.com/artist/5gcwcJitEUrfcz32kiSyIp
- Linktree: https://linktr.ee/cxbxcore
- TikTok: https://tiktok.com/@cxbxcore
- X: https://x.com/Iamcxb
- YouTube: https://youtube.com/channel/UCDb-eTr3iWKXv0ukQEW-Azg
- Discord: https://discord.gg/AdPUXS4cKF

Support the project: http://paypal.me/saul.dxsgn
