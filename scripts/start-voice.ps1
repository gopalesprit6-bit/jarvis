$venvPy = "E:\Jarvis\.venv\Scripts\python.exe"
Start-Process -FilePath $venvPy -ArgumentList "listener.py" -WorkingDirectory "E:\Jarvis\backend\voice" -RedirectStandardOutput "E:\Jarvis\data\voice.log" -RedirectStandardError "E:\Jarvis\data\voice-err.log" -WindowStyle Hidden
Write-Output "VOICE-LISTENER-STARTED"
