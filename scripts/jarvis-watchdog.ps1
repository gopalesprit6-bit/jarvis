$logPath = "E:\Jarvis\data\watchdog.log"
$failures = 0
function Write-WatchLog($msg) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content $logPath "$ts $msg"
}
Write-WatchLog "WATCHDOG-STARTED"
while ($true) {
    $healthy = $false
    curl.exe -s -f -m 10 http://localhost:8002/api/health | Out-Null
    if ($LASTEXITCODE -eq 0) { $healthy = $true }
    if ($healthy) {
        $failures = 0
        Write-WatchLog "HEALTH-OK"
    } else {
        $failures++
        Write-WatchLog "HEALTH-FAIL ($failures)"
        if ($failures -ge 2) {
            $portPid = (Get-NetTCPConnection -LocalPort 8002 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess
            if ($portPid) { Stop-Process -Id $portPid -Force; Write-WatchLog "STOPPED-STALE-SERVER pid=$portPid" }
            Start-Sleep -Seconds 2
            powershell -ExecutionPolicy Bypass -File C:\Users\gopal\Documents\jarvis-start.ps1
            Write-WatchLog "SERVER-RESTARTED"
            $failures = 0
        }
    }
    $listeners = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like "*listener.py*" }
    if (-not $listeners) {
        powershell -ExecutionPolicy Bypass -File E:\Jarvis\scripts\start-voice.ps1
        Write-WatchLog "LISTENER-RESTARTED"
    }
    Start-Sleep -Seconds 60
}
