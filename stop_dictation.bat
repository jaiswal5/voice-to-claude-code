@echo off
REM stop_dictation.bat
REM
REM Terminates the dictation daemon by killing any pythonw.exe process
REM that's running voice_to_code.py. Use this as a fallback when F12
REM does not respond (e.g., audio device error inside the daemon).
REM
REM Side effect: any other scripts running under pythonw.exe would also
REM be terminated. On this machine there are typically none, but if
REM you run unrelated GUI Python scripts, prefer pressing F12 first.

setlocal
echo Looking for the dictation daemon process...

REM Filter pythonw.exe by command line. 'wmic process' is in maintenance
REM mode but still present on Windows 11. We try PowerShell for a
REM cleaner target practice:
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$procs = Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*voice_to_code*' };" ^
  "if ($procs) { $procs | ForEach-Object { Write-Host ('killing PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force; }; exit 0 } " ^
  "else { Write-Host 'no dictation daemon is running.'; exit 1 }"

if errorlevel 1 (
    echo.
    echo [stop_dictation] no daemon found.
    echo If a daemon is stuck, manually kill via Task Manager.
) else (
    echo [stop_dictation] daemon stopped.
)
endlocal
