<!--
README.md — Voice-to-Claude-Code.

Audience: developers using an AI coding assistant (Claude Code, Cursor,
Continue, Cody, Aider, OpenHands, …) who want hands-free input. The
README's job is to convert a search hit into an install in <60 seconds.

Style rules:
  * lead with "what is this" + "5-second quickstart" above the fold
  * every section earns its line length — don't pad with marketing
  * all internal links use `#anchor` headers from the same file
  * screenshots live in `docs/img/` so PyPI / GitHub render them at full size
-->

<p align="center">
  <img alt="logo" src="docs/img/logo.svg" width="192">
</p>

<h1 align="center">Voice-to-Claude-Code</h1>

<p align="center">
  <em>Talk to your terminal. Hands-free voice dictation that pipes straight
  into Claude&nbsp;Code, Cursor, VS&nbsp;Code, and any active editor</em>
</p>

<p align="center">
  <a href="https://github.com/jaiswal5/voice-to-claude-code/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/jaiswal5/voice-to-claude-code?color=blue"></a>
  <a href="https://pypi.org/project/voice-to-claude-code/"><img alt="PyPI" src="https://img.shields.io/pypi/v/voice-to-claude-code?color=blue"></a>
  <a href="https://pypi.org/project/voice-to-claude-code/"><img alt="Python" src="https://img.shields.io/pypi/pyversions/voice-to-claude-code>"></a>
  <a href="https://github.com/jaiswal5/voice-to-claude-code/actions"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/jaiswal5/voice-to-claude-code/ci.yml?branch=main>"></a>
  <a href="https://codecov.io/gh/jaiswal5/voice-to-claude-code"><img alt="Coverage" src="https://img.shields.io/codecov/c/github/jaiswal5/voice-to-claude-code>"></a>
  <a href="https://github.com/jaiswal5/voice-to-claude-code/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/jaiswal5/voice-to-claude-code?style=social"></a>
</p>

<p align="center">
  <a href="#-quickstart">Quickstart</a> ·
  <a href="#-why-voice-to-claude-code">Why</a> ·
  <a href="#-features">Features</a> ·
  <a href="#-installation">Installation</a> ·
  <a href="#-usage">Usage</a> ·
  <a href="#-claude-code-workflow">Claude Code workflow</a> ·
  <a href="#-whisper-models">Models</a> ·
  <a href="#-backends">Backends</a> ·
  <a href="#-tray-indicator">Tray</a> ·
  <a href="#-configuration">Configuration</a> ·
  <a href="#-troubleshooting">Troubleshooting</a> ·
  <a href="#-contributing">Contributing</a>
</p>

---

## 🎙️ What is this?

**Voice-to-Claude-Code** is a hands-free voice dictation daemon for
terminals and AI-assisted code editors. Hold a hotkey, talk, release —
your words land in the active window as text. It is built around the
**Whisper** speech recognition family, supports **any model from
HuggingFace**, and ships with **three interchangeable transcription
backends**:

* **`faster-whisper`** (default) — CTranslate2, blazing-fast on CPU and CUDA
* **`openai-whisper`** — reference PyTorch implementation
* **`mlx-whisper`** — native Apple Silicon (Metal)

The daemon is opinionated about one thing: **it must not steal focus**.
Recordings, transcription, and clipboard handoff all happen silently so
the cursor never leaves the editor. After the first cycle you'll
forget it's running.

> 🧠 _If you've ever wished you could keep your hands on the home row
> and your eyes on the diff while you describe a refactor, this is
> that._

---

<p align="center">
  <img alt="Voice-to-Claude-Code in action" src="docs/img/demo.svg">
</p>

---

## ⚡ Quickstart

```powershell
# 1. Install (Windows / PowerShell)
pip install voice-to-claude-code
```

```bash
# macOS / Linux
pip install voice-to-claude-code
```

```powershell
# 2. One-shot dictation: hold-to-record for 5 seconds.
vtc --duration 5

# 3. Push-to-talk: hold F5, talk, release.
vtc --hotkey f5

# 4. Daemon mode — start with Insert, stop with Space, quit with Delete.
vtc --start-key insert --end-key space --quit-key delete
```

> 🪟 _On Windows, the first time you record, Windows asks you to grant
> your terminal microphone permission. Click **Allow**._

That's the dictionary path. Everything else — model swaps, multilingual
transcription, the tray indicator, settings persistence — follows.

---

## 🤔 Why Voice-to-Claude-Code?

| You want to… | Use | Why |
| --- | --- | --- |
| Dictate a **long prompt** to Claude Code without typing | `vtc --start-key insert --end-key space` | Press Insert, speak for as long as you need, press Space, the transcript lands in the prompt |
| **Hands-free** while presenting or pair-coding | `vtc --hotkey f5` | Push-to-talk is reflex-fast and never locks the keyboard |
| Use a **specific Whisper model** (small / medium / turbo / large-v3) | `vtc --model turbo --duration 6` | Any HuggingFace model accepted; full registry listed below |
| Run on **macOS Apple Silicon** at full speed | `vtc --backend mlx-whisper` | The Metal-native backend reclaims battery and avoids PyTorch install |
| Get a **visible status indicator** | `pip install voice-to-claude-code[tray] && vtc-tray` | Color-coded tray icon: gray = idle, red = recording, amber = transcribing |
| Keep your config **across machines** | `~/.voice_to_code_settings.json` | Persisted model / language / hotkeys restored automatically on next launch |
| **Accessibility-first** coding for RSI / repetitive strain | any mode above | Zero mouse, zero keyboard-switching — focus stays where it was |

---

## ✨ Features

* **🗣️ Three recording modes** — fixed-duration (`--duration`),
  push-to-talk (`--hotkey`), and dictation daemon (`--start-key`)
* **🤖 Three Whisper backends** — `faster-whisper` (default),
  `openai-whisper`, `mlx-whisper`
* **🧠 Any model** — pass any HuggingFace repo id (`tiny.en`,
  `base.en`, `small.en`, `medium.en`, `large-v3`, `distil-large-v3`,
  `turbo`, …) or a local path
* **🌍 99+ languages** — English, Nepali, Hindi, Bengali, Tamil,
  Mandarin, Japanese, Spanish, French, German, Arabic, etc.
* **📋 Clipboard + auto-paste** — transcript copied to clipboard and
  (default) pasted via simulated Ctrl+V into the active window
* **📝 Markdown note-taking** — `--out notes.md` appends each cycle as
  a timestamped section, useful for daily standups, brain dumps, or
  dictating the next day's TODO list
* **🖼️ System tray indicator** — color-coded icon shows daemon state
  at a glance (idle / recording / transcribing / quitting)
* **⚙️ Persistence via JSON** — settings file at
  `~/.voice_to_code_settings.json` restores on every launch
* **🪟 Tk setup dialog** — `vtc-setup` walks first-time users through
  model / language / hotkey selection
* **🌐 Cross-platform** — Windows 10/11, macOS 12+, Ubuntu 22.04+
* **♿ Accessibility-first** — RSI-friendly, no mouse, no alt-tabbing
* **🧪 44+ tests** — `pytest`-driven, real fixtures, CI on
  Ubuntu / Windows / macOS × Python 3.10–3.13
* **📦 Backward-compatible CLI** — `python voice_to_code.py` still
  works for users on the legacy single-file path

---

## 📦 Installation

### Requirements

* **Python 3.10+** (3.12 recommended)
* A working **microphone** with permission granted to the terminal host
* 150 MB–3 GB of free disk depending on the chosen model
* OS: Windows 10/11, macOS 12+, or a Linux distro with `python3-tk`
  and PortAudio (`sudo apt install python3-tk portaudio19-dev`)

### Base install

```bash
pip install voice-to-claude-code
```

This installs the default backend (`faster-whisper`) plus `pynput`,
`sounddevice`, `pyperclip`, and `numpy`. Models download lazily on first
use into `~/.cache/huggingface/hub/`.

### Optional extras

```bash
# Tray indicator (pystray + Pillow)
pip install voice-to-claude-code[tray]

# Reference PyTorch back-end
pip install voice-to-claude-code[openai]

# Apple-Silicon native backend
pip install voice-to-claude-code[mlx]

# Everything in one go
pip install voice-to-claude-code[all]
```

### From source (development)

```bash
git clone https://github.com/jaiswal5/voice-to-claude-code.git
cd voice-to-claude-code
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -e .
pytest -q                   # 44 tests, ~3 seconds
```

---

## 🚀 Usage

### Recording modes

```powershell
# Fixed duration — record for 5 s, transcribe, paste.
vtc --duration 5

# Enter-to-toggle — press Enter to start, Enter to stop.
vtc --enter

# Push-to-talk — press and HOLD F5 to record; release to stop.
vtc --hotkey f5

# Daemon — Insert = start, Space = stop+paste, Delete = quit.
vtc --start-key insert --end-key space --quit-key delete

# Same daemon writing each transcript to notes.md as a section.
vtc --start-key insert --end-key space --quit-key delete --out notes.md
```

### Model selection

```powershell
# Recommended default — fast and good enough for technical dictation.
vtc --model base.en --duration 5

# Snappier on slow machines.
vtc --model tiny.en --duration 5

# Better accuracy, still realtime-ish on a modern CPU.
vtc --model small.en --duration 5

# Heavyweight; needs a CUDA GPU or patience on CPU.
vtc --model large-v3 --duration 8

# Multilingual (don't pass --language to let Whisper auto-detect).
vtc --model small --language ne --duration 6
```

### Backend selection

```powershell
# Default — CTranslate2, int8, fast on CPU and CUDA.
vtc --backend faster-whisper --duration 5

# Reference PyTorch backend.
pip install voice-to-claude-code[openai]
vtc --backend openai-whisper --duration 5

# Apple Silicon Metal-accelerated.
pip install voice-to-claude-code[mlx]
vtc --backend mlx-whisper --duration 5
```

### Useful flags

| Flag | Default | Description |
| --- | --- | --- |
| `--model`, `-m` | `base.en` | Whisper model slug or HuggingFace repo id |
| `--language`, `-l` | `en` | ISO 639-1 code, English name, or `auto` |
| `--backend`, `-b` | `faster-whisper` | One of `faster-whisper`, `openai-whisper`, `mlx-whisper` |
| `--compute-type` | `int8` | CTranslate2 quantization (`int8`, `float16`, `float32`) |
| `--device` | system default | Input device id (use `--list-devices` to enumerate) |
| `--paste` / `--no-paste` | ON | Auto-Ctrl-V into the active window after each cycle |
| `--initial-prompt` | _empty_ | Prime the decoder with project vocabulary |
| `--hotwords` | _empty_ | Comma-separated phrases to bias the model toward |
| `--no-repeat-ngram-size` | 3 | N-gram repetition blocker (set 0 to disable) |
| `--repetition-penalty` | 1.05 | Token-level repetition penalty (1.0 = none) |
| `--verbose` | OFF | Print segment-level timing + mic stats |
| `--list-devices` | — | List microphones and exit |
| `--list-models` | — | Show curated model registry and exit |
| `--list-languages` | — | List supported language codes / English names |
| `--setup` | — | Launch the Tk first-run dialog |

### Exit codes

| Code | Meaning |
| ---: | --- |
| `0` | Transcribed and emitted without error |
| `2` | Recording failed (no microphone, wrong device, etc.) |
| `3` | Transcription failed (model download, OOM, etc.) |
| `4` | Setup dialog crashed |
| `5` | Requested backend not installed |

---

<p align="center">
  <img alt="Screenshot: Claude Code TUI receiving a dictated prompt" src="docs/img/claude_code_tui.svg">
  <br><em>The transcript lands directly in your Claude Code prompt</em>
</p>

---

## 🧠 Whisper models

| Model | Size | Speed (CPU) | Speed (CUDA) | Notes |
| --- | ---: | --- | --- | --- |
| `tiny.en` | ~75 MB | ★★★★★ | ★★★★★ | English-only; snappy; mind the WER on accents |
| `base.en` | ~150 MB | ★★★★ | ★★★★★ | **DEFAULT** — balanced for technical dictation |
| `small.en` | ~500 MB | ★★★ | ★★★★★ | Better accuracy, slower on CPU |
| `medium.en` | ~1.5 GB | ★★ | ★★★★ | High accuracy, large download |
| `large-v3` | ~3 GB | ★ | ★★★ | Best WER; needs a GPU for real-time |
| `turbo` | ~1.5 GB | ★★★ | ★★★★★ | Distilled `large-v3` |
| `distil-large-v3` | ~1.5 GB | ★★★ | ★★★★★ | HuggingFace distil of `large-v3` |

Any model on [HuggingFace Hub under `Systran/faster-whisper-*`](https://huggingface.co/Systran)
or `openai/whisper-*` is also accepted — pass the full repo id:

```bash
vtc --model Systran/faster-whisper-large-v3 --duration 5
vtc --model openai/whisper-medium --duration 5
```

---

## ⚙️ Backends

### `faster-whisper` (default)

CTranslate2-backed, supports CPU and CUDA, runs at half-precision
(int8) by default. Fastest on commodity hardware. **This is what
most users want.**

### `openai-whisper`

Reference PyTorch implementation. Slower on CPU than faster-whisper
but a useful cross-check if you see accuracy regressions. Install
with `pip install voice-to-claude-code[openai]`.

### `mlx-whisper`

Native Apple-Silicon implementation using Metal. **No PyTorch
dependency, no NVIDIA drivers needed** — just an M-series Mac.
Install with `pip install voice-to-claude-code[mlx]` and select
`--backend mlx-whisper`.

---

## 🪟 Tray indicator

The system-tray indicator shows the daemon state at a glance:

* **Gray** — idle, listening for START key
* **Red** — recording
* **Amber** — transcribing
* **Blue** — qutting (Delete pressed)

```bash
pip install voice-to-claude-code[tray]
vtc-tray
```

The tray menu exposes a single **Quit** item that cleanly tears
down the daemon. The indicator survives across editor focus
changes — if you alt-tab to a browser mid-cycle, the icon still
shows you're recording.

---

## 🔧 Configuration

Settings persist at **`~/.voice_to_code_settings.json`** and override
any argparse default that's still at its declared value. A CLI flag
always wins over a persisted setting.

```json
{
  "model": "base.en",
  "backend": "faster-whisper",
  "language": "en",
  "compute_type": "int8",
  "start_key": "insert",
  "end_key": "space",
  "quit_key": "delete",
  "device": null,
  "initial_prompt": "",
  "hotwords": ""
}
```

### Editing directly

`vim ~/.voice_to_code_settings.json`. Schema is forward-compatible —
unknown keys are ignored.

### First-run dialog

```bash
vtc --setup       # launches a Tk window with radios + dropdowns
```

The dialog persists your choices on **Apply**.

---

## 🩺 Troubleshooting

### 🎤 Nothing happens when I hit the hotkey

* On **macOS**, grant your terminal Accessibility + Microphone
  permissions in *System Settings › Privacy & Security*.
* On **Windows 10/11**, allow microphone access for your terminal
  when Windows prompts on first recording.
* Pass `--list-devices` and confirm your microphone is listed;
  pick it explicitly with `--device <id>`.

### 🐢 Long pauses before the transcript appears

* Switch to `tiny.en` or `base.en` for snappier turn-around.
* On NVIDIA GPUs set `--compute-type float16` for a 2× speedup.
* On Apple Silicon install `mlx-whisper` and use `--backend mlx-whisper`.

### 🌀 Hallucinated text ("thanks for watching")

* `--no-repeat-ngram-size` is already `3` (default); raise to `5` if
  repeats remain.
* Set `--repetition-penalty 1.1` to penalize repeated tokens.
* Pass `--initial-prompt` with project vocabulary to anchor the decoder.

### 🍎 macOS Sonoma+ needs port access

If `sounddevice` errors with `Error querying device`, install
PortAudio via Homebrew (`brew install portaudio`) before re-running
`pip install sounddevice`.

### 🎧 Capture-card / Bluetooth audio drift

Bluetooth headsets resample aggressively and degrade Whisper WER.
Plug in a wired mic for production use; for casual dictation pass
`--language auto` and let Whisper compensate.

---

## 🏛️ Architecture

```
                                  ┌─────────────────────────┐
   microphone ─► sounddevice ─►  │ faster-whisper          │ ─►  text
                                  │ openai-whisper (opt)    │       │
                                  │ mlx-whisper    (opt)    │       │
                                  └─────────────────────────┘       ▼
                                                                  ┌─────┐
                                              pyperclip           │clip │
                                              ────────────────►   └─────┘
                                                                       │
                                                                       ▼
                                          pynput (Ctrl+V) ─► active editor
```

* `audio.py` — `sounddevice`/`soundfile` capture; resampling glue
* `recorders/` — three capture strategies, one base class
* `transcribers/` — three Whisper backends behind one interface
* `output.py` — stdout / clipboard / simulated keystroke emissions
* `tray.py` — colour-coded pystray icon driven by `status.py`
* `setup_ui.py` — Tk first-run dialog
* `cli.py` — argparse + the daemon loops

---

## 📚 Documentation

* [Quickstart](#-quickstart) — _above_
* [`docs/`](/jaiswal5/voice-to-claude-code/tree/main/docs) — _diagrams
  and deeper guides_
* [`examples/`](/jaiswal5/voice-to-claude-code/tree/main/examples) —
  _drop-in scripts that exercise the public API_
* [CHANGELOG.md](CHANGELOG.md) — what's new in each release
* [CONTRIBUTING.md](CONTRIBUTING.md) — how to send a PR

---

## 🆚 Comparison

| Feature | Voice-to-Claude-Code | [Whisper-CLI](https://github.com/openai/whisper) | [Vosk-CLI](https://alphacephei.com/vosk/) |
| --- | :---: | :---: | :---: |
| Hotkey daemon | ✅ | ❌ | ❌ |
| Auto-paste into active window | ✅ | ❌ | ❌ |
| System-tray indicator | ✅ | ❌ | ❌ |
| First-run GUI dialog | ✅ | ❌ | ❌ |
| Multi-backend (CTranslate2 / PyTorch / MLX) | ✅ | ❌ | ❌ |
| Multilingual | ✅ (99+) | ✅ (99+) | ✅ (20+) |
| Offline | ✅ | ✅ | ✅ |
| Cross-platform | ✅ | ✅ | ✅ |
| Persistent settings | ✅ | ❌ | ❌ |
| Setup complexity | `pip install` | Clone + ffmpeg | Clone + model download |

---

## ❓ FAQ

**Does it phone home?**
No. All transcription runs locally on your machine; the only network
calls are the model download on first use.

**Will it capture my screen / other apps' audio?**
No. It records only from the system-default input device (your
microphone) using `sounddevice`.

**Does it work with VS Code, Cursor, JetBrains, Sublime, Atom?**
Anywhere that accepts Ctrl+V. The daemon simulates Ctrl+V after each
cycle; the active editor receives the text.

**Can I use it without an internet connection?**
Yes, after the model has been downloaded once. HuggingFace caches the
weights in `~/.cache/huggingface/hub/`.

**Is the audio saved anywhere?**
No. Recording buffers live in RAM and are handed straight to Whisper.

---

## 🛣️ Roadmap

* [ ] Streaming partial transcripts while still recording
* [ ] Voice-activity-detection auto-cutoff
* [ ] Custom hotkey combinations (modifiers + key)
* [ ] Per-application language routing (e.g. switch to `ne` in
  Slack, `ja` in Discord)
* [ ] Homebrew / Scoop / winget packages
* [ ] Desktop installer (Tauri / Electron)

If you want to help, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## 🤝 Contributing

PRs are welcome. New features ship with tests; bug fixes ship with a
repro. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the dev loop.

```bash
git clone https://github.com/jaiswal5/voice-to-claude-code.git
cd voice-to-claude-code
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -e .
pytest
```

---

## 📜 License

[MIT](LICENSE) © Anand Jaiswal.

---

## 👋 Acknowledgements

* [openai/whisper](https://github.com/openai/whisper) — the model
  family that made this possible
* [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) —
  the default blazing-fast backend
* [mlx-whisper](https://github.com/mlx-community/mlx-whisper) — Metal
  acceleration for Apple Silicon
* [pynput](https://pynput.readthedocs.io/) — cross-platform keystroke
  simulation
* [pystray](https://github.com/moses-palmer/pystray) — system-tray
  primitives

---

<p align="center">
  <sub>Built by <a href="https://github.com/jaiswal5">@jaiswal5</a> ·
  Released under MIT · Star ⭐ the repo if it saved your wrists</sub>
</p>
