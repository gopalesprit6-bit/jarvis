Start-Transcript -Path "$env:USERPROFILE\Documents\PersonalAIAgent\fix-vmnet.log" -Force | Out-Null
foreach ($name in @('*VMnet8*','*VMnet1*')) {
  $dev = Get-PnpDevice -FriendlyName $name -ErrorAction SilentlyContinue
  if ($dev) {
    Write-Output "Disabling $($dev.FriendlyName)..."
    $dev | Disable-PnpDevice -Confirm:$false
    Start-Sleep -Seconds 3
    Write-Output "Enabling $($dev.FriendlyName)..."
    $dev | Enable-PnpDevice -Confirm:$false
    Start-Sleep -Seconds 5
  } else {
    Write-Output "Not found: $name"
  }
}
Write-Output 'VMnet repair done'
Stop-Transcript | Out-Null
