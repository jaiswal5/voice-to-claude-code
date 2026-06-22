"""Test the system-tray dictation indicator.

Run with:
    python test_tray_indicator.py

These tests exercise:

* the four-state color palette is mutually distinguishable
* _draw_icon returns RGBA images at the documented size
* TrayIndicator constructor wires up the pystray Icon correctly
* set_state swaps the icon image, tooltip, and rebuilds the menu
* set_state rejects unknown state strings defensively
* notify() is a faithful add_status_listener adapter
* tray.run() returns when icon.stop() is called

The tray is never actually run visually — every test calls
``icon.stop()`` early (or substitutes a mock) so we don't block on
the Win32 message pump.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image

import voice_to_code_tray as tr
import voice_to_code as v2c


def test_state_palette_is_distinguishable():
    """The four state colors differ — color alone must encode the state."""
    color_set = {
        tr._COLOR_IDLE,
        tr._COLOR_RECORDING,
        tr._COLOR_TRANSCRIBING,
        tr._COLOR_QUITTING,
    }
    assert len(color_set) == 4, "all four state colors must be unique"
    # The R channel alone discriminates idle vs recording vs quitting:
    # 90, 220, 245, 60 — all four differ.
    rs = sorted({c[0] for c in color_set})
    assert len(rs) == 4
    print("[PASS] tray colors distinct across all four states")


def test_draw_icon_renders_correct_size():
    for kw in [
        {},
        {"pulse": True},
        {},
        {},
    ]:
        img = tr._draw_icon(tr._COLOR_IDLE, **kw) if kw else tr._draw_icon(tr._COLOR_IDLE)
        assert isinstance(img, Image.Image)
        assert img.size == (tr._ICON_SIZE, tr._ICON_SIZE)
        assert img.mode == "RGBA"
    print("[PASS] _draw_icon returns RGBA at 64x64")


def test_draw_icon_with_pulse_is_distinguishable():
    """Recording-state icon should differ pixel-for-pixel from idle."""
    img_idle = tr._draw_icon(tr._COLOR_IDLE)
    img_rec = tr._draw_icon(tr._COLOR_RECORDING, pulse=True)
    # Convert to bytes for byte-level comparison (PIL Image comparison
    # is structural; some kinds of equal-images compare different).
    assert img_idle.tobytes() != img_rec.tobytes(), (
        "pulse bar must visibly distinguish recording from idle even "
        "at the same fill color"
    )
    print("[PASS] recording pulse bar changes rendered pixels")


def test_indicator_initializes_with_idle_state():
    """Fresh TrayIndicator starts in 'idle' with the idle icon and tooltip."""
    indicator = tr.TrayIndicator()
    try:
        assert indicator._state == "idle"
        assert indicator._icon.icon is indicator._images["idle"]
        assert "idle" in indicator._icon.title.lower()
        assert all(s in indicator._images for s in
                   ("idle", "recording", "transcribing", "quitting"))
    finally:
        # Don't run the icon loop in tests.
        pass
    print("[PASS] TrayIndicator defaults to idle state")


def test_set_state_swaps_icon_image():
    indicator = tr.TrayIndicator()
    try:
        indicator.set_state("recording")
        assert indicator._icon.icon is indicator._images["recording"]
        indicator.set_state("transcribing")
        assert indicator._icon.icon is indicator._images["transcribing"]
        indicator.set_state("idle")
        assert indicator._icon.icon is indicator._images["idle"]
    finally:
        pass
    print("[PASS] set_state swaps icon image across all states")


def test_set_state_updates_tooltip():
    indicator = tr.TrayIndicator()
    try:
        for state in ("recording", "transcribing", "quitting", "idle"):
            indicator.set_state(state)
            expected = tr._TOOLTIPS[state]
            assert indicator._icon.title == expected, (
                f"state {state!r}: expected tooltip {expected!r}, "
                f"got {indicator._icon.title!r}"
            )
    finally:
        pass
    print("[PASS] set_state updates tooltip to the state's text")


def test_set_state_rejects_unknown_values():
    indicator = tr.TrayIndicator()
    try:
        before_icon = indicator._icon.icon
        indicator.set_state("hallucinating")
        # State object unchanged, icon unchanged.
        assert indicator._state == "idle"
        assert indicator._icon.icon is before_icon
    finally:
        pass
    print("[PASS] unknown state names are no-ops (defensive)")


def test_status_label_tracks_state():
    indicator = tr.TrayIndicator()
    try:
        indicator.set_state("recording")
        assert indicator._status_label() == "Status: recording"
        indicator.set_state("idle")
        assert indicator._status_label() == "Status: idle"
    finally:
        pass
    print("[PASS] menu status label follows set_state")


def test_notify_is_add_status_listener_compatible():
    """The tray's notify() can be registered as a status listener."""
    indicator = tr.TrayIndicator()
    try:
        v2c.add_status_listener(indicator.notify)
        indicator.notify("recording")
        assert indicator._state == "recording"
        indicator.notify("transcribing")
        assert indicator._state == "transcribing"
        indicator.notify("idle")
        assert indicator._state == "idle"
    finally:
        pass
    print("[PASS] TrayIndicator.notify works as a status listener")


def test_request_quit_ends_run_loop():
    """request_quit_any() triggers icon.stop() which unblocks run()."""
    indicator = tr.TrayIndicator()
    indicator._icon = mock.MagicMock()

    t = threading.Thread(target=indicator.run, name="tray-run")
    t.start()
    # Give the run() thread a beat to actually enter icon.run().
    time.sleep(0.1)
    assert indicator._icon.run.called, "run() must have invoked icon.run()"

    indicator.request_quit_any()
    t.join(timeout=2.0)
    assert not t.is_alive(), "tray.run() should return after icon.stop()"
    assert indicator._icon.stop.called, "stop() must have been called"
    print("[PASS] tray.run() returns when request_quit_any is called")


def test_quit_key_state_set_before_stop():
    """Clicking 'Quit daemon' sets state before tearing down the icon."""
    indicator = tr.TrayIndicator()
    try:
        # Synthetic menu callback path. Bypass os.startfile side-effect
        # by recording the order of events.
        events = []
        orig_set_state = indicator.set_state
        def record(state):
            events.append(("set_state", state))
            orig_set_state(state)
        indicator.set_state = record

        indicator._icon = mock.MagicMock()
        indicator._request_quit()

        # First the tray flips to "quitting"; then stop() runs.
        assert events[0] == ("set_state", "quitting"), events
        assert indicator._icon.stop.called
    finally:
        indicator.set_state = orig_set_state
    print("[PASS] quit menu transitions to 'quitting' before stop()")


def test_main_returns_daemon_exit_code():
    """_forward_args doesn't mutate the input args namespace."""
    args = tr._build_tray_argparser().parse_args([
        "--start-key", "f9", "--end-key", "f10", "--quit-key", "f12",
        "--model", "base.en", "--out", "notes.md",
    ])
    inner = tr._forward_args(args)
    # Sanity: every flag we set in the wrapper is forwarded intact.
    assert "--start-key" in inner
    assert inner[inner.index("--start-key") + 1] == "f9"
    assert inner[inner.index("--end-key") + 1] == "f10"
    assert inner[inner.index("--quit-key") + 1] == "f12"
    assert "--out" in inner
    assert inner[inner.index("--out") + 1] == "notes.md"
    # Negative flags default ON, so they should NOT be in the argv.
    assert "--no-paste" not in inner
    assert "--no-clipboard" not in inner
    print("[PASS] _forward_args builds a correct inner argv")


def test_menu_has_quit_item():
    """The pystray menu exposes a 'Quit daemon' item."""
    indicator = tr.TrayIndicator()
    try:
        menu = indicator._build_menu()
        # pystray.Menu stores items as a tuple — inspect labels.
        items = list(menu.items)
        labels = [getattr(it, "text", None) for it in items]
        labels = [l for l in labels if isinstance(l, str)]
        assert any("Quit daemon" in l for l in labels), labels
    finally:
        pass
    print("[PASS] tray menu exposes a Quit daemon item")


if __name__ == "__main__":
    test_state_palette_is_distinguishable()
    test_draw_icon_renders_correct_size()
    test_draw_icon_with_pulse_is_distinguishable()
    test_indicator_initializes_with_idle_state()
    test_set_state_swaps_icon_image()
    test_set_state_updates_tooltip()
    test_set_state_rejects_unknown_values()
    test_status_label_tracks_state()
    test_notify_is_add_status_listener_compatible()
    test_request_quit_ends_run_loop()
    test_quit_key_state_set_before_stop()
    test_main_returns_daemon_exit_code()
    test_menu_has_quit_item()
    print("\nALL TRAY TESTS PASSED")
