# set-extension-id.ps1 — point the native-messaging host manifests at a
# specific Chromium extension ID (and optionally a Firefox add-on id).
#
# Usage:
#   .\set-extension-id.ps1 -ExtensionId abcdefghijklmnopqrstuvwxyzaaaaaaa
#       Use a known ID directly (32 chars, letters a-p only).
#
#   .\set-extension-id.ps1 -FromManifest ..\extension\manifest.json
#       Compute the ID from the manifest's "key" field (SHA-256 of the DER
#       key, first 128 bits, hex nibbles mapped 0-f -> a-p). This is the
#       same algorithm Chrome uses, so it always matches the unpacked
#       extension that ships in this package.
#
#   .\set-extension-id.ps1 -FromProfile Chrome
#       Scan the default Chrome/Edge/Brave profile's Preferences/Secure
#       Preferences for an extension named "Chhmounh" and use its ID.
#       Useful when the extension was loaded unpacked before its key was
#       pinned, or on a machine where a different key got used.
#
#   .\set-extension-id.ps1 -Show
#       Just print the ID that would be used (from manifest key) and the
#       current manifests, changing nothing.
#
# Behavior:
#   * rewrites allowed_origins in the Chromium native-host manifest at
#     %LOCALAPPDATA%\chhmounh\native\com.chhmounh.bridge.chromium.json
#     (Chrome, Edge, Brave all read this file via their registry keys)
#   * optionally sets allowed_extensions in the Firefox manifest
#     (-FirefoxId chhmounh@chhmounh.local)
#   * validates the ID (32 chars, a-p) and refuses anything else
#   * prints a diff-style summary of what changed
#
param(
  [string]$ExtensionId,
  [string]$FromManifest,
  [ValidateSet('Chrome','Edge','Brave')]
  [string]$FromProfile,
  [string]$FirefoxId,
  [switch]$Show,
  [switch]$Quiet
)

$ErrorActionPreference = 'Stop'

$NativeDir    = Join-Path $env:LOCALAPPDATA 'chhmounh\native'
$ChromiumJson = Join-Path $NativeDir 'com.chhmounh.bridge.chromium.json'
$FirefoxJson  = Join-Path $NativeDir 'com.chhmounh.bridge.firefox.json'
$DefaultManifest = Join-Path $PSScriptRoot '..\extension\manifest.json'

# ---------- ID derivation from a manifest "key" ----------
$NibbleMap = 'abcdefghijklmnop'
function Get-IdFromManifestKey([string]$manifestPath) {
  if (-not (Test-Path $manifestPath)) { return $null }
  $m = Get-Content $manifestPath -Raw | ConvertFrom-Json
  if (-not $m.key) { return $null }
  $der = [Convert]::FromBase64String($m.key)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $hash = $sha.ComputeHash($der)[0..15]   # first 128 bits
  $sha.Dispose()
  # 16 bytes -> 32 nibbles, each mapped 0-f -> a-p
  $chars = foreach ($b in $hash) {
    $NibbleMap[$b -shr 4]
    $NibbleMap[$b -band 0xf]
  }
  return -join $chars
}

# ---------- ID sniffed from an installed browser profile ----------
function Get-IdFromProfile([string]$browser) {
  $roots = @{
    'Chrome' = Join-Path $env:LOCALAPPDATA 'Google\Chrome\User Data'
    'Edge'   = Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data'
    'Brave'  = Join-Path $env:LOCALAPPDATA 'BraveSoftware\Brave-Browser\User Data'
  }
  $root = $roots[$browser]
  if (-not (Test-Path $root)) { return $null }
  $prefs = Get-ChildItem $root -Directory | Where-Object { $_.Name -eq 'Default' -or $_.Name -like 'Profile *' }
  foreach ($p in $prefs) {
    foreach ($prefFile in @('Preferences','Secure Preferences')) {
      $f = Join-Path $p.FullName $prefFile
      if (-not (Test-Path $f)) { continue }
      try {
        $j = Get-Content $f -Raw | ConvertFrom-Json
        $ext = $j.extensions.settings
        if (-not $ext) { continue }
        foreach ($prop in $ext.PSObject.Properties) {
          $e = $prop.Value
          if ($e.path -and (Test-Path $e.path) -and (Test-Path (Join-Path $e.path 'manifest.json'))) {
            if ((Get-Content (Join-Path $e.path 'manifest.json') -Raw | ConvertFrom-Json).name -match 'Chhmounh') {
              return $prop.Name   # the property name IS the extension ID
            }
          }
        }
      } catch { continue }
    }
  }
  return $null
}

function Test-ExtensionId([string]$id) {
  return $id -and $id.Length -eq 32 -and $id -cmatch '^[a-p]+$'
}

# ---------- resolve which ID to use ----------
$id = $ExtensionId
$source = 'command line'

if (-not $id -and $FromProfile) {
  $id = Get-IdFromProfile $FromProfile
  $source = "$FromProfile profile"
  if (-not $id) { Write-Error "No Chhmounh extension found in $FromProfile profile. Was it loaded unpacked?"; exit 1 }
}
if (-not $id) {
  $mPath = if ($FromManifest) { $FromManifest } else { $DefaultManifest }
  $id = Get-IdFromManifestKey $mPath
  $source = "manifest key ($mPath)"
  if (-not $id) { Write-Error "manifest has no 'key' field and no -ExtensionId given"; exit 1 }
}
if (-not (Test-ExtensionId $id)) {
  Write-Error "Invalid extension ID '$id' (from $source): must be 32 chars, letters a-p only."
  exit 1
}

Write-Host "extension ID: $id  (source: $source)"

if ($Show) {
  foreach ($f in @($ChromiumJson, $FirefoxJson)) {
    if (Test-Path $f) {
      Write-Host "--- $f"
      Get-Content $f | ForEach-Object { Write-Host "  $_" }
    } else { Write-Host "--- $f (missing)" }
  }
  exit 0
}

if (-not (Test-Path $ChromiumJson)) {
  Write-Error "Native-host manifest not found: $ChromiumJson`nRun install.ps1 first."; exit 1
}

# ---------- rewrite the Chromium manifest ----------
$cm = Get-Content $ChromiumJson -Raw | ConvertFrom-Json
$old = @($cm.allowed_origins) -join ', '
$cm.allowed_origins = @("chrome-extension://$id/")
[System.IO.File]::WriteAllText($ChromiumJson, ($cm | ConvertTo-Json -Depth 5))
if (-not $Quiet) {
  Write-Host "updated: $ChromiumJson"
  if ($old) { Write-Host "  was: $old" }
  Write-Host "  now:  chrome-extension://$id/"
}

# ---------- optionally rewrite the Firefox manifest ----------
if ($FirefoxId -and (Test-Path $FirefoxJson)) {
  $fm = Get-Content $FirefoxJson -Raw | ConvertFrom-Json
  $fold = @($fm.allowed_extensions) -join ', '
  $fm.allowed_extensions = @($FirefoxId)
  [System.IO.File]::WriteAllText($FirefoxJson, ($fm | ConvertTo-Json -Depth 5))
  if (-not $Quiet) {
    Write-Host "updated: $FirefoxJson"
    if ($fold) { Write-Host "  was: $fold" }
    Write-Host "  now:  $FirefoxId"
  }
}

if (-not $Quiet) {
  Write-Host ''
  Write-Host 'Next: reload the extension (chrome://extensions -> refresh icon) and run: chh doctor'
}
