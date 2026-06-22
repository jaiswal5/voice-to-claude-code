@echo off
REM stop-dictation-tray.bat
REM
REM Terminates the dictation-with-tray daemon by killing any pythonw.exe
REM process whose command line references voice_to_claude_code.tray.

setlocal
echo Looking for the dictation-with-tray daemon process...

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$procs = Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*voice_to_claude_code.tray*' };" ^
  "if ($procs) { $procs | ForEach-Object { Write-Host ('killing PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force; }; exit 0 } " ^
  "else { Write-Host 'no dictation tray daemon is running.'; exit 1 }"

if errorlevel 1 (
    echo.
    echo [stop-dictation-tray] no daemon found.
    echo If a daemon is stuck, manually kill via Task Manager.
) else (
    echo [stop-dictation-tray] daemon stopped.
)
endlocal
