@echo off
REM install.cmd — one-click bootstrap for the Chhmounh_V1 Windows installer.
REM HKCU-only; no admin, no compiler, nothing downloaded. Prebuilt binaries
REM are bundled in bin\windows\; the browser extension is staged locally and
REM your browsers open on their extensions page ready for Load unpacked.
REM Optional silent-extension mode (needs the .crx hosted once, see make-crx.ps1):
REM   powershell -ExecutionPolicy Bypass -File "%~dp0install.ps1" -UpdateUrl https://your-host/update-manifest.xml
echo.
echo === Chhmounh_V1 install (no admin, no downloads) ===
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
echo === finished ===
echo When the browser window opens: Developer mode ON, Load unpacked, Ctrl+V.
echo Then in a NEW terminal: chh chat
pause
