# Examples

Runnable, copy-pastable recipes that exercise the public API. Each
file is a complete, self-contained script — read top-to-bottom, or run
it directly.

| # | File | What it demonstrates |
| ---: | --- | --- |
| 01 | `01_transcribe_a_file.py` | One-shot transcription of a single WAV file (the "hello, world") |
| 02 | `02_batch_transcribe_folder.py` | Bulk-process every WAV in a directory into one output file |
| 03 | `03_reuse_loaded_model.py` | Preload a Whisper model once, reuse it across many calls |
| 04 | `04_listen_to_status.py` | Subscribe to daemon status events while it runs |

---

## How to run them

```bash
# Install the package locally
pip install -e .

# Run an example
python examples/01_transcribe_a_file.py recording.wav
python examples/02_batch_transcribe_folder.py ./memos/ ./out.txt
python examples/03_reuse_loaded_model.py recording1.wav recording2.wav
python examples/04_listen_to_status.py
```

Some examples need a real microphone (`04_listen_to_status.py`) or
real audio files (the others). Substitute your own recordings in;
they don't ship with the repo.

---

## How each one is structured

Each example file:

1. **Has a docstring** explaining what it shows and how to run it.
2. **Imports from the public API** — never from private `_private`
   modules, so the example keeps working if internals are refactored.
3. **Returns an exit code** so they play nicely with CI.

The patterns you'll see — `transcribe_file()`, the
`get_transcriber()` registry, the `add_status_listener()` fan-out —
are the same primitives the CLI daemon uses internally. They are the
right interface for building your own tools on top.

---

## Recipe cards

### Batch-transcribing a folder with auto language detect

```python
from pathlib import Path
from voice_to_claude_code import transcribe_file

for wav in sorted(Path("./memos").glob("*.wav")):
    text = transcribe_file(wav, model="small", language="auto")
    print(wav.name, "->", text.strip())
```

`language="auto"` lets Whisper detect per-clip — useful when the folder
is mixed English + foreign-language.

### Emitting to clipboard with Ctrl+V in one call

```python
from voice_to_claude_code.output import emit_text

emit_text("hello", copy_to_clipboard=True, paste_into_active=True)
```

Useful in scripts that want the same "dump into the focused window"
behaviour the daemon has.

### Custom hotkey mapping (Shift+Insert to start)

```python
from pynput.keyboard import Key, KeyCode
from voice_to_claude_code.recorders import DictateController
from voice_to_claude_code.cli import _parse_hotkey

# Multiple keys per role — group combining is left as a TODO at the
# Transcriber level for now; this example keeps one key per role.
ctrl = DictateController("insert", "space", "delete",
                         sample_rate=16_000, device=None)
```
