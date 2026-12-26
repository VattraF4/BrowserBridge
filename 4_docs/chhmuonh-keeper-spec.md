# chhmuonh keeper spec (T060, agent8, 2026-11-28) DRAFT from read-only inventory
Sources: tools/memd.py 315, tools/memd2.py 235, bb-hub/hub_mem2.py 287 lines. hub_auto.py imports hub_mem2 as hub_mem (line 4, falls back to None). hub_mem.py (316) is superseded: DEAD.
## Split
A STORE = memd and memd2 CLIs. The hub already calls memd2 as a subprocess (take MODE | build-sum MODE FILE | apply-sum MODE REPLY | build-compact | apply-compact | --selftest; memd also has redact). Port as chhmuonh subcommands with identical stdout, exit codes and files. The hub needs no change: its M2 path becomes a python stub that execs chhmuonh.
B ORCHESTRATOR = class Mem in hub_mem2 (capture, GRACE sweep, SAFE take, retry 60/300/900, pinned agent, rpc to Qwen). Port inside T061 with the hub, not before.
## Contracts to keep
- modes: ctf builder auditor psychology designer leader. mode_file refuses symlinks and a missing folder.
- short line: [agentN HH:MM] ROLE: text. Caps user 2500, claude 2500, result 500, then suffix [cut].
- take: needs 1500+ chars. Renames short-term.md to archive/short-TS.md, creates an empty short-term.md, cuts 90000-char slices at line boundaries into .runtime/memd/pending/MODE__TS.sNNNN.
- done removes slice and .reply. drop_archive deletes the archive only if no pending or failed slice shares the MODE__TS prefix. fail moves slice and .reply to failed/.
- apply-sum: JSON key long_add, clean cap 2000, dedupe by lowercase line, FULL above 200000 bytes, COMPACT hint above 100000. LONG_CAP 100000 is never lowered.
- writes: temp file in the same dir, chmod 664, replace. Backup copy to .runtime/memd/backup/TAG.bak. One flock on .runtime/memd/memd.lock.
- parse_json: map nbsp, thin and narrow spaces to space, drop zero-width and BOM, take first open brace to last close brace, strict off.
- redact: token file value, key=, bare 32+ hex, token/password/passwd/secret, bearer. clean() refuses 32+ hex or key=.
## Findings (LOG = read on disk, GUESS = inferred)
- LOG: hub_mem2 ask() and shut() still say gemini in errors and the event memd_gemini_closed, but the summarizer is Qwen. Keep the event name in the port so grep memd_ stays valid.
- LOG: compact() returns right after memd_compact_skipped, the code below never runs. Port it as an explicit skip and keep the build-compact and apply-compact verbs for compatibility.
- LOG: launch() starts Chrome Profile 5 with https://claude.ai only. active.md says claude.ai plus chat.qwen.ai. Not checked, resolve in T061.
- GUESS: memd.py build, apply, add_short and SHORT_CAP 6000 belong to the old Gemini flow and the hub no longer calls them. Grep the callers before porting or retiring them.
- DECISION: keep bare 32+ hex masking inside the keeper (memory text and the clean() refusal) for byte parity. Context-anchored masking applies to bridge output (T063), not here.
## Plan
1 Grep callers of memd.py and memd2.py verbs (hub, tools, patch and test scripts).
2 Read memd2 lines 1-39 (DESC, SUM_PROMPT) plus both main and selftest, copy prompt text byte for byte.
3 Rust module keeper.rs: memd2 verbs plus redact, with MEMD_BASE and MEMD_RUN overrides.
4 Diff-test on a temp tree: take, build-sum, apply-sum, done, drop_archive, fail, FULL and COMPACT paths, symlink refusal, parse_json fuzz against python.
5 Stubs memd.py and memd2.py exec chhmuonh after NAME.py.bak-rust copies. Hub needs no change.
6 The Mem orchestrator waits for T061.
- CORRECTION (LOG, id 12-18): hub_mem2 imports memd and memd2 as modules (active_mode, append_raw, pending, fail, done, slice_mode, redact, mode_file, MODES) and also runs memd2.py as a subprocess. A full exec stub would break the import. DECISION: keep memd.py and memd2.py as modules, back up as NAME.py.bak-rust, patch only the main guard to execv chhmuonh. Full stubs wait for T061.
