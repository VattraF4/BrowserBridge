# make-crx.ps1 — pack the Chhmounh_V1 extension into a .crx for the
# self-hosted zero-touch route (-UpdateUrl in install.ps1).
#
# Why: Chrome/Edge/Brave can silently install an extension ONLY from a URL
# (store or your own https server) — a local path can no longer be used
# (registry local-CRX installs blocked since Chrome 33; --load-extension
# removed from branded Chrome 137). If you host the .crx once, users get
# a fully silent install via the HKCU ExtensionSettings policy.
#
# This is a DEVELOPER script: run once, publish the output, and pass the
# URL to installers. It uses the browser's own --pack-extension so there
# is no custom crypto to trust. No admin needed.
#
# Usage:
#   .\make-crx.ps1                                # pack to .\build-crx\
#   .\make-crx.ps1 -Browser Chrome               # prefer Chrome over Edge
#   .\make-crx.ps1 -OutDir C:\publish\chh        # custom output dir
#   .\make-crx.ps1 -Key .\build-crx\chhmounh.pem # reuse the key so the
#                                                # extension ID is stable
#   .\make-crx.ps1 -AppId <32-char id>           # the real ID of this .crx
#                                                # (see note below)
#
# IMPORTANT — extension ID:
#   The shipped manifest.json pins a public "key", so load-unpacked always
#   gets the ID dediondjoepcjcgoialbllbdlomfkedp. But a .crx is SIGNED, and
#   signing needs the PRIVATE key. On the first run (no -Key) the browser
#   generates a new key pair, so that .crx gets a DIFFERENT id. Find it on
#   chrome://extensions after loading the crx once (or trust -AppId from the
#   previous run), then:
#     1. keep the emitted chhmounh.pem forever and pack with -Key from now on
#     2. pass -AppId <that id> so update-manifest.xml matches the .crx
#     3. installers then pass: install.ps1 -UpdateUrl <url> -PolicyExtId <that id>
#   (The alternative: publish on the Chrome Web Store / Edge Add-ons and
#    skip all of this — the store id is stable.)

param(
  [string]$Browser = 'Edge',
  [string]$OutDir = '',
  [string]$Key = '',
  [string]$AppId = ''
)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $PSScriptRoot
$ExtDir = Join-Path $Here 'extension'
$ManifestKeyId = 'dediondjoepcjcgoialbllbdlomfkedp'

# ---------- browser exe ----------
$candidates = @{
  Chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
             "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe")
  Edge   = @("$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
             "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe")
  Brave  = @("$env:LOCALAPPDATA\BraveSoftware\Brave-Browser\Application\brave.exe",
             "$env:ProgramFiles\BraveSoftware\Brave-Browser\Application\brave.exe")
}
$exe = $candidates[$Browser] | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $exe) {
  foreach ($b in @('Edge','Chrome','Brave')) {
    $exe = $candidates[$b] | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($exe) { Write-Host "  browser:  using $b (requested $Browser not found)"; break }
  }
}
if (-not $exe) { Write-Error 'No Chromium-family browser found (Edge/Chrome/Brave).'; exit 1 }
Write-Host "  browser:  $exe"

if (-not $OutDir) { $OutDir = Join-Path (Get-Location) 'build-crx' }
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$OutDir = [System.IO.Path]::GetFullPath($OutDir)

# ---------- pack ----------
$crx = Join-Path $OutDir 'chhmounh.crx'
$args = @("--pack-extension=`"$ExtDir`"", "--pack-extension-output=`"$crx`"")
if ($Key) {
  if (-not (Test-Path $Key)) { Write-Error "Key not found: $Key"; exit 1 }
  $args += "--pack-extension-key=`"$([System.IO.Path]::GetFullPath($Key))`""
}
Write-Host "  packing:  $ExtDir -> $crx"
Start-Process $exe -ArgumentList $args -Wait
if (-not (Test-Path $crx)) { Write-Error 'Pack failed (no .crx produced).'; exit 1 }

# ---------- locate the .pem the browser wrote (first run only) ----------
# Chrome/Edge save it as a SIBLING of the extension folder, or inside the
# output dir; check the known shapes and copy it into OutDir for safekeeping.
$pemDest = Join-Path $OutDir 'chhmounh.pem'
if (-not $Key) {
  $pemCandidates = @(
    (Join-Path (Split-Path $ExtDir -Parent) 'extension.pem'),
    (Join-Path (Split-Path $ExtDir -Parent) 'chhmounh.pem'),
    (Join-Path $ExtDir 'chhmounh.pem'),
    $pemDest
  )
  $pem = $pemCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($pem -and (Test-Path $pemDest) -eq $false) { Copy-Item $pem $pemDest -Force }
  if (Test-Path $pemDest) {
    Write-Host "  key:      $pemDest"
    Write-Host '            keep it forever; pack with -Key so the id is stable'
  } else {
    Write-Warning '  no .pem found after packing; check the extension folder parent'
  }
}

# ---------- update manifest ----------
# codebase must be the ABSOLUTE https URL where the .crx will live.
# Replace your-host.example with the real host before publishing.
$BaseUrl = 'https://your-host.example/chhmounh/'
$m = Get-Content (Join-Path $ExtDir 'manifest.json') -Raw | ConvertFrom-Json
$useId = if ($AppId) { $AppId } else { $ManifestKeyId }
if (-not $AppId -and -not $Key) {
  Write-Warning "  appid:    using the manifest-key id ($ManifestKeyId) but this .crx was"
  Write-Warning '            packed with a generated key -> its REAL id will differ.'
  Write-Warning '            load it once, read the id on chrome://extensions, re-run with'
  Write-Warning '            -AppId <id> (and pack with -Key from then on).'
}
$xml = @"
<?xml version="1.0" encoding="UTF-8"?>
<gupdate xmlns="http://www.google.com/update2/response" protocol="2.0">
  <app appid="$useId">
    <updatecheck codebase="$($BaseUrl)chhmounh.crx" version="$($m.version)" />
  </app>
</gupdate>
"@
$xmlPath = Join-Path $OutDir 'update-manifest.xml'
Set-Content -Path $xmlPath -Value $xml -Encoding UTF8
Write-Host "  manifest: $xmlPath (appid: $useId)"
Write-Host ''
Write-Host 'publish chhmounh.crx + update-manifest.xml (fix the codebase URL first!), then:'
Write-Host "  install.ps1 -UpdateUrl https://your-host.example/chhmounh/update-manifest.xml -PolicyExtId $useId"
