$d = "$env:USERPROFILE\Documents\PersonalAIAgent"
$ol = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ol)) { $ol = 'C:\Program Files\Ollama\ollama.exe' }
"Queue started $(Get-Date)" | Out-File "$d\pull-queue.log" -Append
while ($true) {
  $tags = & $ol list 2>$null
  if ($tags -match 'Q3_K_M') { break }
  Start-Sleep -Seconds 60
}
"Q3 done, pulling base models..." | Out-File "$d\pull-queue.log" -Append
foreach ($m in @('llama3.2:3b','qwen2.5-coder:7b','llava:7b')) {
  "Pulling $m ..." | Out-File "$d\pull-queue.log" -Append
  & $ol pull $m >> "$d\pull-queue.log" 2>&1
}
"QUEUE_DONE" | Out-File "$d\pull-queue.log" -Append
