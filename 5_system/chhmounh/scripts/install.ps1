# install.ps1 — Chhmounh_V1 installer for Windows.
#
# What it does (HKCU only — no admin needed; safe to re-run):
#   1. installs binaries to %LOCALAPPDATA%\chhmounh\bin (bin\windows\ prebuilt
#      in this zip; no compiler, no downloads)
#   2. computes the extension ID from the manifest "key" and writes
#      native-messaging host manifests + registry keys for Chrome, Edge,
#      Brave and Firefox
#   3. generates the hub token (%USERPROFILE%\.chhmounh\token)
#   4. adds the bin dir to the user PATH
#   5. registers a logon scheduled task for chh-hub + a nightly
#      memory-compaction task
#   6. stages the extension to %LOCALAPPDATA%\chhmounh\extension and, for
#      every installed Chromium browser, opens its extensions page, ready
#      for the 3-click load (Developer mode -> Load unpacked -> paste;
#      the path is on the clipboard). Nothing is downloaded.
#   7. -UpdateUrl <https://your-host/chhmounh.crx>: optional true zero-touch
#      mode — writes an HKCU ExtensionSettings policy (normal_installed),
#      so Chrome/Edge/Brave install the extension silently on next launch.
#      See make-crx.ps1 for how to produce the .crx + update manifest.
#
# Firefox note: after the Chromium load, also open about:debugging ->
# This Firefox -> Load Temporary Add-on -> pick manifest.firefox.json
# (the staged folder keeps both manifests; the gecko id is pinned).

param(
  [string]$UpdateUrl = '',
  [string]$PolicyExtId = ''
)

$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $PSScriptRoot
$InstallRoot = Join-Path $env:LOCALAPPDATA 'chhmounh'
$BinDir = Join-Path $InstallRoot 'bin'
$NativeDir = Join-Path $InstallRoot 'native'
$ExtStage = Join-Path $InstallRoot 'extension'
$StateDir = Join-Path $env:USERPROFILE '.chhmounh'
$TokenFile = Join-Path $StateDir 'token'
$FirefoxId = 'chhmounh@chhmounh.local'           # extension\manifest.firefox.json gecko id
$HostExe = Join-Path $BinDir 'chhmounh-host.exe'

Write-Host "Chhmounh_V1 installer for Windows"

# ---------- 0. extension ID from the pinned manifest key ----------
# Same algorithm as set-extension-id.ps1 / Chrome itself: SHA-256 of the
# DER key, first 128 bits, each hex nibble mapped 0-f -> a-p. A
# Load-unpacked install of the shipped extension always gets this ID,
# so allowed_origins is correct before the user even loads it.
$NibbleMap = 'abcdefghijklmnop'
$ExtId = $null
$mPath = Join-Path $Here 'extension\manifest.json'
if (Test-Path $mPath) {
  $m = Get-Content $mPath -Raw | ConvertFrom-Json
  if ($m.key) {
    $der = [Convert]::FromBase64String($m.key)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $hash = $sha.ComputeHash($der)[0..15]
    $sha.Dispose()
    $chars = foreach ($b in $hash) {
      $NibbleMap[$b -shr 4]
      $NibbleMap[$b -band 0xf]
    }
    $ExtId = -join $chars
  }
}
if (-not $ExtId -or $ExtId.Length -ne 32) {
  $ExtId = 'dediondjoepcjcgoialbllbdlomfkedp'   # fallback: the pinned key's ID
}

# ---------- 0b. stop and delete the old version ----------
Stop-ScheduledTask -TaskName 'chhmounh-hub' -ErrorAction SilentlyContinue
for ($i = 1; $i -le 5 -and (Test-Path $BinDir); $i++) {
  Get-Process | Where-Object { $_.Path -like "$BinDir\*" } | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 2
  Remove-Item $BinDir -Recurse -Force -ErrorAction SilentlyContinue
}
if (Test-Path $BinDir) { throw 'Old version is still in use. Close all browsers and run again.' }

# ---------- 1. binaries ----------
New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
$bins = @('chh.exe', 'chh-hub.exe', 'chhmounh-host.exe', 'psmux.exe', 'eye.exe')
$found = 0
foreach ($b in $bins) {
  $src = Join-Path $Here "bin\windows\$b"          # bundled prebuilt (this zip)
  if (-not (Test-Path $src)) { $src = Join-Path $Here "bin\$b" }
  if (-not (Test-Path $src)) { $src = Join-Path $Here "target\release\$b" }
  if (Test-Path $src) {
    Copy-Item $src (Join-Path $BinDir $b) -Force
    $found++
  }
}
# fake-tmux.exe: tests and psmux sessions use it when present.
foreach ($n in @('fake-tmux.exe', 'eye.exe')) {
  $src = Join-Path $Here "bin\windows\$n"
  if (Test-Path $src) { Copy-Item $src (Join-Path $BinDir $n) -Force }
}
# psmux.ps1 fallback is always bundled (works even with zero built exes).
Copy-Item (Join-Path $Here 'psmux\psmux.ps1') (Join-Path $BinDir 'psmux.ps1') -Force
if ($found -eq 0) {
  Write-Warning 'no prebuilt binaries found — this zip normally bundles bin\windows\*.exe'
  Write-Host '  (developers: cargo build --release --workspace; that is never required to use it)'
} else {
  Write-Host "  binaries: $found copied to $BinDir"
}

# ---------- 1b. legacy tool wrappers (bbpage etc. -> chh) ----------
foreach ($t in @('bbpage','bblock','bbjob','bbsess','board','setmode','memnote','hand','status','watch','daily_check','doctor','verify','scope_gate','filter','bgrep','tokmeter','tokpanel','memd2','boot','ask')) {
  $dst = Join-Path $BinDir "$t.cmd"
  "@echo off`r`n`"%~dp0chh.exe`" $t %*" | Set-Content -Path $dst -Encoding ASCII
}

# ---------- 2. native messaging manifests + registry ----------
New-Item -ItemType Directory -Path $NativeDir -Force | Out-Null
$chromiumManifest = Join-Path $NativeDir 'com.chhmounh.bridge.chromium.json'
$firefoxManifest = Join-Path $NativeDir 'com.chhmounh.bridge.firefox.json'
@{
  name = 'com.chhmounh.bridge'
  description = 'Chhmounh_V1 native messaging host'
  type = 'stdio'
  allowed_origins = @("chrome-extension://$ExtId/")
  path = $HostExe
} | ConvertTo-Json | ForEach-Object { [System.IO.File]::WriteAllText($chromiumManifest, $_) }  # UTF-8, no BOM
@{
  name = 'com.chhmounh.bridge'
  description = 'Chhmounh_V1 native messaging host'
  type = 'stdio'
  allowed_extensions = @($FirefoxId)
  path = $HostExe
} | ConvertTo-Json | ForEach-Object { [System.IO.File]::WriteAllText($firefoxManifest, $_) }  # UTF-8, no BOM

$registries = @(
  @{ Key = 'HKCU:\Software\Google\Chrome\NativeMessagingHosts'; File = $chromiumManifest; Browser = 'Chrome' },
  @{ Key = 'HKCU:\Software\Microsoft\Edge\NativeMessagingHosts'; File = $chromiumManifest; Browser = 'Edge' },
  @{ Key = 'HKCU:\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts'; File = $chromiumManifest; Browser = 'Brave' },
  @{ Key = 'HKCU:\Software\Mozilla\NativeMessagingHosts'; File = $firefoxManifest; Browser = 'Firefox' }
)
foreach ($r in $registries) {
  # The browser needs a SUBKEY named after the host, with the manifest path
  # as that subkey's (default) value. A named value on the parent key is ignored
  # and gives "Specified native messaging host not found".
  $hostKey = "$($r.Key)\com.chhmounh.bridge"
  if (-not (Test-Path $hostKey)) { New-Item -Path $hostKey -Force | Out-Null }
  Set-Item -Path $hostKey -Value $r.File
  # remove the wrong entry written by earlier installer versions
  Remove-ItemProperty -Path $r.Key -Name 'com.chhmounh.bridge' -ErrorAction SilentlyContinue
  # read it back so a failed registration stops the install
  if ((Get-Item -Path $hostKey).GetValue('') -ne $r.File) { throw "Registration failed for $($r.Browser): $hostKey" }
  Write-Host "  $($r.Browser): $($r.Key)\com.chhmounh.bridge -> $([System.IO.Path]::GetFileName($r.File))"
}

if (-not (Test-Path $HostExe)) { throw "Native host missing: $HostExe (antivirus may have removed it)" }

# ---------- 3. state + token ----------
foreach ($d in @('hub', 'memory\transcript', 'memory\facts', 'memory\summary', 'memory\archive', 'psmux', 'logs')) {
  New-Item -ItemType Directory -Path (Join-Path $StateDir $d) -Force | Out-Null
}
if (-not (Test-Path $TokenFile) -or -not (Get-Item $TokenFile).Length) {
  $bytes = New-Object byte[] 32
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $rng.GetBytes($bytes)
  $rng.Dispose()
  $token = ($bytes | ForEach-Object { $_.ToString('x2') }) -join ''
  Set-Content -Path $TokenFile -Value $token -NoNewline
}
Write-Host "  token:    $TokenFile"

# ---------- 4. PATH ----------
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath -notlike "*$BinDir*") {
  [Environment]::SetEnvironmentVariable('Path', "$userPath;$BinDir", 'User')
  Write-Host "  PATH:     added $BinDir (new terminals)"
}

# ---------- 5. hub service (logon task) ----------
$HubExe = Join-Path $BinDir 'chh-hub.exe'
if (Test-Path $HubExe) {
  $action = New-ScheduledTaskAction -Execute $HubExe -Argument "--token-file `"$TokenFile`""
  $trigger = New-ScheduledTaskTrigger -AtLogOn
  $settings = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Seconds 30) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
  try {
    Unregister-ScheduledTask -TaskName 'chhmounh-hub' -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask -TaskName 'chhmounh-hub' -Action $action -Trigger $trigger -Settings $settings | Out-Null
    Write-Host '  service:  scheduled task chhmounh-hub (at logon, auto-restart)'
    Start-ScheduledTask -TaskName 'chhmounh-hub' -ErrorAction SilentlyContinue
  } catch {
    # Fallback: Startup folder launcher.
    $launcher = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup\chhmounh-hub.cmd'
    "@echo off`r`n`"$HubExe`" --token-file `"$TokenFile`"" | Set-Content -Path $launcher
    Write-Host "  service:  startup launcher $launcher"
  }
} else {
  Write-Host '  service:  chh-hub.exe not present yet; run it manually when built'
}

# ---------- 5b. nightly memory compaction (chh-memory.timer equivalent) ----------
$ChhExe = Join-Path $BinDir 'chh.exe'
if (Test-Path $ChhExe) {
  $compactAction = New-ScheduledTaskAction -Execute $ChhExe -Argument "memory compact --all"
  $compactTrigger = New-ScheduledTaskTrigger -Daily -At '02:30'
  $compactSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
  try {
    Unregister-ScheduledTask -TaskName 'chhmounh-memory-compact' -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask -TaskName 'chhmounh-memory-compact' -Action $compactAction -Trigger $compactTrigger -Settings $compactSettings | Out-Null
    Write-Host '  service:  nightly memory compaction (02:30, chhmounh-memory-compact)'
  } catch {
    Write-Host '  service:  nightly compaction could not be registered (run: chh memory compact --all)'
  }
}

Write-Host ''
Write-Host 'installed:'
Write-Host "  install:  $InstallRoot"
Write-Host "  state:    $StateDir"
Write-Host "  extension id: $ExtId"

# ---------- 7. extension staging + guided load ----------
# Stable copy of extension\ for Load unpacked (Chrome/Edge/Brave) and
# Load Temporary Add-on (Firefox). Keeps the folder alive across re-runs.
if (Test-Path $ExtStage) { Remove-Item $ExtStage -Recurse -Force }
Copy-Item (Join-Path $Here 'extension') $ExtStage -Recurse -Force
Write-Host "  extension staged: $ExtStage"

if ($UpdateUrl) {
  # ---------- 7a. optional: silent install policy (zero touch) ----------
  # Requires the .crx + update manifest to be live at $UpdateUrl
  # (see make-crx.ps1). One JSON string value named ExtensionSettings
  # under each browser's HKCU policy root; existing entries are merged,
  # never overwritten. Works in Chrome, Edge and Brave (all read HKCU).
  # -PolicyExtId: the id of the SIGNED .crx (differs from the load-unpacked
  # id when the .crx was packed with a generated key). Defaults to the
  # manifest-key id, which is right when the .crx is packed from the
  # pinned key (store listings included).
  $PolicyId = if ($PolicyExtId -and $PolicyExtId.Length -eq 32) { $PolicyExtId } else { $ExtId }
  $entry = @{
    installation_mode = 'normal_installed'   # auto-install, user can still disable it
    update_url = $UpdateUrl
    override_update_url = $true
  }
  foreach ($root in @(
    'HKCU:\Software\Policies\Google\Chrome',
    'HKCU:\Software\Policies\Microsoft\Edge',
    'HKCU:\Software\Policies\BraveSoftware\Brave'
  )) {
    $name = (Split-Path $root -Leaf)
    if (-not (Test-Path $root)) { New-Item -Path $root -Force | Out-Null }
    $settings = @{}
    $existing = (Get-ItemProperty -Path $root -Name 'ExtensionSettings' -ErrorAction SilentlyContinue).ExtensionSettings
    if ($existing) {
      try { $settings = $existing | ConvertFrom-Json } catch { $settings = @{} }
      if ($settings -isnot [System.Management.Automation.PSCustomObject] -and $settings -isnot [hashtable]) {
        Write-Warning "  policy:   $name has an unreadable ExtensionSettings value; left untouched"
        continue
      }
    }
    if ($settings -is [hashtable]) {
      $settings[$PolicyId] = $entry
    } else {
      $settings | Add-Member -NotePropertyName $PolicyId -NotePropertyValue $entry -Force
    }
    $json = $settings | ConvertTo-Json -Compress -Depth 5
    Set-ItemProperty -Path $root -Name 'ExtensionSettings' -Value $json -Type String
    Write-Host "  policy:   $name -> extension auto-installs on next launch"
  }
  Write-Host "  policy:   update_url = $UpdateUrl"
} else {
  # ---------- 7b. default: open every installed browser ready to load ----------
  # Nothing is downloaded; the 3-click load is all that is left.
  try { Set-Clipboard -Value $ExtStage } catch {}
  $edgeExe = @("$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  $chromeExe = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  $braveExe = @("$env:LOCALAPPDATA\BraveSoftware\Brave-Browser\Application\brave.exe", "$env:ProgramFiles\BraveSoftware\Brave-Browser\Application\brave.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  $firefoxExe = @("$env:ProgramFiles\Mozilla Firefox\firefox.exe", "${env:ProgramFiles(x86)}\Mozilla Firefox\firefox.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1

  $launched = 0
  if ($chromeExe) { Start-Process $chromeExe -ArgumentList 'chrome://extensions'; $launched++ }
  if ($edgeExe)   { Start-Process $edgeExe -ArgumentList 'edge://extensions';   $launched++ }
  if ($braveExe)  { Start-Process $braveExe -ArgumentList 'brave://extensions'; $launched++ }
  Start-Process explorer.exe "/select,`"$ExtStage\manifest.json`""
  if ($firefoxExe) { Start-Process $firefoxExe -ArgumentList 'about:debugging#/runtime/this-firefox'; $launched++ }
  Write-Host "  browsers: opened extensions page in $launched browser(s) + Explorer at the staged folder"
}

Write-Host ''
Write-Host 'next (3 clicks, nothing to download):'
Write-Host '  1. in the browser window that just opened: turn on Developer mode'
Write-Host '  2. click Load unpacked'
Write-Host "  3. Ctrl+V (the folder is already on the clipboard): $ExtStage"
if ($UpdateUrl) {
  Write-Host '  (update_url mode: skip the clicks — the extension installs itself on next browser launch)'
}
Write-Host '  then in any terminal:'
Write-Host '  4. chh chat'
Write-Host '  5. chh doctor'
Write-Host 'Firefox (optional): about:debugging -> This Firefox -> Load Temporary Add-on ->'
Write-Host "  pick $($ExtStage)\manifest.firefox.json"
Write-Host 'full guide: SETUP-WINDOWS.md'
