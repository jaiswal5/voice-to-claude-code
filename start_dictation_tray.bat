@echo off
REM start_dictation_tray.bat
REM
REM Launches the dictation daemon attached to a system-tray icon.
REM Run this instead of start_dictation.bat if you want a status
REM indicator (gray = idle, red = recording, amber = transcribing).
REM
REM Tray hotkeys:
REM   Insert = start recording
REM   Space  = stop recording (auto-transcribes and pastes into Claude Code)
REM   Delete = quit the daemon
REM
REM Tray menu also has a "Quit daemon" item for redundancy.
REM
REM For zero on-screen window flash after first run: create a
REM Windows shortcut to this .bat, open Properties, set "Run" to
REM "Minimized".
REM
REM On first launch (no settings file yet) this .bat also runs
REM   setup_ui.py in a visible console so you can pick the Whisper
REM model (tiny / base / small / medium) and a language. Subsequent
REM launches skip the dialog.

setlocal
cd /d "%~dp0"

REM Pin python.exe and pythonw.exe by absolute path.
set PYTHON=C:\Users\DELL\AppData\Local\Programs\Python\Python314\python.exe
set PYTHONW=C:\Users\DELL\AppData\Local\Programs\Python\Python314\pythonw.exe

REM First-time setup: only when the settings JSON is missing. The
REM UI is run via python.exe (visible console) so the dialog can
REM receive keyboard focus. After Apply, the daemon is launched
REM windowless via pythonw.exe.
if not exist "%USERPROFILE%\.voice_to_code_settings.json" (
    echo [setup] first run detected -- opening model picker...
    "%PYTHON%" setup_ui.py
)

REM Run the tray wrapper. It spawns the daemon in a background
REM thread, so this single pythonw.exe process hosts both the
REM tray UI loop and the dictation daemon lifetime.
"%PYTHONW%" voice_to_code_tray.py ^
    --start-key insert ^
    --end-key space ^
    --quit-key delete ^
    --model base.en ^
    --language en ^
    --out notes.md ^
    > voice_to_code_tray.log 2>&1

echo.
echo [start_dictation_tray] tray daemon exited. See voice_to_code_tray.log for details.
endlocal
