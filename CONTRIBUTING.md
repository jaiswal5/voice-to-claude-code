# Contributing to Voice-to-Claude-Code

Thanks for taking the time to make this project better. Whether it's a
typo fix, a new language code, a faster backend, or a better hotkey
recipe — every PR is appreciated.

The project lives at
**<https://github.com/jaiswal5/voice-to-claude-code>**.

---

## 🛠️ Quick links

- **Bug reports & feature requests** → open an [issue](https://github.com/jaiswal5/voice-to-claude-code/issues/new/choose)
- **Code contributions** → open a pull request (see the [checklist](#-pull-request-checklist) below)
- **Discussion / Q&A** → [discussions](https://github.com/jaiswal5/voice-to-claude-code/discussions)
- **Security disclosures** → see [`SECURITY.md`](SECURITY.md) — please do **not** open a public issue for security bugs

---

## 🧰 Development setup

```bash
git clone https://github.com/jaiswal5/voice-to-claude-code.git
cd voice-to-claude-code
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt -r requirements-dev.txt
pip install -e .
pytest -q                 # 44 tests should pass in ~3 s
```

To exercise the optional backends while developing:

```bash
pip install -e .[openai,mlx,tray,all]
```

---

## 📐 Project layout

```
src/voice_to_claude_code/
├── __init__.py            # public API: transcribe_file(), transcribe_array()
├── __main__.py            # `python -m voice_to_claude_code` entry
├── audio.py               # sounddevice/soundfile capture + resampling
├── cli.py                 # argparse + the three daemon loops
├── models_registry.py     # the curated Whisper model list
├── output.py              # emit_text(), write_to_doc() helpers
├── settings.py            # JSON persistence + apply_settings_to_args()
├── setup_ui.py            # Tk first-run dialog
├── status.py              # status fan-out (idle / recording / ...)
├── tray.py                # pystray colour-coded indicator
├── recorders/
│   ├── base.py            # Recorder ABC
│   ├── fixed.py           # `--duration N`
│   ├── enter.py           # `--enter` (Enter to start / stop)
│   ├── hotkey.py          # `--hotkey KEY` (push-to-talk)
│   └── dictate.py         # `--start-key` (long-running daemon)
└── transcribers/
    ├── base.py            # Transcriber ABC
    ├── faster_whisper.py  # default CTranslate2 backend
    ├── openai_whisper.py  # PyTorch reference backend
    └── mlx_whisper.py     # Apple-Silicon Metal backend
```

Backward-compat shims at the repository root:

```
voice_to_code.py          # `python voice_to_code.py` still works
setup_ui.py               # legacy first-run dialog import path
```

These two files are intentionally thin — every meaningful test goes
through `src/voice_to_claude_code/`.

---

## 📝 Style

- **Formatter**: [Black](https://black.readthedocs.io/) (line length 100)
- **Linter**: [Ruff](https://docs.astral.sh/ruff/) — `ruff check src/ tests/`
- **Type-checker**: [mypy](https://mypy.readthedocs.io/) — `mypy src/`
- One concept per module — don't pile recorders, transcribers, and CLI
  glue into a single file.
- Comments explain **why**, not what — the code shows what's happening.
- Every `from .whatever import …` is intentional (no `from . import *`).

---

## 🧪 Test guidelines

We use [pytest](https://docs.pytest.org/). Tests live in `tests/`.

- Every new behaviour ships with at least one test.
- Tests freely use `tmp_path`, `monkeypatch`, `capfd`, `capsys`, `mock`.
- Adding a CLI flag? Add a parse-roundtrip test in `tests/test_dictation.py`.
- Adding a new Whisper model slug? Add it to `tests/test_models_registry.py`.
- The CI matrix runs on `ubuntu-latest`, `windows-latest`,
  `macos-latest` × Python 3.10–3.13 — make sure your test works on all
  three (no platform-specific assumptions).

```bash
# Local-dev shortcuts
pytest                                # full suite
pytest -k recording                   # a subset
pytest --cov=voice_to_claude_code     # with coverage
```

---

## 📜 Commit messages

[Conventional Commits](https://www.conventionalcommits.org/) is
encouraged (not enforced):

```
feat: add Shift+Space combo to suppress filler words
fix: tray icon stops updating when window is occluded
docs: clarify F-key conflicts on DELL OEM laptops
test: cover apply_settings_to_args for --no-warm override
refactor(transcribers): share audio-loading helper across backends
chore: bump faster-whisper pin to 1.1.0
```

---

## ✅ Pull-request checklist

- [ ] `pytest -q` is green locally
- [ ] New code has tests; bug fixes have a regression test
- [ ] `ruff check src/ tests/` produces no warnings
- [ ] `mypy src/` is clean (or new errors are explicitly justified)
- [ ] `README.md` / `CHANGELOG.md` updated if behaviour changed
- [ ] PR description links the relevant issue (`Closes #NNN`)
- [ ] No new top-level files outside `src/voice_to_claude_code/`
      without prior discussion
- [ ] No new dependencies in `requirements.txt` without a paragraph
      in the PR about why

---

## 🌿 Branching & release flow

- `main` is always releasable. Force-push is disabled.
- Feature branches: `feat/<short-description>`
- Bugfix branches:   `fix/<short-description>`
- Tags: `vMAJOR.MINOR.PATCH` (semver). CHANGELOG is updated as part of
  the release PR.
- Cutting a release: bump `version` in `pyproject.toml`,
  `__init__.py`, and `CHANGELOG.md`; tag the commit; GitHub Actions
  publishes to PyPI via the trusted-publisher workflow.

---

## 🧭 Adding a new transcription backend

The interface is in `src/voice_to_claude_code/transcribers/base.py`:

```python
class Transcriber(Protocol):
    def warm_up(self) -> None:            # load the model lazily
        ...
    def transcribe(self, audio: np.ndarray, *,
                   language: str | None, **options) -> Transcript: ...
```

1. Add the dependency under `[project.optional-dependencies]` in
   `pyproject.toml`.
2. Implement the class in `src/voice_to_claude_code/transcribers/<name>.py`.
3. Register it in `transcribers/__init__.py::get_transcriber()` — add
   a fast-detect helper `is_available_<name>()`.
4. Expose it as `--backend <name>` on the CLI (extend
   `cli.build_parser`'s `choices=[...]`).
5. Add a test in `tests/test_transcribers_<name>.py` that mocks the
   heavy import.
6. Document in `README.md` under **⚙️ Backends**.

---

## 📦 Adding a new recording mode

The interface is in `src/voice_to_claude_code/recorders/base.py`:

```python
class Recorder(Protocol):
    def record_one(self) -> np.ndarray: ...
```

1. Create `src/voice_to_claude_code/recorders/<mode>.py`.
2. Re-export it from `recorders/__init__.py`.
3. Wire a `--<flag>` option in `cli.build_parser` and a dispatch in
   `_build_recorder`.
4. Add a round-trip test in `tests/test_recorders.py`.
5. Add a row to the **Why** comparison table in `README.md`.

---

## 💬 Discussion vs. issue

- Use **issues** for actionable bugs and feature requests.
- Use **discussions** for "what backend should I pick",
  "what's the best hotkey combo for X", "how do I package this for Y"
  — anything where the answer is a recipe, not a code change.

---

## 🛡 Code of Conduct

Everyone who interacts in this repo (issues, PRs, discussions,
workflows, code reviews) is asked to follow our
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
