# uninstall.ps1 — remove Chhmounh_V1 from this Windows machine (current user).
#
# Removes (HKCU only — no admin needed):
#   * scheduled tasks chhmounh-hub + chhmounh-memory-compact, startup fallback
#   * native-messaging registry keys for Chrome/Edge/Brave/Firefox
#   * our entries in ExtensionSettings policies (if -UpdateUrl was used)
#   * %LOCALAPPDATA%\chhmounh\bin from the user PATH
#   * %LOCALAPPDATA%\chhmounh (binaries, manifests, staged extension)
#   * optional: -RemoveState also deletes %USERPROFILE%\.chhmounh
#     (token, hub status, memory transcripts — this is your data; it
#     is kept by default)
#
# Usage: powershell -ExecutionPolicy Bypass -File .\uninstall.ps1 [-RemoveState]

param([switch]$RemoveState)
$ErrorActionPreference = 'Continue'

Write-Host 'Chhmounh_V1 uninstall (user scope)'

# ---------- 1. services ----------
foreach ($t in @('chhmounh-hub', 'chhmounh-memory-compact')) {
  try { Unregister-ScheduledTask -TaskName $t -Confirm:$false -ErrorAction SilentlyContinue } catch {}
}
$launcher = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup\chhmounh-hub.cmd'
if (Test-Path $launcher) { Remove-Item $launcher -Force }
Write-Host '  services: scheduled tasks + startup launcher removed'

# ---------- 2. registry ----------
foreach ($key in @(
  'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.chhmounh.bridge',
  'HKCU:\Software\Microsoft\Edge\NativeMessagingHosts\com.chhmounh.bridge',
  'HKCU:\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\com.chhmounh.bridge',
  'HKCU:\Software\Mozilla\NativeMessagingHosts\com.chhmounh.bridge'
)) {
  if (Test-Path $key) { Remove-Item $key -Force }
}
Write-Host '  registry: native-messaging keys removed'

# ---------- 2b. silent-install policy entries (from install.ps1 -UpdateUrl) ----------
# Remove only our ids from ExtensionSettings; other policy entries are kept.
foreach ($root in @(
  'HKCU:\Software\Policies\Google\Chrome',
  'HKCU:\Software\Policies\Microsoft\Edge',
  'HKCU:\Software\Policies\BraveSoftware\Brave'
)) {
  $val = (Get-ItemProperty -Path $root -Name 'ExtensionSettings' -ErrorAction SilentlyContinue).ExtensionSettings
  if (-not $val) { continue }
  try { $settings = $val | ConvertFrom-Json } catch { continue }
  $changed = $false
  foreach ($id in @('dediondjoepcjcgoialbllbdlomfkedp')) {
    if ($settings.PSObject.Properties.Name -contains $id) {
      $settings.PSObject.Properties.Remove($id)
      $changed = $true
    }
  }
  if ($changed) {
    $json = $settings | ConvertTo-Json -Compress -Depth 5
    Set-ItemProperty -Path $root -Name 'ExtensionSettings' -Value $json -Type String
    Write-Host "  policy:   removed our id from $(Split-Path $root -Leaf) ExtensionSettings"
  }
}
# (the staged extension folder is removed with the rest of $InstallRoot in section 4)


# ---------- 3. PATH ----------
$InstallRoot = Join-Path $env:LOCALAPPDATA 'chhmounh'
$BinDir = Join-Path $InstallRoot 'bin'
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath -and $userPath.Contains($BinDir)) {
  $new = ($userPath -split ';' | Where-Object { $_ -and $_ -ne $BinDir }) -join ';'
  [Environment]::SetEnvironmentVariable('Path', $new, 'User')
  Write-Host "  PATH:     removed $BinDir"
}

# ---------- 4. files ----------
if (Test-Path $InstallRoot) { Remove-Item $InstallRoot -Recurse -Force }
Write-Host "  files:    removed $InstallRoot"

$StateDir = Join-Path $env:USERPROFILE '.chhmounh'
if ($RemoveState) {
  if (Test-Path $StateDir) { Remove-Item $StateDir -Recurse -Force }
  Write-Host "  state:    removed $StateDir (memory + token)"
} else {
  Write-Host "  state:    kept $StateDir (memory + token; use -RemoveState to delete)"
}

# kill running processes so file deletion is not blocked
foreach ($n in @('chh-hub','chhmounh-host','chh','psmux')) {
  Get-Process -Name $n -ErrorAction SilentlyContinue | Stop-Process -Force
}

Write-Host 'done. (The browser extension itself is removed from chrome://extensions.)'
