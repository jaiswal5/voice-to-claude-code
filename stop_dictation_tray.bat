@echo off
REM stop_dictation_tray.bat
REM
REM Terminates the dictation-with-tray daemon by killing any pythonw.exe
REM process whose command line references voice_to_code_tray. Use this
REM as a fallback when F12 doesn't respond or the "Quit daemon" menu
REM item won't fire (e.g., tray icon crashed inside the daemon).
REM
REM Side effect: any other scripts running under pythonw.exe with the
REM same name pattern would also be terminated. On this machine there
REM are typically none.

setlocal
echo Looking for the dictation-with-tray daemon process...

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$procs = Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*voice_to_code_tray*' };" ^
  "if ($procs) { $procs | ForEach-Object { Write-Host ('killing PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force; }; exit 0 } " ^
  "else { Write-Host 'no dictation tray daemon is running.'; exit 1 }"

if errorlevel 1 (
    echo.
    echo [stop_dictation_tray] no daemon found.
    echo If a daemon is stuck, manually kill via Task Manager.
) else (
    echo [stop_dictation_tray] daemon stopped.
)
endlocal
