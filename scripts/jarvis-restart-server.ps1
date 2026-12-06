param([string]$OldHead = "")
$logPath = "E:\Jarvis\data\selfupdate.log"
$repo = "E:\Jarvis"
$markerPath = "E:\Jarvis\data\selfupdate.json"
function Write-UpdateLog($msg) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content $logPath "$ts $msg"
}
function Get-GitExe() {
    $g = (Get-Command git -ErrorAction SilentlyContinue).Source
    if ($g) { return $g }
    return "C:\Program Files\Git\bin\git.exe"
}
function Set-Marker($status, $errorText) {
    if (Test-Path $markerPath) {
        $m = Get-Content $markerPath -Raw | ConvertFrom-Json
        $m.status = $status
        if ($errorText) { $m | Add-Member -NotePropertyName error -NotePropertyValue $errorText -Force }
        $m | ConvertTo-Json | Set-Content $markerPath -Encoding UTF8
    }
}
function Test-ServerHealth() {
    curl.exe -s -f -m 10 http://localhost:8002/api/health | Out-Null
    return ($LASTEXITCODE -eq 0)
}
function Restart-Server() {
    $portPid = (Get-NetTCPConnection -LocalPort 8002 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess
    if ($portPid) { Stop-Process -Id $portPid -Force; Write-UpdateLog "STOPPED-SERVER pid=$portPid" }
    Start-Sleep -Seconds 2
    powershell -ExecutionPolicy Bypass -File C:\Users\gopal\Documents\jarvis-start.ps1
    Start-Sleep -Seconds 10
}
$gitExe = Get-GitExe
if (-not $OldHead) {
    $OldHead = (& $gitExe -C $repo rev-parse HEAD).Trim()
}
Write-UpdateLog "RESTART-START old=$OldHead"
Start-Sleep -Seconds 3
Restart-Server
if (Test-ServerHealth) {
    Write-UpdateLog "RESTART-OK"
    Set-Marker "ok" ""
} else {
    Write-UpdateLog "RESTART-FAILED health check failed - rolling back to $OldHead"
    & $gitExe -C $repo reset --hard $OldHead
    Restart-Server
    if (Test-ServerHealth) {
        Write-UpdateLog "ROLLBACK-OK server healthy on $OldHead"
        Set-Marker "rolled_back" "Restart after update failed the health check - rolled back to $OldHead."
    } else {
        Write-UpdateLog "ROLLBACK-FAILED server still unhealthy after rollback"
        Set-Marker "rollback_failed" "Restart after update failed and rollback did not restore health - manual check needed."
    }
}
Write-UpdateLog "RESTART-SCRIPT-DONE"
