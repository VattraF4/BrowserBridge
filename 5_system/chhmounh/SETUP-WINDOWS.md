# Chhmounh_V1 — Windows setup guide

This package is the Windows edition of Chhmounh_V1: your terminal (`chh chat`)
talking to the AI chat pages you already have open in your browser (ChatGPT,
Claude, Gemini, LMArena and more) — no API keys needed for the browser path.

**Nothing to download, nothing to compile.** The Windows binaries are bundled
prebuilt in `bin\windows\`, and the installer puts everything in place and
then opens your browsers already sitting on their extensions page, with the
extension folder on your clipboard — the only thing left is 3 clicks
(Developer mode → Load unpacked → Ctrl+V).

Works with Chrome, Edge, Brave and Firefox on Windows 10/11 (64-bit).
Everything installs per-user (HKCU) — no admin prompt, ever.

---

## 1. What's in the folder

```
5_system\chhmounh\
├── SETUP-WINDOWS.md        this guide
├── README.md               full platform README (all features)
├── scripts\
│   ├── install.cmd         one-click installer (calls install.ps1)
│   ├── install.ps1         the installer (HKCU only — no admin)
│   ├── uninstall.ps1       clean removal (keeps your data by default)
│   ├── set-extension-id.ps1  re-point the native host at a different
│   │                         extension ID (§5)
│   └── make-crx.ps1        developer helper: pack a .crx + update
│                           manifest for the silent-install route (§3b)
├── bin\windows\            PREBUILT Windows x64 binaries (PE32+):
│   ├── chh.exe             the CLI (chat, memory, fs, traffic, update, doctor)
│   ├── chh-hub.exe         the loopback WebSocket hub
│   ├── chhmounh-host.exe   the native-messaging host (browser bridge).
│   │                       v1.2: on Windows it now runs the FIRST-version
│   │                       execution model (one persistent piped PowerShell,
│   │                       no terminal, no prompt echo). CHH_BRIDGE=ps|mux
│   │                       picks the engine (default ps on Windows, mux on
│   │                       Linux/macOS); CHH_PS_CMD replaces the shell.
│   ├── psmux.exe           the portable multiplexer
│   ├── eye.exe             screen-eye helper (portal-based; Linux use only)
│   └── fake-tmux.exe       deterministic tmux stub for tests/benchmarks
├── bin\                    Linux binaries + psmux + helpers (unchanged)
├── psmux\psmux.ps1         pure-PowerShell fallback multiplexer
├── extension\              the browser extension (load unpacked)
├── docs\                   design docs (PSMUX, MESH, MEMORY, TRAFFIC, ...)
└── src\                    Rust workspace + tests (developers only, §8)
```

## 2. Install (one double-click)

1. Unzip the `Claude` folder anywhere you like.
2. Double-click **`5_system\chhmounh\scripts\install.cmd`**.

The installer:

* copies the prebuilt binaries to `%LOCALAPPDATA%\chhmounh\bin`
* computes the extension ID from the pinned manifest `key` and writes the
  native-messaging manifests + registry keys for **Chrome, Edge, Brave and
  Firefox** (HKCU only — no admin prompt) — so the extension can connect the
  moment it is loaded, on every machine, without any post-install step
* generates the hub token at `%USERPROFILE%\.chhmounh\token`
* puts `%LOCALAPPDATA%\chhmounh\bin` on your user PATH
* registers a logon scheduled task for the hub (auto-restart) and a
  nightly 02:30 memory-compaction task
* stages the extension to `%LOCALAPPDATA%\chhmounh\extension` (stable path
  that survives re-runs) and creates `%USERPROFILE%\.chhmounh\` state dirs
* drops `bbpage`, `bblock`, `board`, ... legacy command wrappers

If Windows Firewall asks about `chh-hub.exe` (port 48443, LAN mesh): click
**Cancel/No** if you only use one machine — it is optional, for hubs on
multiple machines finding each other.

## 3. Load the browser extension (3 clicks)

The installer already did the hard part: it opened each installed browser
directly on its extensions page, put the staged folder path on your
clipboard, and opened Explorer at the folder. In the browser window:

1. turn on **Developer mode** (top-right toggle);
2. click **Load unpacked**;
3. **Ctrl+V** — the path is already on the clipboard.

Nothing is downloaded at any point. (If you closed the windows: the folder
is `%LOCALAPPDATA%\chhmounh\extension`, pages are `chrome://extensions`,
`edge://extensions`, `brave://extensions`.)

Because the manifest `key` pins the extension ID
(`dediondjoepcjcgoialbllbdlomfkedp` on every machine), `allowed_origins`
was already correct before you loaded it. If the browser ever reports
"not allowed", run `chh doctor` and §5.

**Firefox**: `about:debugging#/runtime/this-firefox` → **Load Temporary
Add-on** → pick `manifest.firefox.json` in the staged folder. (Temporary
add-ons need reloading after each browser restart — for daily Firefox use,
prefer a Chromium browser.)

### 3b. Fully silent extension install (optional, one-time setup by you)

Chrome/Edge/Brave refuse to install extensions from a local path — that is
a browser security wall (local-CRX registry installs blocked since Chrome
33; `--load-extension` removed from branded Chrome in v137). What they *do*
accept is a **URL you control**. So if you host the packed extension once:

```powershell
cd 5_system\chhmounh\scripts
.\make-crx.ps1                       # packs chhmounh.crx + update-manifest.xml
# edit update-manifest.xml: set the real codebase https URL
# publish chhmounh.crx + update-manifest.xml at any https host (GitHub
# Releases, your server, ...)
# find the id of the signed crx by loading it once (chrome://extensions),
# then reuse the emitted .pem with -Key so the id never changes
```

then ship installers with:

```powershell
.\install.ps1 -UpdateUrl https://your-host/update-manifest.xml -PolicyExtId <crx-id>
```

and every user's Chrome/Edge/Brave installs the extension **by itself** on
next launch — zero clicks, zero prompts. The policy entry is HKCU, merges
with existing `ExtensionSettings` instead of clobbering them, and
uninstall.ps1 removes it again. (The absolute zero-friction alternative:
publish on the Chrome Web Store / Edge Add-ons; store ids are stable.)

## 4. First run

Open a **new** PowerShell / Windows Terminal window (so the updated PATH is
picked up) and:

```powershell
chh doctor        # verifies host, hub, token, extension link
chh chat          # talk to the browser AIs from the terminal
```

Make sure you are **logged in** to at least one of the supported chat sites
(Claude, ChatGPT, Gemini, LMArena, Perplexity, Mistral, DeepSeek, Kimi, z.ai,
Qwen) in the same browser profile. The chat UI appears in your terminal; pick
a target with `Tab` if several pages are open.

Other commands:

```powershell
chh chat --agent agent1@other-pc   # agent on another machine (LAN mesh)
chh memory show agent1             # memory summary + recent events
chh fs ls                          # sandboxed folder navigation
chh traffic                        # hub metrics
chh update --check                 # check GitHub for updates
```

## 5. The set-extension-id script

One script to take the extension ID — for when you use a **different**
extension build (e.g. your own fork, or a store-installed copy whose ID
differs), or when the browser reports the link is not allowed:

```powershell
# use a known ID directly:
powershell -File .\scripts\set-extension-id.ps1 -ExtensionId abcdefghijklmnopqrstuvwxyzabcdef

# or compute it from any manifest.json that carries a "key":
powershell -File .\scripts\set-extension-id.ps1 -FromManifest path\to\manifest.json

# or sniff it from the browser profile that has Chhmounh installed:
powershell -File .\scripts\set-extension-id.ps1 -FromProfile Chrome   # or Edge, Brave

# Firefox add-on id as well:
powershell -File .\scripts\set-extension-id.ps1 -ExtensionId <id> -FirefoxId chhmounh@chhmounh.local

# preview only (change nothing):
powershell -File .\scripts\set-extension-id.ps1 -Show
```

It validates the ID (32 chars, `a-p`), rewrites
`%LOCALAPPDATA%\chhmounh\native\com.chhmounh.bridge.chromium.json`
(`allowed_origins`) and optionally the Firefox manifest
(`allowed_extensions`), then tells you to reload the extension and run
`chh doctor`. Chrome, Edge and Brave all read the same manifest through their
registry keys, so one run covers every Chromium browser.

## 6. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `chh` is not recognized | Open a new terminal (PATH refresh), or log off/on; check `echo %PATH%` contains `%LOCALAPPDATA%\chhmounh\bin` |
| "Native host has exited" / extension can't connect | Run `chh doctor`. If the extension ID differs from the pinned one, use `set-extension-id.ps1` (§5) |
| Hub not running | `Get-ScheduledTask chhmounh-hub` — or just run `chh-hub --token-file "%USERPROFILE%\.chhmounh\token"` manually |
| Nothing in `chh chat` | You must be logged in to a supported chat site in that browser profile; keep the tab open (hidden is fine) |
| Firewall prompt at install | Safe to decline; it is only for the optional LAN mesh between machines |
| Want a hard reset | `chh doctor --fix` re-checks paths, then re-run `install.cmd` (it is safe to re-run) |

## 7. Uninstall

```powershell
powershell -File .\scripts\uninstall.ps1
# add -RemoveState to also delete %USERPROFILE%\.chhmounh (token + memory)
```

Removes the scheduled tasks, registry keys, PATH entry, any silent-install
policy entries, and `%LOCALAPPDATA%\chhmounh` (binaries, manifests, staged
extension). The extension itself: `chrome://extensions` → Remove.

## 8. Building from source (developers only — never required)

The Windows binaries are bundled prebuilt. You only need this section to
hack on the code. The full Rust workspace ships in the folder (it is what
`bin\windows\` was built from):

```powershell
cd 5_system\chhmounh
rustup target add x86_64-pc-windows-gnu   # or use MSVC + Visual Studio
cargo build --release --workspace
node --test tests\*.test.js               # extension unit tests
# outputs go to target\release\*.exe; re-run scripts\install.ps1 to pick them up
```

Note: `eye.exe` (xdg-desktop-portal screenshots) is a Linux helper; on Windows
it starts and exits with an error — harmless, nothing depends on it.
`fake-tmux.exe` is a deterministic tmux stub used by the test suite and
benchmarks, not needed at runtime.

Full architecture, security model and the v1.1 notes are in `README.md`;
deep design docs are in `docs\`.
