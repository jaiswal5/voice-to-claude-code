"""Command-line entry point for voice-to-claude-code.

Use ``python -m voice_to_claude_code`` for any of:

* one-shot dictation (``--duration 5``)
* enter-to-dictate (``--enter``)
* push-to-talk (``--hotkey f5``)
* a daemon session (``--start-key insert --end-key space --quit-key delete``)

The full flag set is described under ``--help``. ``main()`` is also
importable from :mod:`voice_to_code` (legacy compat shim) so that
``python voice_to_code.py …`` keeps working.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Iterable

import numpy as np

from .models_registry import (
    COMPUTE_TYPES,
    list_languages,
    list_supported_models,
)
from .output import emit_text, write_to_doc
from .recorders import (
    DictateController,
    EnterToggleRecorder,
    FixedDurationRecorder,
    HotkeyRecorder,
    Recorder,
)
from .settings import (
    DEFAULT_BACKEND,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_MODEL,
    SETTINGS_PATH,
    apply_settings_to_args,
    save_settings,
)
from .status import emit_status
from .transcribers import available_backends, get_transcriber


# ---------------------------------------------------------------------------
# Cycle helpers
# ---------------------------------------------------------------------------

def _process_audio(audio: np.ndarray, args: argparse.Namespace,
                   out_path: Path | None) -> tuple[str | None, int]:
    """Transcribe + emit + (optionally) write to doc for one buffer."""
    from .transcribers import get_transcriber  # noqa: PLC0415

    if audio.size == 0:
        return None, 0

    if args.verbose:
        peak = float(np.max(np.abs(audio)))
        rms = float(np.sqrt(np.mean(audio ** 2)))
        print(f"[mic] captured peak={peak:.3f} rms={rms:.3f}",
              file=sys.stderr, flush=True)

    try:
        tr = get_transcriber(args.backend, model=args.model,
                             compute_type=args.compute_type)
        transcript = tr.transcribe(
            audio,
            language=args.language,
            initial_prompt=args.initial_prompt or None,
            hotwords=args.hotwords or None,
            verbose=args.verbose,
            condition_on_previous_text=args.cot_pT,
            no_repeat_ngram_size=args.ngram_block,
            repetition_penalty=args.rep_pen,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[err] transcription failed: {exc}", file=sys.stderr)
        return None, 3

    text = transcript.text
    print(f"[whisper] {args.backend} {args.model} "
          f"→ lang={transcript.language!r} "
          f"prob={transcript.language_probability:.2f} "
          f"in {transcript.duration_seconds:.2f}s",
          file=sys.stderr)

    if text:
        emit_text(
            text,
            copy_to_clipboard=args.clipboard,
            paste_into_active=args.paste,
            print_stdout=args.stdout,
        )
        if out_path is not None:
            write_to_doc(out_path, text, new_doc=args.new_doc)
    return text, 0


def _build_recorder(args: argparse.Namespace) -> Recorder:
    """Pick the Recorder class that matches the user's mode."""
    common = dict(sample_rate=16_000, device=args.device)
    if args.hotkey:
        return HotkeyRecorder(
            args.hotkey, max_seconds=args.hotkey_max_seconds,
            wait_seconds=args.hotkey_wait_seconds, **common,
        )
    if args.enter:
        return EnterToggleRecorder(**common)
    if args.duration:
        if args.duration <= 0:
            raise ValueError("--duration must be > 0")
        return FixedDurationRecorder(args.duration, **common)
    raise SystemExit(
        "no capture mode selected — pass one of --duration, --enter, "
        "--hotkey KEY, or --start-key KEY")


def _run_cycle(args: argparse.Namespace, out_path: Path | None,
               recorder: Recorder | None = None) -> tuple[str | None, int]:
    """Record → transcribe → emit one cycle."""
    if recorder is None:
        try:
            recorder = _build_recorder(args)
        except Exception as exc:  # noqa: BLE001
            print(f"[err] recorder init failed: {exc}",
                  file=sys.stderr)
            return None, 2
    audio = recorder.record_one()
    return _process_audio(audio, args, out_path)


def _caller_overrides():
    """Look up shim-level overrides to honour legacy monkey-patches.

    The backward-compat layer (``voice_to_code.py``) re-exports the
    daemon helpers so old call sites keep working. Pytest fixtures
    written against that shim patch attributes like
    ``v2c.DictateController`` and ``v2c._process_audio``. CLI imports
    bound the originals at module load, but those bindings no longer
    observe later ``setattr`` on the shim — so we resolve the live
    attributes here at call time. Falls back to the canonical impls.
    """
    for name in ("voice_to_code", "voice_to_claude_code"):
        mod = sys.modules.get(name)
        if mod is not None:
            return mod
    return None


def _run_dictate_loop(args: argparse.Namespace, out_path: Path | None) -> int:
    """Long-running daemon mode — ``--start-key`` CHANGES the semantics."""
    if not args.start_key:
        print("[err] no --start-key; cannot enter dictation mode.",
              file=sys.stderr)
        return 2

    caller = _caller_overrides()
    controller_cls = getattr(caller, "DictateController", DictateController)
    process_audio = getattr(caller, "_process_audio", _process_audio)

    controller = controller_cls(
        args.start_key, args.end_key, args.quit_key,
        sr=16_000, device=args.device,
    )
    print(
        f"\n[dictate] {args.start_key!r} = start | "
        f"{args.end_key!r} = stop+paste | {args.quit_key!r} = quit\n"
        f"[backend] {getattr(args, 'backend', DEFAULT_BACKEND)} "
        f"model={args.model} lang={args.language}",
        file=sys.stderr, flush=True,
    )

    ok_cycles = 0
    idle_quit_minutes = getattr(args, "idle_quit_minutes", 0) or 0
    idle_quit_seconds = (
        idle_quit_minutes * 60 if idle_quit_minutes > 0 else None)
    started_at = time.perf_counter()

    try:
        while not controller.quit_requested:
            if (idle_quit_seconds is not None
                    and time.perf_counter() - started_at > idle_quit_seconds):
                print(f"[dictate] idle for {idle_quit_minutes:.0f}m — "
                      f"quitting.", file=sys.stderr)
                break
            audio = controller.record_one()
            if controller.quit_requested:
                break
            if audio.size == 0:
                continue
            try:
                text, err = process_audio(audio, args, out_path)
                if err:
                    print(f"[cycle] error ({err}); daemon keeps listening",
                          file=sys.stderr)
                    continue
                if text:
                    ok_cycles += 1
                else:
                    print("[skip] no usable transcript; try again",
                          file=sys.stderr, flush=True)
            finally:
                emit_status("idle")
    except KeyboardInterrupt:
        print("\n[dictate] Ctrl-C; shutting down.",
              file=sys.stderr, flush=True)

    summary = (
        f"\n[dictate] stopped after {ok_cycles} cycle(s)"
        + (f"; doc at {out_path}" if out_path else "")
        + "."
    )
    print(summary, file=sys.stderr, flush=True)
    return 0


# ---------------------------------------------------------------------------
# Argparse
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="voice_to_claude_code",
        description=(
            "Hands-free voice dictation for terminals and code editors. "
            "Any HuggingFace Whisper model accepted; three backends "
            "(faster-whisper, openai-whisper, mlx-whisper) ship "
            "out of the box."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python -m voice_to_claude_code --duration 5\n"
            "  python -m voice_to_claude_code --enter\n"
            "  python -m voice_to_claude_code --hotkey f5\n"
            "  python -m voice_to_claude_code --hotkey space --out notes.md\n"
            "  python -m voice_to_claude_code --list-devices\n"
            "  python -m voice_to_claude_code --list-models\n"
        ),
    )

    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--duration", type=float, default=None,
                      help="record N seconds")
    mode.add_argument("--enter", action="store_true",
                      help="press Enter to start, Enter to stop")
    mode.add_argument("--hotkey", default=None, metavar="KEY",
                      help="press and HOLD KEY to record; release to "
                           "stop (e.g. --hotkey f5)")
    p.add_argument("--hotkey-max-seconds", type=float, default=60.0,
                   help="safety cap for --hotkey recording (default 60)")
    p.add_argument("--hotkey-wait-seconds", type=float, default=None,
                   help="max wait for first press before giving up "
                        "(default: wait forever)")

    p.add_argument("--list-devices", action="store_true",
                   help="list input devices and exit")
    p.add_argument("--list-languages", dest="list_languages",
                   action="store_true",
                   help="show supported languages (code or English name)")
    p.add_argument("--list-models", action="store_true",
                   help="show curated model registry (any HF repo id "
                        "is also accepted via --model)")

    p.add_argument("--paste",
                   action=argparse.BooleanOptionalAction,
                   default=True,
                   help="simulate Ctrl+V into the active window after "
                        "transcription (DEFAULT ON). --no-paste to skip.")
    p.add_argument("--out", default=None, metavar="FILE",
                   help="append each transcript to FILE as a "
                        "timestamped markdown paragraph. With --out "
                        "the hotkey flow becomes a session loop "
                        "(Ctrl-C exits).")
    p.add_argument("--new-doc", dest="new_doc",
                   action="store_true", default=False,
                   help="with --out, overwrite FILE on first write.")

    p.add_argument("--backend", default=DEFAULT_BACKEND,
                   choices=["faster-whisper", "openai-whisper", "mlx-whisper"],
                   help="transcription backend (default %(default)s)")
    p.add_argument("--model", default=DEFAULT_MODEL,
                   help=f"Whisper model slug or HF repo id "
                        f"(default %(default)s). See --list-models.")
    p.add_argument("--language", default="en",
                   help="ISO 639-1 code OR English name; 'auto' to let "
                        "Whisper detect. Default 'en'.")
    p.add_argument("--compute-type", default=DEFAULT_COMPUTE_TYPE,
                   choices=list(COMPUTE_TYPES),
                   help="CTranslate2 compute type "
                        "(faster-whisper only, default %(default)s)")
    p.add_argument("--device", type=int, default=None,
                   help="input device id (default: system default)")

    p.add_argument("--no-warm", dest="warm", action="store_false",
                   default=True,
                   help="skip pre-warming the model at startup.")
    p.add_argument("--no-clipboard", dest="clipboard", action="store_false",
                   help="do not copy transcript to clipboard")
    p.add_argument("--no-stdout", dest="stdout", action="store_false",
                   help="do not print transcript to stdout")
    p.add_argument("--verbose", action="store_true",
                   help="print segment-level timing + mic stats")

    p.add_argument("--initial-prompt", default="",
                   help="prime the Whisper decoder with text "
                        "(e.g. project vocabulary). Empty = no priming.")
    p.add_argument("--hotwords", default="",
                   help="hint phrases that bias the model. Empty = none.")
    p.add_argument("--condition-on-previous-text", dest="cot_pT",
                   type=lambda s: s.lower() in ("1", "true", "yes", "on"),
                   default=False,
                   help="feed prior output as prompt to next window "
                        "(default: False — avoid hallucination chains).")
    p.add_argument("--no-repeat-ngram-size", dest="ngram_block",
                   type=int, default=3,
                   help="block n-gram repeats >= N (default 3).")
    p.add_argument("--repetition-penalty", dest="rep_pen",
                   type=float, default=1.05,
                   help="logit penalty on repeated tokens (default 1.05).")

    p.add_argument("--setup", action="store_true", default=False,
                   help="launch the Tk setup dialog (first-run UI).")

    p.add_argument("--start-key", default=None, metavar="KEY",
                   help="begin DICTATION mode: press this key to begin "
                        "each recording. Pairs with --end-key. No 60s cap.")
    p.add_argument("--end-key", default="f10", metavar="KEY",
                   help="DICTATION mode: stop+paste on this key "
                        "(default 'f10').")
    p.add_argument("--quit-key", default="delete", metavar="KEY",
                   help="DICTATION mode: terminate daemon on this key "
                        "(default 'delete').")
    p.add_argument("--idle-quit-minutes", dest="idle_quit_minutes",
                   type=float, default=10.0,
                   help="DICTATION mode: idle-quit timeout minutes "
                        "(default 10; 0 disables).")

    return p


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------

def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)

    if getattr(args, "setup", False):
        try:
            from .setup_ui import run_setup_ui  # noqa: PLC0415
            new_settings = run_setup_ui()
            save_settings(new_settings)
            print("[setup] updated; launch the daemon to apply.",
                  file=sys.stderr, flush=True)
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"[setup] UI failed: {exc}", file=sys.stderr, flush=True)
            return 4

    apply_settings_to_args(
        args,
        defaults={
            "model": DEFAULT_MODEL,
            "backend": DEFAULT_BACKEND,
            "language": "en",
            "compute_type": DEFAULT_COMPUTE_TYPE,
            "end_key": "f10",
            "quit_key": "delete",
            "start_key": None,
            "idle_quit_minutes": 10.0,
        },
    )

    if args.list_devices:
        from .audio import list_input_devices  # noqa: PLC0415
        return list_input_devices()
    if getattr(args, "list_languages", False):
        return list_languages()
    if getattr(args, "list_models", False):
        return list_supported_models()

    # If a default backend is unavailable (e.g. python-only env on Windows
    # tries mlx-whisper), fall back to the first that is. Tell the user.
    avail = available_backends()
    if args.backend not in avail:
        if args.backend == DEFAULT_BACKEND:
            args.backend = "faster-whisper"  # default is always available
        else:
            print(
                f"[err] backend {args.backend!r} requested but its "
                f"dependency is not installed. Available: {avail}",
                file=sys.stderr,
            )
            return 5

    if getattr(args, "warm", True):
        from .settings import SETTINGS_PATH  # noqa: F401, PLC0415
        t0 = time.perf_counter()
        try:
            tr = get_transcriber(args.backend, model=args.model,
                                 compute_type=args.compute_type)
            tr.warm_up()
        except Exception as exc:  # noqa: BLE001
            print(f"[warm] failed: {exc}", file=sys.stderr, flush=True)
        else:
            print(f"[warm] {args.backend} {args.model} ready in "
                  f"{time.perf_counter() - t0:.1f}s",
                  file=sys.stderr, flush=True)

    out_path = Path(args.out) if args.out else None

    if args.start_key:
        return _run_dictate_loop(args, out_path)

    if out_path is not None and args.hotkey:
        ok_cycles = 0
        try:
            recorder: Recorder = _build_recorder(args)
            while True:
                text, err = _run_cycle(args, out_path, recorder)
                if err:
                    print(f"[cycle] error ({err}); continuing",
                          file=sys.stderr)
                    continue
                if text:
                    if out_path is not None:
                        write_to_doc(out_path, text, new_doc=args.new_doc)
                    ok_cycles += 1
                else:
                    print("[skip] no usable transcript — press again",
                          file=sys.stderr)
        except KeyboardInterrupt:
            print(
                f"\n[session] stopped after {ok_cycles} cycle(s); "
                f"doc at {out_path}",
                file=sys.stderr,
            )
            return 0

    text, err = _run_cycle(args, out_path)
    if err:
        return err
    if text and out_path is not None:
        write_to_doc(out_path, text, new_doc=args.new_doc)
    return 0


__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
