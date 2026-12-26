# Claude folder on Windows — whole-folder guide

This is the complete `Claude` environment (projects, security work, agent
memory, docs, the Chhmounh_V1 platform, archive, git history) with a Windows
version of the platform integrated: prebuilt `.exe` binaries, a Windows
installer, and the extension-ID script, all inside `5_system\chhmounh`.

Works on Windows 10/11 64-bit. No admin anywhere: everything installs into
HKCU and `%LOCALAPPDATA%`.

## 1. What the folder is

| Dir | Contents |
| --- | --- |
| `1_projects\` | live apps (mousectl, qhand, tokpanel, video-editing, wifimon, youtube-downloader, chhmounh.ai, …) |
| `2_security\` | scope-gated pentest work — `scope.txt` is law; never edit it |
| `3_agents\` | LIVE agent memory: agent1..20, global-memory, specialists, tasks |
| `4_docs\` | canonical user docs + guides |
| `5_system\` | the platform: `chhmounh\` (chh/chh-hub/chhmounh-host/psmux/eye + extension + docs + tests), `tools\` (python/bash toolset), `screen-eye\` |
| `archive\` | retired copies, moved with MANIFEST.tsv (never delete) |
| `brain\`, `ts-state\`, `.runtime\`, `system_Prompt\` | memory, wake state, scratch, prompt data |
| `bin\` | junction to `5_system\chhmounh\bin` (recreated on Windows by setup — the zip's Linux symlink points at `/home/akari/…`, which doesn't exist here) |
| `.git\` | full history, kept intact |

## 2. One-time setup (2 minutes)

From the folder root, in PowerShell:

```powershell
cd C:\wherever\Claude
powershell -ExecutionPolicy Bypass -File .\windows-setup.ps1
```

What it does:

1. runs the platform installer `5_system\chhmounh\scripts\install.ps1`
   (copies the **prebuilt** `chh.exe`, `chh-hub.exe`, `chhmounh-host.exe`,
   `psmux.exe` from `bin\windows\` — no compiler, nothing downloaded — to
   `%LOCALAPPDATA%\chhmounh\bin`; computes the extension ID from the pinned
   manifest `key` and writes native-messaging manifests + registry keys for
   Chrome/Edge/Brave/Firefox; generates the hub token; adds PATH; registers
   the hub logon task and the 02:30 nightly memory-compaction task; stages
   the extension to a stable folder, puts it on the clipboard and opens
   every installed browser on its extensions page);
2. rebuilds `bin\` as an NTFS junction to `5_system\chhmounh\bin`
   (Linux-symlink equivalent — needs no admin);
3. creates `%USERPROFILE%\.chhmounh\` state dirs.

Then 3 clicks in the browser window that just opened (Developer mode →
Load unpacked → Ctrl+V — the path is on the clipboard). The staged folder
also lives at `%LOCALAPPDATA%\chhmounh\extension`; pages:
`chrome://extensions`, `edge://extensions`, `brave://extensions`. (Firefox:
`about:debugging#/runtime/this-firefox` → Load Temporary Add-on →
`manifest.firefox.json`.)

Optional fully silent extension install (zero clicks for your users):
host the packed `.crx` once and install with
`-UpdateUrl https://your-host/update-manifest.xml` — see §3b in
`5_system\chhmounh\SETUP-WINDOWS.md` (`make-crx.ps1` does the packing).

Open a **new** terminal and:

```powershell
chh doctor    # verifies host, hub, token, extension link
chh chat       # talk to the browser AI pages from the terminal
```

Log in to at least one supported chat site (Claude, ChatGPT, Gemini, LMArena,
Perplexity, Mistral, DeepSeek, Kimi, z.ai, Qwen) in that browser profile.

## 3. The extension-ID script

```powershell
# use a known ID directly:
powershell -File 5_system\chhmounh\scripts\set-extension-id.ps1 -ExtensionId <32-char id>

# compute from any manifest.json that has a "key" (Chrome's own algorithm):
powershell -File 5_system\chhmounh\scripts\set-extension-id.ps1 -FromManifest path\to\manifest.json

# sniff it from an installed browser profile:
powershell -File 5_system\chhmounh\scripts\set-extension-id.ps1 -FromProfile Chrome   # or Edge, Brave

# Firefox add-on id too / preview only:
powershell -File 5_system\chhmounh\scripts\set-extension-id.ps1 -ExtensionId <id> -FirefoxId chhmounh@chhmounh.local
powershell -File 5_system\chhmounh\scripts\set-extension-id.ps1 -Show
```

It rewrites `allowed_origins` in the native-host manifest(s) the installer
wrote — one run covers Chrome, Edge and Brave (they share the manifest via
their registry keys). Reload the extension afterwards, then `chh doctor`.

## 4. What works on Windows out of the box

* the whole Chhmounh_V1 platform: `chh chat` (terminal chat streaming from
  your browser AI pages), `chh memory`, `chh fs`, `chh traffic`,
  `chh update`, `chh doctor`, hub + native host + extension, psmux
  (and the pure-PowerShell `psmux.ps1` fallback)
* all data folders: agent memory, projects, security work, docs, archive —
  they are data/docs and are platform-independent
* `.git\` history: `git` for Windows works on it directly

## 5. What stays Linux-only (by design)

| Item | Why | Windows story |
| --- | --- | --- |
| `chh eyectl` (synthetic keyboard/mouse via `/dev/uinput`) | uinput is a Linux kernel device | returns a clear "Linux-only" error; nothing else uses it |
| `eye.exe` (xdg-desktop-portal screenshots) | talks to the Linux desktop portal | exits with an error — harmless; `5_system\screen-eye` same |
| `5_system\tools\` python/bash toolset | many scripts call linux tools (`gdbus`, `/dev/uinput`, systemd units, `chh-hub.service`, launchd plist) | kept unchanged; run under WSL if you need them |
| `wake_guard_v2.py` / `wake-watch.desktop` (README mentions) | not actually in the zip — they lived outside it | use `chh` on demand, or Task Scheduler |

Practical rule: the platform (`chh` + hub + host + extension + psmux) is fully
native on Windows; the legacy `5_system\tools` python/bash layer is data +
docs on Windows — run it in WSL when you actually need it.

## 6. Uninstall (platform only; folder data is never touched)

```powershell
powershell -ExecutionPolicy Bypass -File 5_system\chhmounh\scripts\uninstall.ps1
# optionally: (Get-Item .\bin).Delete()   to remove the junction
```

Removes the scheduled tasks, registry keys, PATH entry, and
`%LOCALAPPDATA%\chhmounh`. Agent memory/projects stay in the folder; your
`%USERPROFILE%\.chhmounh` state is kept unless you pass `-RemoveState`.

## 7. Building the platform from source

Full Rust workspace + tests ship in `5_system\chhmounh` (that is what the
bundled `bin\windows\*.exe` were built from):

```powershell
cd 5_system\chhmounh
rustup target add x86_64-pc-windows-gnu   # or MSVC + Visual Studio
cargo build --release --target x86_64-pc-windows-gnu --workspace
node --test tests\*.test.js               # extension unit tests
# re-run scripts\install.ps1 to pick up the new binaries
```

Platform details: `5_system\chhmounh\README.md` (architecture, v1.1 notes) and
`5_system\chhmounh\docs\` (DESIGN-PSMUX / MESH / MEMORY / TRAFFIC, UPDATER).
Windows-specific details: `5_system\chhmounh\SETUP-WINDOWS.md`.
