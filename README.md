# LangVoi Voice Studio (Online Edition)

[![CI](https://github.com/PrinceSanchela/LangVoi/actions/workflows/ci.yml/badge.svg)](https://github.com/PrinceSanchela/LangVoi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

LangVoi Voice Studio (Online Edition) is a native desktop audio workstation and speech analysis tool built in Python with Tkinter, NumPy, and SoundFile/PyAV. It combines real-time waveform/spectral metering, voice biometrics, online speech language identification, translation, and mastering in a single lightweight package.

## Features

- **Audio Workstation UI**: High-DPI Tkinter interface with zoomable oscilloscope, 64-band FFT spectral view, and stereo LED VU meters.
- **Multi-Format Media Loader**: Opens WAV (PCM, IEEE float, 24-bit, RF64), MP3, FLAC, OGG, M4A, and extracts audio tracks from MP4, MKV, MOV, AVI, and M4V containers.
- **Acoustic Biometrics**: Autocorrelation F0 pitch tracking, closest musical note estimation, vocal register classification, SNR, and speech rhythm metrics.
- **Online Language Identification & Translation**: Speech recognition and language detection across 150+ spoken languages with script detection, romanization, and chunked translation caching.
- **Voice Mastering & Non-Destructive Editing**: High-pass rumble filter, spectral noise gate, de-esser, -14 LUFS loudness normalization, and trim/fade/gain editing.
- **Export & Reporting**: Export transcripts and time-synced subtitles to SRT, VTT, LRC, TXT, DOCX, JSON, and batch folder CSV/JSON reports.
- **Headless CLI**: Run analysis, mastering, and batch exports directly from the terminal via `langvoi-cli`.

## Requirements

- Python 3.10 or newer
- Windows 10/11 (primary target; Store & Inno Setup packaging included)
- Core dependencies listed in `requirements.txt`

## Installation

```bash
git clone https://github.com/PrinceSanchela/LangVoi.git
cd LangVoi
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

To install in editable mode with CLI entrypoints (`langvoi` and `langvoi-cli`):

```bash
pip install -e .
```

## Usage

Launch the desktop application:

```bash
python main.py
```

Or run the headless CLI:

```bash
python -m core.cli --help
```

## Project Structure

```text
.
├── app/                # Tkinter GUI, theme, components, and modal dialogs
├── assets/             # Application icons and installer graphics
├── config/             # Edition metadata and runtime configuration
├── core/               # Audio engine, DSP mastering, LID, translator, CLI
├── samples/            # Sample WAV fixtures for testing and smoke checks
├── tests/              # Unit and regression test suite (unittest)
├── installer_online.iss
├── setup_online.iss
├── pyproject.toml
├── setup.py
└── requirements.txt
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Versioning & Releases

- `v2.3.0.0` — DSP mastering, non-destructive editor, subtitle/DOCX export, diarization, i18n, CLI, vectorized 24-bit WAV decoding, pooled HTTP clients, opt-in telemetry.
- `v2.2.5` — Playback/recording stability fixes, short-utterance LID tuning, refined Online Edition Inno Setup packaging.
- `v2.2.2.0` — Microsoft Store container detection, native Win32 drag-and-drop, telemetry & settings dialogs.
- `v2.2.0.0` — Online Whisper/speech LID pipeline, 150+ world languages directory, live translation panel.
- `v2.1.0` — Multi-format loader (SoundFile + PyAV), 64-band FFT spectral lab, recorder panel.
- `v2.0.0` — Initial native Tkinter DAW architecture and F0 pitch/register analyzer.

See [CHANGELOG.md](CHANGELOG.md) for detailed release notes.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, coding style, and pull request guidelines.

## Security

See [SECURITY.md](SECURITY.md) for reporting vulnerabilities and privacy/telemetry defaults.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Prince Sanchela.
