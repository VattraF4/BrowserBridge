# windows-setup.ps1 — set up the WHOLE Claude folder on Windows.
#
# Runs from the folder root (Claude\) and does:
#   1. runs the Chhmounh_V1 platform installer
#      (5_system\chhmounh\scripts\install.ps1 — binaries, native-messaging
#      manifests, token, PATH, hub + compaction scheduled tasks)
#   2. replaces the broken Linux `bin` symlink (it points to /home/akari/…)
#      with an NTFS junction to 5_system\chhmounh\bin — same layout as on
#      Linux, where the tree root's bin/ is the platform's bin/.
#   3. creates %USERPROFILE%\.chhmounh state dirs
#   4. prints what to do next (extension load, chh doctor).
#
# Safe to re-run. No admin: everything is HKCU / %LOCALAPPDATA%.
# Undo with 5_system\chhmounh\scripts\uninstall.ps1 (plus bin\junction removal).

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot

Write-Host 'Claude folder — Windows setup'
Write-Host "  root: $Root"

# ---------- 0. sanity: platform present ----------
$Platform = Join-Path $Root '5_system\chhmounh'
if (-not (Test-Path (Join-Path $Platform 'scripts\install.ps1'))) {
  Write-Error '5_system\chhmounh is missing — the folder is incomplete.'
  exit 1
}

# ---------- 1. platform installer ----------
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Platform 'scripts\install.ps1')
if ($LASTEXITCODE -ne 0) { Write-Error 'platform installer failed'; exit 1 }

# ---------- 2. bin\ : junction instead of the broken Linux symlink ----------
$BinLink = Join-Path $Root 'bin'
$TargetBin = Join-Path $Platform 'bin'
if (Test-Path $BinLink) {
  # reparse point (old symlink/junction) or real dir — rebuild it either way
  $item = Get-Item $BinLink -Force
  if ($item.LinkType -eq 'SymbolicLink' -or $item.LinkType -eq 'Junction') {
    $item.Delete()
  } elseif ($item.PSIsContainer -and (Get-ChildItem $BinLink -Force | Measure-Object).Count -eq 0) {
    Remove-Item $BinLink -Force
  } else {
    # real bin\ with content: leave it alone (user may have put things there)
    Write-Host "  bin:      kept existing $BinLink"
  }
}
if (-not (Test-Path $BinLink)) {
  # junction needs no admin (unlike symbolic links)
  New-Item -ItemType Junction -Path $BinLink -Target $TargetBin | Out-Null
  Write-Host "  bin:      junction $BinLink -> $TargetBin"
}

# ---------- 3. state dirs ----------
$StateDir = Join-Path $env:USERPROFILE '.chhmounh'
New-Item -ItemType Directory -Path (Join-Path $StateDir 'hub') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $StateDir 'memory') -Force | Out-Null
Write-Host "  state:    $StateDir"

Write-Host ''
Write-Host 'whole-folder setup done.'
Write-Host 'next:'
Write-Host '  1. chrome://extensions -> Developer mode -> Load unpacked -> 5_system\chhmounh\extension'
Write-Host '  2. new terminal: chh doctor'
Write-Host '  3. then:         chh chat'
Write-Host 'full guide: WINDOWS.md (this folder) / 5_system\chhmounh\SETUP-WINDOWS.md'
