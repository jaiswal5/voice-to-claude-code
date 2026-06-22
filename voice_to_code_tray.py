"""Backward-compat shim — ``python voice_to_code_tray.py`` still works.

Re-exports the legacy module-level names AND the historical
:class:`TrayIndicator` class so existing tests and integrations keep
running unchanged.
"""

from __future__ import annotations

import sys

from voice_to_claude_code.tray import (  # noqa: F401
    TrayIndicator,
    _COLOR_IDLE,
    _COLOR_RECORDING,
    _COLOR_TRANSCRIBING,
    _COLOR_QUITTING,
    _ICON_SIZE,
    _TOOLTIPS,
    _build_tray_argparser,
    _draw_icon,
    _forward_args,
    main,
)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
