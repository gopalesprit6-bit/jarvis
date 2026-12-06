$mode = @{ mode = "live" } | ConvertTo-Json -Compress
Set-Content "E:\Jarvis\data\voice-mode.json" $mode -Encoding UTF8
$oldListener = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like "*listener.py*" -and $_.ProcessId -ne $PID }
if ($oldListener) { $oldListener | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2 }
$oldLive = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like "*gemini_live.py*" -and $_.ProcessId -ne $PID }
if ($oldLive) { $oldLive | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2 }
$venvPy = "E:\Jarvis\.venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
Start-Process $venvPy -ArgumentList "gemini_live.py" -WorkingDirectory "E:\Jarvis\backend\voice" -RedirectStandardOutput "E:\Jarvis\data\gemini-live-stdout.log" -RedirectStandardError "E:\Jarvis\data\gemini-live-err.log" -WindowStyle Hidden
Write-Output "GEMINI-LIVE-STARTED"
