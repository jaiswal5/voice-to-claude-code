# Changelog

All notable changes to **Voice to Code** are documented here. The
format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-21

### Added
- Insert-key dictation daemon with unlimited recording duration
- Space key to stop recording and auto-paste the transcript
- Delete key to quit the daemon (replaces F12, which conflicts with OEM backlight controls)
- System-tray icon with status colors: gray = idle, red = recording, amber = transcribing, blue = quitting
- First-run Tk setup dialog for choosing Whisper model, language, and hotkeys
- Persisted settings at `~/.voice_to_code_settings.json` — survives across daemon restarts
- Markdown documentation generator (`notes.md`) for accumulating dictation
- Argparse defaults that pick up from persisted settings when no CLI flag overrides them
- Comprehensive test suite: 44 passing tests across 4 files

### Changed
- `base.en` is the default Whisper model (English-only, 150 MB, balanced accuracy)
- Default `--no-warm` is OFF — model loads at startup for predictable first-cycle latency
- `--paste` defaults ON; daemon auto-pastes into the active window via Ctrl+V after each cycle

## [0.9.x] - 2026 (pre-release)

### Added
- Initial push-to-talk dictation flow with hold-to-record hotkey
- Hold-to-record mode with safety cap (turns out nobody actually wants a cap; replaced in 1.0.0)
- Whisper transcription via faster-whisper with hallucination-suppression defaults

### Removed
- Hold-to-record flow (replaced by explicit start / stop keys in 1.0.0)
