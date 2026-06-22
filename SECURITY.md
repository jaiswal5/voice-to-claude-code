# Security Policy

Thank you for taking security seriously. Voice-to-Claude-Code runs as
a long-lived user-mode daemon on your machine, listens for global
keystrokes, records from your microphone, and shells text out via the
clipboard and synthetic Ctrl+V — every one of those surfaces could
expose a vulnerability, and we'd rather hear about it early than late.

---

## Supported versions

| Version | Status | Notes |
| --- | :---: | --- |
| `2.x` | ✅ supported | Receives security fixes and PyPI releases |
| `1.x` | ⚠️ critical-only | Patch releases for actively-exploitable bugs only |
| `< 1.0` | ❌ unsupported | Please upgrade first |

The CHAINTAG `[2.x]` line above tracks the development branch on
GitHub; PyPI `[latest]` follows within a few days.

---

## Reporting a vulnerability

**Please do not open a public issue** for a suspected security issue.
A public disclosure gives an attacker time to deploy before a fix
ships.

### Where to send it

Email **security@voice-to-claude-code.dev** with:

1. A short description of the bug.
2. Steps to reproduce (a screen recording or a transcript is great;
   please scrub any personal audio first).
3. The impact you'd assign on a CVSS-style scale (low / med / high).
4. Logs, stack traces, and your platform (Windows 11 / macOS 14.2 /
   Ubuntu 24.04, Python `3.12.3`, faster-whisper `1.1.0`, etc.).

If you'd rather stay anonymous, that's fine — drop the attribution
fields. We can still triage the report and ship a fix.

### What to expect back

* **Within 48 hours** — acknowledgement that we got the report and a
  rough severity bucket.
* **Within 7 days** — a status update on a fix timeline, or an
  explanation of why we're punting to a later release.
* **At disclosure** — credit in `CHANGELOG.md` (unless you've asked
  us not to) and a CVE number if the issue merits one.

---

## Threat model

Voice-to-Claude-Code is a **single-user, local, audio-in / text-out**
tool. The threat model below is what we design against — if you find
something outside this model, that's interesting too, but it may take
us longer to fix.

### In-scope

* **Keystroke capture** — `pynput` opens a system-wide hook. A bug
  here could leak typed passwords or other apps' combinations.
* **Clipboard handling** — `pyperclip` reads the system clipboard. A
  bug here could overwrite the user's clipboard with attacker text.
* **Synthetic Ctrl+V** — `pynput` simulates Ctrl+V in the focused
  window. A bug here could target a window the user didn't intend.
* **Settings file** — `~/.voice_to_code_settings.json` is read on
  every cohort launch. A bug here could allow local privilege
  escalation via symlink, race, or TOCTOU.
* **Audio handling** — `sounddevice` reads microphone buffers. A bug
  here could expose the user's environment (microphone present?
  audio level? voice activity detection?) to outside processes.
* **Subprocess / shell** — anywhere the daemon spawns a subprocess.
  Should be argument-lists, never shell-strings.

### Out-of-scope (but we'll still look)

* Network egress — the daemon doesn't make network calls on its own
  beyond the first model's downloads. Network sandboxing is delegated
  to the OS.
* Model weight integrity — we trust HuggingFace's signed URLs. If
  you find a poisoned mirror, please report it to HuggingFace
  security directly.
* DAC / microphone device driver bugs — those live below us.

---

## Hardening checklist (for paranoid users)

* [ ] Run the daemon under a low-privilege user account on Windows
      (`runas` / dedicated service account).
* [ ] On macOS, keep **Microphone** and **Accessibility** permissions
      scoped to your terminal only (System Settings › Privacy).
* [ ] On Linux, run the daemon inside a `systemd --user` unit with
      `ProtectSystem=strict` and `NoNewPrivileges=yes`.
* [ ] Lock down `~/.voice_to_code_settings.json` to mode `0600`.
* [ ] Use a separate, dedicated clipboard manager that doesn't sync
      across the network.

---

## Hall-of-fame

Contributors who reported a vulnerability we shipped a fix for
(getting credited with their permission):

* _no reports yet — be the first 🙂_

---

This policy is itself a project artefact. Improvements are welcome as
pull requests — but please talk before opening them, since some of
the format expectations are deliberate (we want the report form to
stay consistent across channels).
