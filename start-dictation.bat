@echo off
REM start-dictation.bat
REM
REM Headless (no-tray) launch of the dictation daemon. Use this if
REM you want zero on-screen UI and only the configured hotkeys
REM (Insert / Space / Delete by default). The daemon still writes to
REM the log file and to your --out doc; both update continuously.

setlocal
cd /d "%~dp0"

set PYTHON=C:\Users\DELL\AppData\Local\Programs\Python\Python314\python.exe

if not exist "%USERPROFILE%\.voice_to_code_settings.json" (
    echo [setup] first run detected — opening model picker...
    "%PYTHON%" -m voice_to_claude_code --setup
)

"%PYTHON%" -m voice_to_claude_code ^
    --start-key insert ^
    --end-key space ^
    --quit-key delete ^
    --model base.en ^
    --backend faster-whisper ^
    --language en ^
    --out notes.md ^
    > voice_to_code.log 2>&1

echo.
echo [vtc] daemon exited. See voice_to_code.log for details.
endlocal
