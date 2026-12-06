$base = "http://localhost:8002"
$logPath = "E:\Jarvis\data\test-run-2026-12-06.log"
$today = (Get-Date).ToString("yyyy-MM-dd")
$runStart = (Get-Date).ToString("o")
$script:passCount = 0
$script:failCount = 0
Set-Content -Path $logPath -Value "JARVIS PHASE 6 TEST RUN - $today"
function Log-Line($msg) {
    $line = "$(Get-Date -Format "HH:mm:ss") $msg"
    Add-Content -Path $logPath -Value $line
    Write-Output $line
}
function Check($name, $ok, $detail) {
    $short = "NULL"
    if ($detail -ne $null) { $short = "$detail" }
    if ($short.Length -gt 300) { $short = $short.Substring(0, 300) }
    if ($ok) { $script:passCount = $script:passCount + 1; Log-Line "PASS: $name -- $short" }
    else { $script:failCount = $script:failCount + 1; Log-Line "FAIL: $name -- $short" }
}
function To-Short($obj) {
    if ($obj -eq $null) { return "NULL-RESPONSE" }
    $j = "$($obj | ConvertTo-Json -Compress -Depth 5)"
    if ($j.Length -gt 300) { $j = $j.Substring(0, 300) }
    return $j
}
function Invoke-Api($method, $url, $body) {
    try {
        if ($body -eq $null) {
            return Invoke-RestMethod -Uri $url -Method $method -TimeoutSec 180
        }
        $json = $body | ConvertTo-Json -Compress -Depth 5
        return Invoke-RestMethod -Uri $url -Method $method -Body $json -ContentType "application/json" -TimeoutSec 180
    } catch {
        $msg = $_.Exception.Message
        if ($_.ErrorDetails -and $_.ErrorDetails.Message) { $msg = $_.ErrorDetails.Message }
        Log-Line "API-ERROR: $method $url -- $msg"
        return $null
    }
}
$head = git -C E:\Jarvis rev-parse HEAD | Select-Object -First 1
$dirty = git -C E:\Jarvis status --porcelain
Log-Line "HEAD: $head"
Log-Line "DIRTY: $dirty"
$r = Invoke-Api "Get" "$base/api/health" $null
Check "health" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.service -eq "jarvis")) (To-Short $r)
$r = Invoke-Api "Get" "$base/" $null
Check "root" (($r -ne $null) -and ($r.service -eq "jarvis")) (To-Short $r)
$r = Invoke-Api "Get" "$base/chat" $null
Check "chat-page" (($r -is [string]) -and ($r -match "Jarvis")) "page length $($r.Length)"
$r = Invoke-Api "Get" "$base/api/version" $null
Check "version-head" (($r -ne $null) -and ($r.head -like "$head*")) (To-Short $r)
$r = Invoke-Api "Get" "$base/api/self-heal" $null
Check "self-heal" (($r -ne $null) -and ($r.checked.server_ok -eq $true) -and ($r.checked.listener_alive -eq $true)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/self-update" $null
Check "self-update" (($r -ne $null) -and ($r.updated -eq $false)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/device/run" @{target = "kali"; command = "whoami"}
Check "kali-whoami" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.stdout -match "kali")) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/device/run" @{target = "kali"; command = "pwd"}
Check "kali-pwd" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.stdout -match "/home/kali")) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/device/run" @{target = "kali"; command = "ls"}
Check "kali-ls" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.stdout.Length -gt 0)) (To-Short $r)
$r = Invoke-Api "Get" "$base/api/device/kali-status" $null
Check "kali-status" (($r -ne $null) -and ($r.running -eq $true)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/device/run" @{target = "windows"; command = "whoami"}
Check "win-whoami" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.stdout -match "gopalkumar")) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/device/vscode" @{path = "E:\Jarvis"}
Check "vscode-open" (($r -ne $null) -and ($r.ok -eq $true)) (To-Short $r)
Start-Sleep -Seconds 8
$wins = Get-Process Code -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*Jarvis*" }
Check "vscode-window" (@($wins).Count -ge 1) "Jarvis windows: $(@($wins).Count)"
$r = Invoke-Api "Get" "$base/api/device/chrome-tabs" $null
Check "chrome-tabs" (($r -ne $null) -and ($r.PSObject.Properties.Name -contains "ok")) (To-Short $r)
$r = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-get" (($r -ne $null) -and ($r.camera -ne $null) -and ($r.mic -ne $null) -and ($r.screen_viewing -ne $null)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "off the camera"}
Check "cmd-camera-off" (($r -ne $null) -and ($r.model -eq "command") -and ($r.reply -match "off")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-camera-false" ($s.camera -eq $false) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "on the camera"}
Check "cmd-camera-on" (($r -ne $null) -and ($r.model -eq "command") -and ($r.reply -match "on")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-camera-true" ($s.camera -eq $true) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "off the screen"}
Check "cmd-screen-off" (($r -ne $null) -and ($r.model -eq "command")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-screen-false" ($s.screen_viewing -eq $false) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "on the screen"}
Check "cmd-screen-on" (($r -ne $null) -and ($r.model -eq "command")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-screen-true" ($s.screen_viewing -eq $true) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "mic off"}
Check "cmd-mic-off" (($r -ne $null) -and ($r.model -eq "command")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-mic-false" ($s.mic -eq $false) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "mic on"}
Check "cmd-mic-on" (($r -ne $null) -and ($r.model -eq "command")) (To-Short $r)
$s = Invoke-Api "Get" "$base/api/settings" $null
Check "settings-mic-true" ($s.mic -eq $true) (To-Short $s)
$r = Invoke-Api "Post" "$base/api/settings" @{mic = $false}
Check "settings-post" (($r -ne $null) -and ($r.mic -eq $false)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/settings" @{mic = $true}
Check "settings-restore" (($r -ne $null) -and ($r.mic -eq $true)) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/chat" @{message = "TEST-memory-hello"}
Check "memory-chat" (($r -ne $null) -and ($r.reply -ne $null)) (To-Short $r)
$m = Invoke-Api "Get" "$base/api/memory?day=$today" $null
$found = @($m.entries | Where-Object { $_.user -match "TEST-memory-hello" }).Count
Check "memory-read" ($found -ge 1) "found $found"
$c0 = Invoke-Api "Get" "$base/api/containers" $null
$v0 = $c0.vault_count
$t0 = @($c0.tasks).Count
Log-Line "CONTAINERS-BASELINE vault=$v0 tasks=$t0"
$r = Invoke-Api "Post" "$base/api/chat" @{message = "TEST-vault my test password is TEST123"}
Check "containers-vault-chat" (($r -ne $null) -and ($r.reply -ne $null)) (To-Short $r)
$c1 = Invoke-Api "Get" "$base/api/containers" $null
Check "containers-vault" ($c1.vault_count -eq ($v0 + 1)) "before $v0 after $($c1.vault_count)"
$r = Invoke-Api "Post" "$base/api/chat" @{message = "TEST-task kal 2 baje TEST call karna hai"}
Check "containers-task-chat" (($r -ne $null) -and ($r.reply -ne $null)) (To-Short $r)
$c2 = Invoke-Api "Get" "$base/api/containers" $null
$t2 = @($c2.tasks).Count
Check "containers-task" ($t2 -eq ($t0 + 1)) "before $t0 after $t2"
Set-Content -Path "C:\Users\gopal\Downloads\jarvis-test-upload.txt" -Value "TEST-UPLOAD-CONTENT" -Encoding UTF8
$upArg = "file=@C:\Users\gopal\Downloads\jarvis-test-upload.txt"
$upRaw = curl.exe -s -m 30 -F $upArg "$base/api/upload"
$up = $upRaw | ConvertFrom-Json
Check "upload" (($up -ne $null) -and ($up.filename -eq "jarvis-test-upload.txt") -and ($up.size -gt 0)) $upRaw
Check "upload-file-exists" (Test-Path "E:\Jarvis\data\uploads\jarvis-test-upload.txt") "exists on disk"
$r = Invoke-Api "Get" "$base/api/phone-status" $null
Check "phone-status" (($r -ne $null) -and ($r.adb -eq $true) -and ($r.devices -is [array])) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/setup-phone" $null
Check "setup-phone-honest-error" (($r -ne $null) -and ($r.ok -eq $false)) (To-Short $r)
$r = Invoke-Api "Get" "$base/api/access" $null
Check "access-get" (($r -ne $null) -and ($r.PSObject.Properties.Name -contains "blocked_apps")) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/access/block" @{app = "TEST-APP"}
Check "access-block" (($r -ne $null) -and ($r.blocked_apps -contains "TEST-APP")) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/access/unblock" @{app = "TEST-APP"}
Check "access-unblock" (($r -ne $null) -and (-not ($r.blocked_apps -contains "TEST-APP"))) (To-Short $r)
$r = Invoke-Api "Post" "$base/api/learn" @{topic = "how to check disk space on windows"}
Check "learn-api" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.file -eq "how-to-check-disk-space-on-windows.md")) (To-Short $r)
Check "learn-file" (Test-Path "E:\Jarvis\data\skills\how-to-check-disk-space-on-windows.md") "skill file on disk"
$s = Invoke-Api "Get" "$base/api/skills" $null
$hasSkill = @($s.skills | Where-Object { $_.topic -eq "how to check disk space on windows" }).Count
Check "skills-list" ($hasSkill -ge 1) "found $hasSkill"
$r = Invoke-Api "Post" "$base/api/chat" @{message = "learn how to ping a host"}
Check "learn-chat-trigger" (($r -ne $null) -and ($r.model -eq "command") -and ($r.reply -match "seekh liya")) (To-Short $r)
Check "learn-trigger-file" (Test-Path "E:\Jarvis\data\skills\how-to-ping-a-host.md") "skill file on disk"
$r = Invoke-Api "Post" "$base/api/learn/queue" @{topic = "how to use nmap for a basic scan"}
Check "learn-queue" (($r -ne $null) -and ($r.ok -eq $true) -and ($r.queue_length -ge 1)) (To-Short $r)
$runEnd = (Get-Date).ToString("o")
$del = Invoke-Api "Delete" "$base/api/memory" @{start = $runStart; end = $runEnd}
Check "memory-delete" (($del -ne $null) -and ($del.deleted -ge 10)) "deleted $($del.deleted)"
$m2 = Invoke-Api "Get" "$base/api/memory?day=$today" $null
$testMessages = @("off the camera", "on the camera", "off the screen", "on the screen", "mic off", "mic on", "TEST-memory-hello", "TEST-vault my test password is TEST123", "TEST-task kal 2 baje TEST call karna hai", "learn how to ping a host")
$winStart = $runStart.Substring(0, 19)
$winEnd = $runEnd.Substring(0, 19)
$left = @($m2.entries | Where-Object { ($_.time -ge $winStart) -and ($_.time -lt $winEnd) -and ($testMessages -contains $_.user) }).Count
Check "memory-clean" ($left -eq 0) "test turns left in run window: $left"
Log-Line "SUMMARY: PASS=$script:passCount FAIL=$script:failCount"
Write-Output "TEST-RUN-DONE"
