@echo off
REM start_dictation.bat
REM
REM Headless (no-tray) launch of the dictation daemon. Use this if
REM you want zero on-screen UI and only the F9/F10/F12 (or your
REM configured) hotkeys to interact. The daemon still writes to a
REM log file and to your --out doc; both update continuously.
REM
REM Hotkeys:
REM   Insert = start recording
REM   Space  = stop recording (auto-transcribes and pastes into Claude Code)
REM   Delete = quit the daemon
REM
REM On first run the setup dialog opens once so you can pick model +
REM language. Subsequent runs skip the dialog.

setlocal
cd /d "%~dp0"

set PYTHON=C:\Users\DELL\AppData\Local\Programs\Python\Python314\python.exe
set PYTHONW=C:\Users\DELL\AppData\Local\Programs\Python\Python314\pythonw.exe

if not exist "%USERPROFILE%\.voice_to_code_settings.json" (
    echo [setup] first run detected — opening model picker...
    "%PYTHON%" setup_ui.py
)

"%PYTHONW%" voice_to_code.py ^
    --start-key insert ^
    --end-key space ^
    --quit-key delete ^
    --model base.en ^
    --language en ^
    --out notes.md ^
    > voice_to_code.log 2>&1

echo.
echo [start_dictation] daemon exited. See voice_to_code.log for details.
endlocal
