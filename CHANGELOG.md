# Changelog

All notable changes to LangVoi Voice Studio (Online Edition) are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.3.0.0] - 2026-12-03

### Added
- Non-destructive audio editor (`core/audio_editor.py`, `app/components/audio_editor_panel.py`).
- Voice mastering pipeline: high-pass filter, spectral noise gate, de-esser, and -14 LUFS normalization (`core/dsp_processor.py`, `core/presets.py`).
- Subtitle and document exports: SRT, VTT, LRC, TXT, DOCX, JSON, and batch folder reports (`core/exporter.py`).
- Video container audio extraction for `.mp4`, `.mkv`, `.mov`, `.avi`, and `.m4v` (`core/audio_loader.py`).
- Speaker diarization, code-switching summary, romanization, TTS playback, and pronunciation coach (`core/diarizer.py`, `core/romanizer.py`, `core/tts_engine.py`, `core/coach.py`).
- 8-language UI localization (`core/i18n.py`) and Whisper model manager (`core/model_manager.py`).
- Headless CLI (`core/cli.py`) and opt-in GitHub Releases update checker (`core/updater.py`).

### Changed
- Expanded online speech language identification coverage from 90+ to 150+ spoken languages (`core/language_detector.py`, `core/languages_db.py`).
- Vectorized 24-bit PCM WAV decoding in `core/audio_loader.py` and `core/voice_analyzer.py`.
- Pooled HTTP sessions and added 10s connectivity TTL cache in `core/language_detector.py`.
- Added thread-safe LRU cache, sentence-boundary chunking, and retry backoff in `core/translator.py`.
- Changed default telemetry `consent_granted` to `False` (strict opt-in) in `core/telemetry.py`.

## [2.2.5] - 2026-10-26

### Fixed
- Prevented ring-buffer underrun when toggling play/pause rapidly.
- Improved confidence scoring on short utterances under 2 seconds.
- Cleaned up `setup_online.iss` and `installer_online.iss` install paths.

## [2.2.2.0] - 2026-09-25

### Added
- Windows AppUserModelID and Microsoft Store MSIX container detection (`core/store_setup.py`).
- Native Win32 drag-and-drop file loading (`core/drag_drop.py`).
- Searchable languages view, gear settings, store setup, review, and opt-in telemetry dialogs.

## [2.2.0.0] - 2026-08-18

### Added
- Online speech language identification pipeline (90+ languages) with acoustic fallback (`core/language_detector.py`).
- 150+ world languages directory with ISO codes, families, and writing scripts (`core/languages_db.py`).
- Live translation panel (`core/translator.py`, `app/components/translation_panel.py`).
- Unified 8-instrument telemetry rack and Inno Setup Online Edition installer.

## [2.1.0] - 2026-06-29

### Added
- Multi-format audio loader via SoundFile and PyAV (`core/audio_loader.py`).
- 64-band FFT spectral analyzer (`app/components/spectral_lab.py`) and recorder panel.
- Export dialog and sample WAV test fixtures.

## [2.0.0] - 2026-05-28

### Added
- Initial Tkinter DAW shell, dark theme, zoomable oscilloscope, and stereo VU meters.
- `AudioEngine` playback/recording stream wrapper and `VoiceAnalyzer` F0 pitch tracker.
