"""Test the DictateController + dictation daemon end-to-end.

This file lives in: C:/Users/DELL/OneDrive/Desktop/voice-to-code/test_dictation.py
Run with: python test_dictation.py

The DictateController relies on pynput.keyboard.Listener, which on
Windows requires a real keyboard hook (and the user's interactive
session — not a Bash subprocess). We instead drive the controller by
calling ``_on_press(fake_key)`` directly, sidestepping the listener.

For audio we monkeypatch ``sounddevice.InputStream`` to a fake that
emits a deterministic tone at recording start and stops on release.
"""
from __future__ import annotations

import sys
import threading
import time
import numpy as np
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_to_code as v2c
from pynput.keyboard import Key


def test_controller_state_machine():
    """START toggles recording on; END toggles it off; quit kills."""
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)

    # Idle initially.
    assert ctrl.quit_requested is False

    # First START latches recording.
    ctrl._on_press(Key.f9)
    with ctrl._lock:
        assert ctrl._state["recording"] is True
        assert ctrl._start_event.is_set()
    print("[PASS] START toggles recording on")

    # Auto-repeat events on the same key don't toggle further.
    for _ in range(3):
        ctrl._on_press(Key.f9)
    with ctrl._lock:
        assert ctrl._state["recording"] is True, "auto-repeat should not flip state"
    print("[PASS] START auto-repeats are no-ops")

    # END toggles recording off.
    ctrl._on_press(Key.f10)
    with ctrl._lock:
        assert ctrl._state["recording"] is False
        assert ctrl._end_event.is_set()
    print("[PASS] END toggles recording off")

    # Spurious END when not recording is a no-op (no extra signal).
    ctrl._on_press(Key.f10)
    print("[PASS] extra END when idle is harmless")


def test_quit_key_sets_quit_requested():
    """F12 (quit) flips controller.quit_requested=True and returns False."""
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    assert ctrl.quit_requested is False
    ret = ctrl._on_press(Key.f12)
    assert ret is False, "returning False from on_press stops the listener"
    assert ctrl.quit_requested is True
    print("[PASS] quit_key stops listener and sets flag")


def test_audio_callback_records_only_when_recording():
    """Recording is gated by state["recording"] under the lock."""
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    fake_chunk = np.ones(64, dtype="float32") * 0.4

    # Not recording: callback does not buffer.
    ctrl._audio_callback(fake_chunk, 64, None, None)
    assert len(ctrl._chunks) == 0, "chunks list should be empty when idle"

    # Latch recording: callback appends.
    ctrl._on_press(Key.f9)
    ctrl._audio_callback(fake_chunk, 64, None, None)
    assert len(ctrl._chunks) == 1
    print("[PASS] audio callback gated by recording state")


def test_record_one_returns_audio_buffer():
    """Simulated START -> audio callback -> END yields a buffer."""
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    fake_chunk = np.ones(64, dtype="float32") * 0.4

    # Patch sd.InputStream to a fake that pushes a fake chunk through
    # the callback immediately after entering the context.
    class FakeStream:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.callback = kwargs.get("callback")
        def __enter__(self):
            self.callback(fake_chunk, 64, None, None)
            return self
        def __exit__(self, *exc):
            return False

    orig_stream = v2c.sd.InputStream
    v2c.sd.InputStream = FakeStream

    try:
        # Drive START in a background thread (because record_one blocks).
        driver = threading.Thread(target=lambda: (
            ctrl._on_press(Key.f9),
            time.sleep(0.05),
            # Append a pre-recorded chunk to simulate during-recording audio.
            ctrl._audio_callback(fake_chunk, 64, None, None),
            time.sleep(0.05),
            ctrl._on_press(Key.f10),
        ))
        driver.start()
        audio = ctrl.record_one()
        driver.join(timeout=2.0)
    finally:
        v2c.sd.InputStream = orig_stream

    assert audio.dtype == "float32"
    assert audio.size > 0, "should have non-empty buffer"
    peak = float(np.max(np.abs(audio)))
    # float32 0.4 is approximately 0.4000000059604645, so use isclose.
    assert abs(peak - 0.4) < 1e-5, f"expected ~0.4, got {peak}"
    print(f"[PASS] record_one yields non-empty audio (peak={peak})")


def test_idle_no_start_yields_empty():
    """When no START arrives within the listener timeout, record_one
    returns an empty array."""
    # We give the listener a quick chance to start by simulating fail:
    # don't send any START, just call record_one. To make the test
    # fast we monkeypatch start_event.wait to return False immediately.
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)

    # Force the start_event to time out instantly.
    orig_wait = ctrl._start_event.wait
    ctrl._start_event.wait = lambda timeout=None: False  # always timeout
    try:
        audio = ctrl.record_one()
    finally:
        ctrl._start_event.wait = orig_wait
    assert audio.size == 0
    print("[PASS] no START in time -> empty buffer (not stuck)")


def test_dictation_loop_end_to_end(tmp_path: Path):
    """Run _run_dictate_loop with a stubbed _process_audio.

    We don't want to actually load faster-whisper inside the test, so
    _process_audio is replaced with a fake that records what it gets
    called with and forces KeyboardInterrupt on the third call.
    """
    out_path = tmp_path / "dict.md"

    class Args:
        start_key = "f9"
        end_key = "f10"
        quit_key = "f12"
        model = "base.en"
        language = "en"
        compute_type = "int8"
        device = None
        verbose = False
        cot_pT = False
        ngram_block = 3
        rep_pen = 1.05
        initial_prompt = ""
        hotwords = ""
        clipboard = True
        paste = True
        stdout = False
    args = Args()

    fake_audio = np.ones(64, dtype="float32") * 0.3
    cycles = []

    class FakeController:
        quit_requested = False
        def record_one(self):
            if len(cycles) >= 3:
                raise KeyboardInterrupt
            cycles.append("audio")
            return fake_audio

    def fake_process(audio, a, op):
        # Mimic the contract: returns (text, err) and writes to doc.
        if audio.size == 0:
            return ("", 0)
        text = f"text-{len(cycles)}"
        if op is not None:
            v2c.write_to_doc(op, text, new_doc=getattr(a, "new_doc", False))
        return (text, 0)

    with mock.patch.object(v2c, "DictateController", return_value=FakeController()), \
         mock.patch.object(v2c, "_process_audio", side_effect=fake_process):
        rc = v2c._run_dictate_loop(args, out_path)

    assert rc == 0
    assert len(cycles) == 3, f"expected 3 cycles, got {len(cycles)}"
    content = out_path.read_text(encoding="utf-8")
    assert "text-1" in content
    assert "text-2" in content
    print(f"[PASS] dictation loop handled {len(cycles)} cycles and wrote doc")


def test_emit_status_dispatches_to_all_listeners():
    """add_status_listener registers; _emit_status fans out to all."""
    recorded = []
    v2c.add_status_listener(lambda s: recorded.append(("a", s)))
    v2c.add_status_listener(lambda s: recorded.append(("b", s)))
    v2c._emit_status("recording")
    v2c._emit_status("idle")
    # Both listeners saw both transitions, in registration order.
    a = [s for tag, s in recorded if tag == "a"]
    b = [s for tag, s in recorded if tag == "b"]
    assert a == ["recording", "idle"], a
    assert b == ["recording", "idle"], b
    print("[PASS] _emit_status fans out to every listener")


def test_dictate_controller_emits_recording_on_start():
    """START key fired through _on_press → 'recording' status."""
    events = []
    v2c.add_status_listener(events.append)
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    try:
        ctrl._on_press(Key.f9)
        assert "recording" in events, events
    finally:
        ctrl._state["quit_requested"] = True
        ctrl._end_event.set()
        if ctrl._listener is not None:
            try:
                ctrl._listener.stop()
            except Exception:
                pass
    print("[PASS] START -> 'recording' status emitted")


def test_dictate_controller_emits_transcribing_on_end():
    """END key after a START → 'transcribing' status (in order)."""
    events = []
    v2c.add_status_listener(events.append)
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    try:
        ctrl._on_press(Key.f9)
        ctrl._on_press(Key.f10)
        # Order matters: recording must come before transcribing.
        rec_idx = events.index("recording")
        tran_idx = events.index("transcribing")
        assert rec_idx < tran_idx, (
            f"recording={rec_idx} should precede transcribing={tran_idx}"
        )
    finally:
        ctrl._state["quit_requested"] = True
        ctrl._end_event.set()
        if ctrl._listener is not None:
            try:
                ctrl._listener.stop()
            except Exception:
                pass
    print("[PASS] END -> 'transcribing' status emitted (after recording)")


def test_dictate_controller_emits_quitting_on_quit_key():
    """F12 → 'quitting' status."""
    events = []
    v2c.add_status_listener(events.append)
    ctrl = v2c.DictateController("f9", "f10", "f12", sr=16000, device=None)
    # F12 quits; the listener stop() is fine to skip in test (daemon
    # is what we test, not the pynput listener lifecycle).
    ctrl._on_press(Key.f12)
    assert "quitting" in events, events
    # Cleanup
    if ctrl._listener is not None:
        try:
            ctrl._listener.stop()
        except Exception:
            pass
    print("[PASS] F12 -> 'quitting' status emitted")


def test_status_listener_exception_does_not_crash_daemon():
    """A throwing listener must not break subsequent state emissions."""
    fired = []

    def bad(state):
        raise RuntimeError(f"intentional from {state}")

    def good(state):
        fired.append(state)

    v2c.add_status_listener(bad)
    v2c.add_status_listener(good)
    v2c._emit_status("recording")
    v2c._emit_status("idle")
    # The good listener should still have received both events even
    # though the bad one raised.
    assert fired == ["recording", "idle"], fired
    print("[PASS] throwing listener does not block subsequent listeners")


def test_parse_hotkey_accepts_pause():
    """--start-key pause must resolve to pynput.Key.pause."""
    from pynput.keyboard import Key
    assert v2c._parse_hotkey("pause") is Key.pause
    print("[PASS] _parse_hotkey('pause') -> Key.pause")


def test_parse_hotkey_accepts_f_keys_and_lowercase():
    """Any pynput Key name should parse regardless of case."""
    from pynput.keyboard import Key
    assert v2c._parse_hotkey("f9") is Key.f9
    assert v2c._parse_hotkey("F13") is Key.f13
    assert v2c._parse_hotkey("scroll_lock") is Key.scroll_lock
    assert v2c._parse_hotkey("insert") is Key.insert
    print("[PASS] _parse_hotkey case-insensitive across F-keys + extras")


def test_parse_hotkey_accepts_single_letters():
    """Typeable characters route through KeyCode.from_char."""
    obj = v2c._parse_hotkey("z")
    # KeyCode does not have an exact __eq__ across runs, but char
    # comparison works.
    from pynput.keyboard import KeyCode
    assert isinstance(obj, KeyCode)
    assert obj.char == "z"
    print("[PASS] _parse_hotkey('z') -> KeyCode('z')")


def test_parse_hotkey_rejects_bogus_name():
    """Unknown key names raise ValueError so misconfigurations surface."""
    import pytest
    with pytest.raises(ValueError):
        v2c._parse_hotkey("hyper_f")
    print("[PASS] bogus key name raises ValueError")


def test_default_start_key_keeps_single_shot_doctrine():
    """argparse default for --start-key is None so single-shot
    invocations like ``python voice_to_code.py --duration 5`` don't
    silently enter daemon mode."""
    parser = v2c.build_parser()
    args = parser.parse_args([])
    assert args.start_key is None, (
        "--start-key default must be None so the script stays "
        "single-shot when no daemon flag is given"
    )
    print("[PASS] --start-key default is None (single-shot safe)")


if __name__ == "__main__":
    import tempfile
    test_controller_state_machine()
    test_quit_key_sets_quit_requested()
    test_audio_callback_records_only_when_recording()
    test_record_one_returns_audio_buffer()
    test_idle_no_start_yields_empty()
    with tempfile.TemporaryDirectory() as tmp:
        test_dictation_loop_end_to_end(Path(tmp))
    test_emit_status_dispatches_to_all_listeners()
    test_dictate_controller_emits_recording_on_start()
    test_dictate_controller_emits_transcribing_on_end()
    test_dictate_controller_emits_quitting_on_quit_key()
    test_status_listener_exception_does_not_crash_daemon()
    test_parse_hotkey_accepts_pause()
    test_parse_hotkey_accepts_f_keys_and_lowercase()
    test_parse_hotkey_accepts_single_letters()
    test_parse_hotkey_rejects_bogus_name()
    test_default_start_key_keeps_single_shot_doctrine()
    print("\nALL DICTATION TESTS PASSED")
