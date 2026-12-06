$mode = @{ mode = "listener" } | ConvertTo-Json -Compress
Set-Content "E:\Jarvis\data\voice-mode.json" $mode -Encoding UTF8
$oldLive = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like "*gemini_live.py*" -and $_.ProcessId -ne $PID }
if ($oldLive) { $oldLive | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2 }
$old = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like "*listener.py*" -and $_.ProcessId -ne $PID }
if ($old) { $old | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2 }
$venvPy = "E:\Jarvis\.venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$log = "E:\Jarvis\data\voice.log"
$errLog = "E:\Jarvis\data\voice-err.log"
Start-Process $venvPy -ArgumentList "listener.py" -WorkingDirectory "E:\Jarvis\backend\voice" -RedirectStandardOutput $log -RedirectStandardError $errLog -WindowStyle Hidden
Write-Output "VOICE-LISTENER-STARTED"
