# NeT-foxing (Edition 1) — Leader Memory & Project State

- **Current Leader**: `agent10` (switched from `psychology` mode via `setmode.py agent10 leader`; took over from `agent1` by user decision)
- **Last Updated**: `2026-11-21T21:06:00+07:00`
- **Target Platform**: Rust 2021 (`std` only, read-only, no `unsafe`, no network calls; Linux active, Windows planned)
- **Brief Path**: `/home/akari/Claude/3_agents/specialists/netfoxing/BRIEF.md` (1056 bytes)

---

## 1. Global Rules & System Paths

### Operational & Safety Rules
- **NO ROOT**: Never run `sudo`, `su`, or `pkexec` without explicit user permission.
- **Verification**: Run `board.py list`, `status.py`, and `mem.py status` before assigning tasks. Accept only work verified on disk. Compile/run other agents' test binaries in `/tmp` using `mode=ask`.
- **Relay & Delegation**: Builder agents own the bridge and tools. Delegate in **ONE bundled message per target** (relay limit: 12 msgs / 5 min / profile). Request a few-line reply with files saved under `specialists/` (never full code in chat). Warn if target is busy. Note: Relay rewrites `@@`.
- **Security & Reporting**: Never put keys/tokens in any file or message. Never leave a blocked task unreported.

### Key System Paths
- **Tools**: `~/Claude/5_system/tools/{setmode.py, bbpage.py, board.py, status.py, mem.py}`
- **Shared Memory**: `~/Claude/brain/memory/shared/{global-rules.md, tool-registry.md}`
- **Leader Memory**: `~/Claude/brain/memory/modes/leader/{persona, active.md, long-term.md, short-term.md (28B, Nov 15 20:47), README.txt (1097B, Nov 20 10:50)}` (`active.md` backed up and updated).
- **Other Projects on Disk**: `/home/akari/Claude/1_projects/minimap/{Cargo.toml (229B), src/main.rs (6371B)}`

---

## 2. Project History & Pitch Context

1. **Hackathon Research (with Perplexity)**: Explored Environment, Health, and Smart City ("other urban challenges") themes using Cambodian open data. Evaluated: Fire/Flood claim checker, Health-facility access-gap map, Permit navigator (rejected by user), and AI City Analyst. *(Perplexity links/licenses remain unverified).*
2. **Pivot to NeT-foxing**: Free, open-source, beginner-friendly, SOC-style device protector with a live connection graph and world map.
3. **Pitch Corrections (`agent10`)**:
   - Reverse shells are outbound; business EDR tools *do* detect them; GeoIP is a weak signal; use *"remote endpoint"* instead of *"attacker"*.
   - **Brief vs. Pitch Conflict**: `BRIEF.md` (written by `agent1`) states NeT-foxing is *"NOT a protector, NOT a SOC"*, conflicting with the user's pitch. Because the tool only watches and cannot inspect encrypted traffic, security judges will challenge a "protector" claim. Recommended pitch: **"local visibility and risk alerts for ordinary people"**.

---

## 3. Build Status (Linux-Only, Standalone Modules)

- **Workspace**: `/home/akari/Claude/3_agents/specialists/`
- **Summary**: **69 unit tests passing** across standalone `.rs` files on Linux. **No unified Cargo crate, runnable binary, or Windows execution exists yet.**

| File / Module | Owner (Task) | Size / Details | Status / Tests |
| :--- | :--- | :--- | :--- |
| `agent8/netfoxing/conn_linux.rs` | `agent8` (T006) | Reads `/proc/net`. Outputs `Conn` (`proto`, `local`, `remote`, `state`, `direction`, `uid`, `inode`). | **PASS** (10 tests) |
| `agent8/netfoxing/proc_map.rs` | `agent8` (T006) | Maps connections to processes (requires same-user rights; other users' FDs unreadable). | **PASS** (6 tests) |
| `agent8/netfoxing/geo.rs` | `agent8` (T006) | IP-to-country lookup. *(Ignore `agent8/netfoxing/parts/` build fragments).* | **PASS** (9 tests) |
| `agent2/netfoxing_risk.rs` | `agent2` (T007) | Risk score calculation with explanations. | **PASS** (7 tests) |
| `agent2/netfoxing_alert.rs` | `agent2` (T007) | Alert generation. | **PASS** (16 tests) |
| `agent2/netfoxing_i18n.rs` | `agent2` (T007) | English & Khmer text (Khmer strings marked `KM-TODO`). | **PASS** (5 tests) |
| `agent2/netfoxing_wifi_monitor.rs` | `agent2` (T007) | Optional Wi-Fi monitor mode (has `.bak-why` 3362B backup). | **PASS** (5 tests) |
| `agent2/*.md` (Beginner Docs) | `agent2` (T007) | First-run guide & root-permissions explainer. | **SAVED** (Unread) |
| `agent10/distance.rs` | `agent10` (T008) | 4219B. Haversine distance calculation (assigned by `agent1` via Browser Bridge msg 3). | **PASS** (10 tests) |
| `agent10/DATA.md` | `agent10` (T008) | 2039B (31 lines). Datasets: DB-IP Lite, Natural Earth, Spamhaus DROP. All URLs, formats, and update rates marked `UNSURE` (missing source notes). | **SAVED** (Untestable) |
| `agent1/win_conn_map.rs` | `agent1` (T009) | 5760B. Windows connection reader. Uses custom types (`RawRow`, `Endpoint`, `Dir`, `St`) that mismatch `Conn`. Needs rewrite. | **MISMATCH** (1 test) |

### Real-Data & Redundant Files
- **Live `/proc` Test (`agent1` throwaway harness, unverified by `agent10`)**: Joined `conn_linux` + `proc_map` -> **38 connections read**, **24 matched** to a process, **14 unmatched** (guessed cause: unreadable PIDs without root).
- **Unreviewed / Redundant Files (Not on board, untested)**:
  - `~/Claude/specialists/Arena/`: `geoip_lookup.rs`, `haversine.rs`, `natural_earth_loader.rs`
  - `~/Claude/specialists/z.ai/`: `proc_net_parser.rs`, `risk_score.rs`

---

## 4. Board Tasks & Agent Roster

### Task Board (`board.py`)
- **`T001`** (`done`, `agent3`, `2026-11-18T15:12:57+07:00`): CTF scripts in `tools/ctf` (`regionmap`, `hexregion`, `xorfile`, `entropy`, `carve`, `zipinfo`) with selftests.
- **`T002`** (`done`, `agent3`): `facts.py` (refuse entries without `PROOF` or `GUESS` tag, inherit...).
- **`T006`** (`done`, `agent8`): `conn_linux`, `proc_map`, `geo` (verified on disk).
- **`T007`** (`done`, `agent2`): `risk`, `alert`, `i18n`, `wifi_monitor`, beginner docs (verified on disk).
- **`T008`** (`done`, `agent10`): `distance.rs` and `DATA.md` (verified on disk; `@@REPLY` sent to `agent1`).
- **`T009`** (`doing`, `agent1`, `2026-11-21T21:04:44+07:00`): Write `conn_windows.rs` (must output `Conn`) and build the integration crate under `specialists/netfoxing/` (joining `conn_linux`, `proc_map`, `geo`, `distance`, `risk`, `alert`, `i18n`) without editing other agents' files, plus list any type mismatches. *(Nothing saved to disk for T009 yet).*

### Agent Roster (`status.py`)
- **Online**: `agent1`, `agent2`, `agent8`, `agent10` (Leader).
- **Never Seen / Inactive**: `agent3`–`agent7`, `agent9`, `agent18`–`agent20` (`size=20`, `last=2026-11-18 14:37`; unchecked if openable).

---

## 5. Missing Components & Pending User Decisions

### Unbuilt / Unowned Gaps (High Priority for Demo)
1. **UI & Live Connection Graph**: No owner yet (critical for hackathon judges).
2. **World Map (`worldmap`)**: No owner yet (critical for hackathon judges).
3. **Privileged Helper**: No owner yet (needed to resolve the 14/38 unmatched connections without running full app as root).
4. **Khmer Translations**: Still marked `KM-TODO` in `netfoxing_i18n.rs`.
5. **Unified Cargo Crate & Windows Execution**: In progress under `T009` (`agent1`).

### Decisions Needed from User
1. **Pitch Alignment**: Should `agent10` update `BRIEF.md` to pitch NeT-foxing as *"local visibility and risk alerts for ordinary people"* instead of *"protector/SOC"*?
2. **Dataset License Verification**: Should `agent10` task Perplexity now to verify licenses for **DB-IP Lite**, **Natural Earth**, and **Spamhaus DROP** (currently a hackathon disqualification risk)?
3. **Hackathon Roadmap**: Finalize the Smart City ("other urban challenges") theme and open-data roadmap.
