"""System-tray indicator wrapper + indicator class.

Spawns a daemon thread that hosts the ``vtc`` daemon under the hood
plus a pystray icon: gray = idle, red = recording, amber =
transcribing, blue = quitting. Right-click menu exposes a
"Quit daemon" item as a redundant way to terminate.

Public surface (also exercised by ``tests/test_tray_indicator.py``):

* :class:`TrayIndicator` — host object, holds the pystray.Icon
* module-level constants ``_COLOR_*``, ``_ICON_SIZE``, ``_TOOLTIPS``
* :func:`_draw_icon`
* :func:`_build_tray_argparser`
* :func:`_forward_args`
* :func:`main` — entry point for the ``vtc-tray`` console script
"""

from __future__ import annotations

import argparse
import sys
import threading
from typing import Optional


# ---------------------------------------------------------------------------
# Constants — exposed because the test suite (and a few external scripts
# that paint their own icons) import them.
# ---------------------------------------------------------------------------

_ICON_SIZE = 64

#: Distinct RGB tuples so the tray communicates state even on greyscale
#: taskbars. The R channel alone discriminates all four states.
_COLOR_IDLE         = ( 90, 130, 128)
_COLOR_RECORDING    = (220,  60,  60)
_COLOR_TRANSCRIBING = (245, 195,  68)
_COLOR_QUITTING     = ( 60, 120, 220)

#: Status-bar text for each state. Read by set_state().
_TOOLTIPS: dict[str, str] = {
    "idle":         "Voice to code — idle",
    "recording":    "Voice to code — recording  ●",
    "transcribing": "Voice to code — transcribing  ◐",
    "quitting":     "Voice to code — quitting  ⏹",
}


# ---------------------------------------------------------------------------
# Icon rendering
# ---------------------------------------------------------------------------

def _draw_icon(color: tuple[int, int, int], pulse: bool = False):
    """Return a ``size x size`` RGBA ``PIL.Image`` for ``color``.

    The base is a filled circle. When ``pulse`` is True (recording
    state) we add an inner arc so the icon is visually distinct even
    on the same fill — colour-blind-safe.
    """
    from PIL import Image, ImageDraw  # noqa: PLC0415
    size = _ICON_SIZE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, size - 4, size - 4), fill=(*color, 255))
    if pulse:
        # Recording indicator — inner band of darker red.
        ins = 10
        draw.ellipse(
            (ins, ins, size - ins, size - ins),
            outline=(255, 255, 255, 220), width=3,
        )
    return img


# ---------------------------------------------------------------------------
# TrayIndicator
# ---------------------------------------------------------------------------

class TrayIndicator:
    """Owns the pystray icon and proxies status updates to it."""

    _VALID_STATES = frozenset({"idle", "recording", "transcribing", "quitting"})

    def __init__(self) -> None:
        # Imported lazily so importing this module doesn't require pystray.
        import pystray  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415

        self._state = "idle"
        self._images = {
            "idle":         _draw_icon(_COLOR_IDLE),
            "recording":    _draw_icon(_COLOR_RECORDING, pulse=True),
            "transcribing": _draw_icon(_COLOR_TRANSCRIBING),
            "quitting":     _draw_icon(_COLOR_QUITTING),
        }
        self._icon = pystray.Icon(
            "voice-to-claude-code",
            icon=self._images["idle"],
            title=_TOOLTIPS["idle"],
            menu=self._build_menu(),
        )

    # ---- state plumbing ---------------------------------------------------

    def set_state(self, state: str) -> None:
        """Update the icon image, tooltip, and menu to match ``state``."""
        if state not in self._VALID_STATES:
            return  # defensive no-op
        self._state = state
        try:
            self._icon.icon = self._images[state]
            self._icon.title = _TOOLTIPS[state]
            self._icon.menu = self._build_menu()
        except Exception:
            pass

    def notify(self, state: str) -> None:
        """Adapter for :func:`voice_to_claude_code.add_status_listener`."""
        self.set_state(state)

    # ---- menu -------------------------------------------------------------

    def _status_label(self) -> str:
        return f"Status: {self._state}"

    def _build_menu(self):
        import pystray  # noqa: PLC0415
        return pystray.Menu(lambda: (
            pystray.MenuItem(self._status_label(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit daemon", lambda _icon, _item: self._request_quit()),
        ))

    # ---- lifecycle --------------------------------------------------------

    def _request_quit(self) -> None:
        """Menu callback: flip to 'quitting', then stop the icon loop."""
        self.set_state("quitting")
        try:
            self._icon.stop()
        except Exception:
            pass

    def request_quit_any(self) -> None:
        """External quit trigger used by tray.run() in tests."""
        self._request_quit()

    def run(self) -> None:
        try:
            self._icon.run()
        except Exception:
            pass

    def run_detached(self, stop_event: threading.Event) -> None:
        """Run on a thread, return when ``stop_event`` is set."""
        import threading  # noqa: PLC0415
        t = threading.Thread(target=self.run, daemon=True,
                             name="vtc-tray-icon")
        t.start()
        try:
            stop_event.wait()
        finally:
            try:
                self._icon.stop()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Argument parsing for the wrapper
# ---------------------------------------------------------------------------

def _build_tray_argparser() -> argparse.ArgumentParser:
    """Parser used by ``vtc-tray`` to forward flags to the inner daemon."""
    p = argparse.ArgumentParser(prog="vtc-tray")
    # The daemon flags we want to forward. ``dest=`` keeps them in
    # ``args.model`` etc. just like the inner parser uses.
    p.add_argument("--start-key", default=None)
    p.add_argument("--end-key", default="f10")
    p.add_argument("--quit-key", default="delete")
    p.add_argument("--model", default="base.en")
    p.add_argument("--backend", default="faster-whisper")
    p.add_argument("--language", default="en")
    p.add_argument("--out", default=None)
    p.add_argument("--no-paste", dest="paste", action="store_false", default=True)
    p.add_argument("--no-clipboard", dest="clipboard",
                   action="store_false", default=True)
    return p


def _forward_args(args: argparse.Namespace) -> list[str]:
    """Convert parsed wrapper args into the inner CLI's argv list."""
    inner: list[str] = []
    def add(flag: str, value, *, include: bool = True) -> None:
        if include and value is not None:
            inner.extend([flag, str(value)])
    add("--start-key",  args.start_key)
    add("--end-key",    args.end_key)
    add("--quit-key",   args.quit_key)
    add("--model",      args.model)
    add("--backend",    args.backend)
    add("--language",   args.language)
    add("--out",        args.out)
    if not getattr(args, "paste", True):
        inner.append("--no-paste")
    if not getattr(args, "clipboard", True):
        inner.append("--no-clipboard")
    return inner


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(argv: Optional[list[str]] = None) -> int:
    """Run the daemon in a background thread and host a pystray icon."""
    args = _build_tray_argparser().parse_args(
        list(argv) if argv is not None else sys.argv[1:]
    )

    try:
        import pystray  # noqa: F401, PLC0415
        from PIL import Image  # noqa: F401, PLC0415
    except Exception as exc:  # noqa: BLE001
        print(
            "[tray] pystray + Pillow are required for the tray wrapper. "
            f"`pip install voice-to-claude-code[tray]`. Got: {exc}",
            file=sys.stderr, flush=True,
        )
        return 6

    from .cli import main as daemon_main  # noqa: PLC0415
    from .status import add_status_listener  # noqa: PLC0415

    indicator = TrayIndicator()
    add_status_listener(indicator.notify)

    stop_event = threading.Event()
    inner_argv = _forward_args(args)

    def _daemon_thread() -> None:
        try:
            daemon_main(inner_argv)
        finally:
            stop_event.set()

    t = threading.Thread(target=_daemon_thread, daemon=True, name="vtc-daemon")
    t.start()

    try:
        indicator.run_detached(stop_event)
    finally:
        stop_event.set()
        t.join(timeout=5.0)
    return 0


__all__ = [
    "TrayIndicator",
    "_COLOR_IDLE",
    "_COLOR_RECORDING",
    "_COLOR_TRANSCRIBING",
    "_COLOR_QUITTING",
    "_ICON_SIZE",
    "_TOOLTIPS",
    "_build_menu",
    "_build_tray_argparser",
    "_draw_icon",
    "_forward_args",
    "main",
]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
