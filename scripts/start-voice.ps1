$venvPy = "E:\Jarvis\.venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$log = "E:\Jarvis\data\voice.log"
$errLog = "E:\Jarvis\data\voice-err.log"
Start-Process $venvPy -ArgumentList "listener.py" -WorkingDirectory "E:\Jarvis\backend\voice" -RedirectStandardOutput $log -RedirectStandardError $errLog -WindowStyle Hidden
Write-Output "VOICE-LISTENER-STARTED"
