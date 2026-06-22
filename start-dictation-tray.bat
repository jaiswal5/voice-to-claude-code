@echo off
REM start-dictation-tray.bat
REM
REM Launches the dictation daemon attached to a system-tray icon.
REM Run this instead of start-dictation.bat if you want a status
REM indicator (gray = idle, red = recording, amber = transcribing).

setlocal
cd /d "%~dp0"

set PYTHON=C:\Users\DELL\AppData\Local\Programs\Python\Python314\python.exe
set PYTHONW=C:\Users\DELL\AppData\Local\Programs\Python\Python314\pythonw.exe

if not exist "%USERPROFILE%\.voice_to_code_settings.json" (
    echo [setup] first run detected — opening model picker...
    "%PYTHON%" -m voice_to_claude_code --setup
)

"%PYTHONW%" -m voice_to_claude_code.tray ^
    --start-key insert ^
    --end-key space ^
    --quit-key delete ^
    --model base.en ^
    --backend faster-whisper ^
    --language en ^
    --out notes.md ^
    > voice_to_code_tray.log 2>&1

echo.
echo [vtc-tray] tray daemon exited. See voice_to_code_tray.log for details.
endlocal
