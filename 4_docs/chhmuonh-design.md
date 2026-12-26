# chhmuonh design (Phase 2 draft, agent4, 2026-11-27) - waits for the user yes

## Verified facts (host, checked 2026-11-27)
- rustc, cargo, clippy, rustfmt 1.99.1 via rustup; clang present; tmux 3.5a; 16 cores; crates.io reachable. cargo vendor is a built-in cargo subcommand. mold and sccache absent (not needed).
- Ours: about 75 py files, 9.3k lines, stdlib only except PIL (cloudeye/imgops) and evdev (screen-eye/eyectl). Rust already done: bbpage-rs, bblock-rs (1_projects/b10port), bgrep, cases, write, registry (1_projects/b10tools).
- Hub (hub_auto.py, 186 lines) is asyncio with a hand-written WebSocket (hashlib, hmac, struct) on 127.0.0.1:8788. Any HTTP routes: NOT checked in depth.
- crates.io checked: clap 4.6.10, tokio 1.54.1, tokio-tungstenite 0.30.0, nix 0.32.0, rustix 1.1.6, tempfile 3.27.0, fs4 1.1.0, fd-lock 4.0.4, notify 9.0.0, serde 1.0.229, serde_json 1.0.154, signal-hook 0.4.6, sha2 0.11.2, ashpd 0.14.3, evdev 0.13.2, assert_cmd 2.2.2, insta 1.49.0, trycmd 1.2.1. Perplexity said ashpd 0.13.13 (outdated), the rest matched.

## Architecture (8 lines)
1. One Cargo workspace, one multicall binary chhmuonh (clap subcommands, argv0 dispatch for legacy names). The hub is the subcommand chhmuonh hub, run from a versioned path behind a current symlink so a CLI upgrade never touches the running hub; a hub swap or rollback is a symlink flip plus an explicit systemctl --user restart bb-hub (needs the user yes).
2. Crates: core (output cap, atomic write, flock, redact, paths, JSON envelope), cli, hub, nmhost, keeper, eye (last).
3. Hub: tokio + tokio-tungstenite on 127.0.0.1:8788, same wire protocol, Origin and token check, 200 KB frame cap, 70 s idle drop. No axum (no HTTP surface to justify it), no socket activation (extension reconnects anyway).
4. Jobs and sessions: std threads + process_group(0); jobs use setsid and outlive the caller; kill = killpg SIGTERM, 3 s, SIGKILL (nix). bbsess keeps tmux. Hub children are spawned from one dedicated long-lived spawner thread, because PR_SET_PDEATHSIG fires when the spawning thread exits, not the process; bbjob jobs get no pdeathsig on purpose.
5. Native host: hand-rolled 4-byte native-endian length loop, 1 MB inbound cap, never log to stdout, fail closed on bad frames. Subcommand chhmuonh nmhost; bridge.py stays untouched until the Rust host passes an end-to-end framing test, only then it becomes an execv stub.
6. Files: tempfile persist in the same dir, fsync file and dir; flock non-blocking (rustix), exit 3 when busy; no inotify (nothing needs events).
7. Redaction: one central filter. Exact match of live secrets (session key, ~/.bb-hub-token) plus anchored patterns (key=, token=, bearer). Memory and keeper paths keep the existing bare 32+ hex mask and reject (contract, fail-safe); agent-facing output is not hex-masked.
8. screen-eye last and optional: ashpd and evdev crates exist, current Python works.

## Phase 0 classification (callers checked by grep, 2026-11-27)
- ACTIVE, port: bbjob bbsess board mem setmode scope_gate status summary watch verify hand memnote daily_check; bridge.py (native host, savefile.py folded in); hub_auto.py; keeper = hub_mem2 + memd + memd2 (LIVE: hub_mem2 imports memd and memd2, so these are NOT dead); cloudeye family (shotcmd shotsend shotroute cloudeye store transport prompts); qhand family in 1_projects/qhand. bbpage and bblock already have -rs ports, so only their stubs change.
- DEAD candidates (retire only on the user yes): hub2.py (no callers), chain_handoff.py, chain_handoff_v2.py, hb_patch.py, patch_ext_mem.py, patch_hub_mem.py, mkroster.py, popup patch scripts, agent-popup 2 to 9, netgraph-icon 1 to 4. UNVERIFIED: hub.py and hub_mem.py (a grep hit may be a plain string match, read before judging); Work with claude/bridge/bridge.py is a 231 line copy of the live 241 line browserbridge-mvp one, not diffed.
- PYTHON-STACK, decide list: cloudeye/imgops (PIL; the image crate could replace it), screen-eye/eyectl (evdev crate exists), agent-popup10 (tkinter GUI, keep), ctf helpers and ghidra scripts (Ghidra runs Jython, must stay Python), refox client (separate product, untouched), 1_projects one-offs (convert_trust, difftest).

## Ideas scored 1-5 (round trips / reliability / startup / port risk / upkeep, 5 = best)
- Multicall binary: 3/4/5/4/5 KEEP
- boot subcommand (setmode, brain files, long-term paged, status in ONE capped output; replaces 4+ round trips per chat start): 5/4/5/4/4 KEEP
- bbjob run NAME --wait S --tail N (start, wait and tail in one call): 5/4/5/4/4 KEEP
- cap built in: every tool takes --max-bytes (default 6000) and prints END OF FILE or next offset in the bbpage format, no pipe needed: 4/5/5/5/5 KEEP
- batch FILE (read-only checks in sequence, --- separators, exit code is the max): 4/4/5/4/4 KEEP
- doctor (status, watch, summary, keeper sizes, nosum, pending, failed in 25 lines): 4/5/5/4/4 KEEP
- --json envelope (ok, exit, stdout_ref, next): 2/4/5/4/3 LATER, additive only
- Hub on axum, unix socket, socket activation, inotify, portable-pty instead of tmux, daemonizing one-shot tools: each scores 1 or 2 on round trips and risk, REJECT
- Exit codes: keep 3 = busy; add 4 timeout and 5 permission only as additive codes.

## Unified keeper spec (from memd 315 + memd2 235 + hub_mem2 287 lines, read by def and constant only)
- One crate keeper, three layers kept as modules: store (redact, clean, mode_file, atomic write, archive, lock, parse_json, add_short, add_long, apply), take (take, cut into slices of 90000, pending, done, drop_archive, fail, build_sum, apply_sum), live (the Mem class: capture lines by agent, GRACE 15 s, SAFE 1500000, RETRY 60/300/900 s, ASK_TIMEOUT 900, OPEN_TIMEOUT 90, summarizer pinned to MEMD_AGENT, site qwen, hub-side only).
- Contract kept byte for byte: SHORT_CAP 6000, LONG_CAP 100000 (never lower), ENTRY_CAP 1500 in memd and 2000 in memd2 (two different caps today, keep each at its call site, do not merge), CAPS user 2500 claude 2500 result 500, bare 32+ hex mask, modes ctf builder auditor psychology designer leader, memd/nosum and memd/disable switches, pending/ failed/ held/ folders, usage strings of memd.py and memd2.py (redact, build, apply, build-compact, apply-compact, take, build-sum, apply-sum).
- compact stays skipped by design. The selftests of memd and memd2 become golden tests that run against old and new.
- Port the keeper late and test it on a copy of .runtime/memd and brain/memory under MEMD_BASE and MEMD_RUN, never on the live tree.

## New additive subcommands (old CLI untouched)
- chhmuonh boot N MODE: setmode, load global-rules, tool-registry, persona, active, page long-term, run status, in one capped output with next-offset lines. Saves about 4 rounds per chat start.
- chhmuonh bbjob run NAME --wait S --tail N -- CMD: start, wait and tail in one call.
- --max-bytes N on every tool (default 6000), same END OF FILE and next-offset text as bbpage, so no pipe is needed.
- chhmuonh batch FILE: read-only commands one per line, output joined by --- lines, exit code is the maximum.
- chhmuonh doctor: status, watch, summary, keeper sizes, nosum, pending and failed counts in 25 lines.

## Port order (fewest dependents first; board.py owner per tool after the user yes)
1 core crate, multicall dispatch, stub generator (NAME.py becomes an os.execv stub, NAME.py.bak-rust kept).
2 setmode, mem, board, summary, watch, status, verify, memnote, hand.
3 bbjob, bbsess, scope_gate (safety-critical: extra tests, second review), bbpage and bblock stubs only (Rust ports exist).
4 daily_check.
5 native host bridge.py plus savefile.py (outside ~/Claude, under browserbridge-mvp; compare with the 231 line copy first).
6 keeper.
7 hub_auto (hub swap happens only in Phase 4 with a one-command rollback).
8 cloudeye and qhand families (qhub transport shared).
9 eye (optional, last).

## Gates
- Phase 3 starts only after the user says yes to this file. Per tool: cargo check, clippy -D warnings, golden diff-test against the Python original, then the stub.
- Phase 4 (hub swap, renames) needs a separate yes.

## Review (gemini, 2026-11-27) and resolutions
- ACCEPTED, hub swap: a symlink flip does not restart a running hub and the port 8788 is held by the old one. Swap and rollback are drain, systemctl --user restart bb-hub, health check. Needs the user yes, tested only in Phase 4.
- ACCEPTED, pdeathsig: Linux ties it to the spawning thread. Spawn from one dedicated thread. std process_group(0) is a plain setpgid in the child and is kept (the race claim was wrong).
- ACCEPTED, native host: keep bridge.py intact until the Rust host passes an end-to-end test (4-byte framing, 1 MB cap, stdout silence). Diff the 231 line copy against the live 241 line file first.
- ACCEPTED, max-bytes: the cap shortens printed text only, never a write or a side effect, and JSON envelopes are never cut mid-object (an envelope that is too big gets stdout_ref and next).
- ACCEPTED, batch: prints one line id and exit per command; overall exit is the first non-zero code in order, so 3 busy stays 3; flag --fail-fast stops at the first failure.
- PARTLY: WebSocket limits stay as today (200 KB frame cap, 70 s idle drop, hub pinger). A 90000 byte slice plus its envelope fits; a test sends a 190 KB frame and a 201 KB frame. Keeper timers (ASK_TIMEOUT 900, RETRY) stay separate from socket liveness as they are now.
- REJECTED, order: bbpage-rs and bblock-rs exist and pass 23 diff cases, so only their stubs change. boot and bbjob reuse that code through the core crate.

