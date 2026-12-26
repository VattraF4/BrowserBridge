# Chhmounh_V1 (current) vs BrowserBridge v1.6 (old) — speed & tidiness

Date: 2026-12-13. Source: Claude.zip as uploaded (both trees inside).
Tags: [c] = checked this session (command output seen); [r] = from research / docs
shipped in the zip; [g] = guess.

## Verdict

Against the old tree's Rust era, the rebuild is speed-parity by design (same
byte-level frame contract, every benchmark within noise), lighter on hub
memory, far higher capacity, and categorically tidier. Against the old
Python era, it is ~32x/140x faster (echo 161.2 ms -> 5.4 ms; startup
74.7 ms -> 1.1 ms) — but that jump belongs to the v1.5 Rust rewrite, not to
this rebuild [r, PERF.md]. The rebuild's real wins are structural:
everything below was re-verified in a clean sandbox this session [c].

## Method (what was actually run)

Unzipped in an isolated sandbox; installed rustc 1.100.1 end to end;
`cargo test --workspace` (98/98 pass, 17 suites) [c]; `cargo build --release`
(2m03s on 2 cores, 0 errors, ~22 warnings) [c]; `node --test` (71/71) [c];
`node --check` on every extension JS (clean) [c]; selftests on all four
binaries that claim one (pass) [c]; `benchmarks/bench2.py` twice (prebuilt
`bin/` and fresh build) [c]; booted `chh-hub` live to sample idle CPU and
binding [c].

## Speed

| metric | Python era [r] | v1.5 base [r] | v1.6 [r] | V1 Dec-11 [r] | V1 this session [c] |
|---|---|---|---|---|---|
| startup->pong | 74.7 ms | 1.11 ms | 1.13 ms | 1.11 ms | 1.114 ms |
| full `echo` run | 161.2 ms | 5.48 ms | 5.45 ms | 5.45 ms | 5.40-5.41 ms |
| ping64 round trip | - | 1.08 ms | 1.09 ms | 1.08 ms | 1.08 ms |
| save 1 MB / 10 MB | - | 2.30 / 12.2 ms | 2.24 / 12.6 ms | 2.27 / 13.2 ms | 2.24-2.30 / 12.5-12.6 ms |
| hub login | - | 50.1 ms | 50.1 ms | 50.1 ms | 50.08 ms |
| hub route | - | 32.3k/s | 29.6k/s | 30.4k/s | 29.3-30.6k/s |
| hub max RSS | - | 2,252 KB | 2,060 KB | 1,772 KB | 1,888-2,036 KB |
| hub idle CPU | - | ~0 | ~0 | 0 | 0 ticks / 6 s, live [c] |

Honest reading:
1. The Dec-11 captured numbers reproduce across two fresh runs — the shipped
   report is honest, not flattery [c].
2. V1 gains over v1.6: hub RSS, plus fast paths that did not exist: psmux
   `echo` bring-up 0.31 s, chat round trip ~0.2 s, in-process image convert
   12.1 ms (old pipeline paid >=11.5 ms just to start python3), AI taps =
   one HTTPS request instead of the qhub 600 s tab path [r].
3. One metric slightly regressed: host peak RSS ~67-68 MB (v1.5/v1.6) ->
   83-85 MB (V1), consistent across runs; likely the new in-process buffers
   [numbers c, cause g].

## Tidiness

| | old `5_system/` [c] | new Chhmounh_V1 [c] |
|---|---|---|
| layout | flat 70-entry `tools/`: 40 Python files (4,937 LOC) + 10 ELF binaries + ~17 shell wrappers + 6 subdirs, mixed | Cargo workspace, 6 crates, 62 `.rs` files (16,687 LOC); extension 28 files in 4 dirs (2,507 LOC) |
| backup cruft | 26 `.bak/.old` files (11 hand-patch backups + 15 inside committed Ghidra DBs); `.bak` rollback was institutionalized in the manual | 0 |
| dead artifacts | 22 `.pyc` incl. 5 hub generations alive only as bytecode (hub, hub2, hub_auto, hub_mem, hub_mem2 — sources deleted); 1.8 MB `target/` build output committed | 0; runtime data moved out of tree (`~/.chhmounh`) |
| code vs runtime | live hub ran INSIDE the tree: hub.log 102 KB, messages.log + 1 MB rotation (17,201 lines), memd/, stale hub-test.pid/out | `bin/` prebuilts separated from source |
| tests | none in tree | 98 Rust + 71 node + binary selftests, all green [c] |
| docs | one manual (2026-11-19, stale) + EXTENSION_README.txt pointing at a folder that does not exist | 13 docs: RESEARCH with sources, CONTRACT frozen decisions, per-subsystem DESIGN, PERF with raw JSON, PORTS, UPDATER, THREAT |
| deps | bundled python3, tmux, ffmpeg, per-tool hand deps | hub = serde only (hand-rolled WebSocket + SHA-1); psmux ~pure std; eye zero-dep [c] |
| stranger test | local lore required to run anything | builds, tests and passes in a clean sandbox, first try [c] |

## Findings / fix next

1. Cut-over not done [c] — old `5_system/bb-hub` was still the production
   hub at zip time (messages.log/status.json fresh to Dec 13 02:39, agent1
   online) while a tested `chh-hub` sits ready in `bin/`.
2. Manifest still in the 4-site era [c] — claude/chatgpt/gemini/lmarena
   only; the 10-site relay mission is not in this build, and the lmarena.ai
   entry likely never injects after the arena.ai rename [r, brief research].
   CONTRACT D9 ("exactly 3 hosts, 2 permissions") also drifted vs the
   manifest (4 hosts, `tabs` added).
3. No version control [c] — no `.git` in the new tree. The `.bak` habit is
   gone but nothing locks it in; `git init` + root `.gitignore` would.
4. Minor drift [c] — README says 96 tests, 98 pass; DESIGN-PSMUX.md says
   "pure std" but the crate carries serde/serde_json; ~22 compiler warnings
   in the fresh build; `.bf.b64` blob still at the new root; `1_projects/`
   empty in this snapshot.
5. Python still in the old tree [c]: 40 files / 4,937 LOC (ctf/ghidra/popup
   helpers left alone by decision; cloudeye already ported per PORTS.md;
   the rest superseded).

## Not verified

Blocked by this sandbox: live relay round trips (the real hub is on the
user's 127.0.0.1:8788; no session key used or requested). Blocked by this
zip: re-running the actual v1.5/v1.6 binaries (not included) — old-era
numbers come from the shipped bench JSONs captured 2026-12-04 with the same
harness on the same machine class [r]; Python-era numbers are quoted from
PERF.md's bench_report.json [r].
