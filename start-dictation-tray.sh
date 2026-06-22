#!/usr/bin/env bash
# start-dictation-tray.sh — dictation daemon with system-tray indicator
# (macOS / Linux; tray support is best-effort on X11 / KDE / GNOME).

set -eu
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
PYW="${PYTHONW:-python3}"

if [ ! -f "$HOME/.voice_to_code_settings.json" ]; then
    echo "[setup] first run detected — opening model picker..."
    "$PY" -m voice_to_claude_code --setup || true
fi

exec "$PYW" -m voice_to_claude_code.tray \
    --start-key insert \
    --end-key space \
    --quit-key delete \
    --model base.en \
    --backend faster-whisper \
    --language en \
    --out notes.md \
    > voice_to_code_tray.log 2>&1
