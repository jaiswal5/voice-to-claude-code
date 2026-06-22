#!/usr/bin/env bash
# start-dictation.sh — headless dictation daemon launcher (macOS / Linux).
#
# Run:
#   ./start-dictation.sh

set -eu
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"

if [ ! -f "$HOME/.voice_to_code_settings.json" ]; then
    echo "[setup] first run detected — opening model picker..."
    "$PY" -m voice_to_claude_code --setup || true
fi

"$PY" -m voice_to_claude_code \
    --start-key insert \
    --end-key space \
    --quit-key delete \
    --model base.en \
    --backend faster-whisper \
    --language en \
    --out notes.md \
    > voice_to_code.log 2>&1

echo "[vtc] daemon exited. See voice_to_code.log for details."
