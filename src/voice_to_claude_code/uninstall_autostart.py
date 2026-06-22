"""uninstall_autostart.py — remove the Voice-to-Claude-Code Startup hook.

Companion to ``install_autostart.py``. Run once to unregister and the
daemon will stop launching on Windows login. The user can re-register
with the installer side at any time.

For a one-line shell invocation:

    python -m voice_to_claude_code.uninstall_autostart
"""

from __future__ import annotations

from voice_to_claude_code.install_autostart import uninstall

if __name__ == "__main__":
    uninstall()
