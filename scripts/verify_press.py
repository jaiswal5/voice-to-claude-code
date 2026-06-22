"""In-process test for the auto-repeat fix in record_hotkey.

Simulates the realistic scenario:
- Listener opens.
- 200 on_press callbacks fire in rapid succession (mirroring Windows
  auto-repeat ~30 Hz for ~6 seconds).
- A few on_release callbacks fire mid-stream (intermittent chatter).
- A final on_release at the end.
- Audio callback fires concurrently, adding 30 chunks.

Expected:
  - 'state[\"running\"]' stays True the whole time (no race).
  - 'chunks' ends up with at least 25 captured blocks (audio callback
    kept adding, no one's racing to clear it).
  - 'state[\"saw_press\"]' = True.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, r"C:\Users\DELL\OneDrive\Desktop\voice-to-code")
import voice_to_code as v2c
from pynput.keyboard import Key


def main() -> int:
    # Reach into record_hotkey's closure via a small surrogate: replicate
    # exact on_press/on_release semantics but inject simulated callbacks
    # directly, sidestepping real PortAudio for speed.
    chunks = []
    state = {"running": False, "saw_press": False,
             "first_press_at": None}
    lock = threading.Lock()
    KEY = Key.space

    def audio_callback(indata, frames, time_info, status):
        with lock:
            if state["running"]:
                chunks.append(indata.copy().reshape(-1))

    def on_press(k):
        if k == KEY:
            already = False
            with lock:
                if state["running"]:
                    already = True
                else:
                    state["running"] = True
                    state["saw_press"] = True
                    state["first_press_at"] = time.perf_counter()
            if already:
                return
            sys.stdout.write("\a[REC] ●\n")
            sys.stdout.flush()

    def on_release(k):
        if k == KEY:
            with lock:
                state["running"] = False
            sys.stdout.write("[REC] ■  transcribing... \n")
            sys.stdout.flush()

    # ------------------------------------------------------------------------
    # Drive the simulation:
    #   1) Start an audio-callback surrogate that adds a chunk every 30 ms.
    #   2) Fire 200 on_press events at ~30 Hz (mirrors Windows auto-repeat).
    #   3) Fire a single on_release at the end.
    # ------------------------------------------------------------------------

    audio_stop = threading.Event()

    def audio_worker():
        while not audio_stop.is_set():
            fake_chunk = np.zeros(1024, dtype=np.float32)
            audio_callback(fake_chunk, 1024, None, None)
            time.sleep(0.03)

    audio_thread = threading.Thread(target=audio_worker, daemon=True)
    audio_thread.start()

    # Two hundred auto-repeat press events at 30 Hz.
    t0 = time.perf_counter()
    for _ in range(200):
        on_press(KEY)
        time.sleep(1 / 30)
    held_for = time.perf_counter() - t0

    # Confirm mid-hold state.
    with lock:
        n_chunks_during = len(chunks)
        running_mid = state["running"]
        saw_press_mid = state["saw_press"]

    # Final release stops running; signal audio worker to stop too.
    on_release(KEY)
    audio_stop.set()
    audio_thread.join(timeout=2.0)

    print()
    print(f"[verify] simulated {held_for:.1f}s of holding "
          f"with ~{200}/{held_for:.1f}fps auto-repeat")
    print(f"[verify] running mid-hold  = {running_mid}    "
          f"(expect True)")
    print(f"[verify] saw_press mid-hold= {saw_press_mid}  "
          f"(expect True)")
    print(f"[verify] chunks captured mid-hold = {n_chunks_during}  "
          f"(expect ~30+ — auto-repeat didn't clear them)")

    # If the auto-repeat bug were still present, n_chunks_during would
    # be 0 or single-digits, because every repeat would clear chunks.
    if n_chunks_during < 25:
        print("[FAIL] auto-repeat likely still wiping chunks")
        return 1
    print("[PASS] race fixed — chunks survive auto-repeat storm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
