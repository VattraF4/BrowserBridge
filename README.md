# ~/Claude — entry map (v2, 2026-12-18)

Canonical rule: **one source of truth per component.** The live platform is
`5_system/chhmounh/` (code, docs/, bin/). New work goes ONLY to canonical
locations. Legacy is archived by move (never deleted) with a manifest.

## Tree
- `1_projects/` live apps (mousectl, qhand, tokpanel, video-editing, wifimon, youtube-downloader, chhmounh.ai, ...)
- `2_security/` scope-gated pentest work (scope.txt is law; never edit it)
- `3_agents/` LIVE memory: agent1..20, global-memory, specialists, tasks
- `4_docs/` canonical user docs + guides (platform API docs live in 5_system/chhmounh/docs/)
- `5_system/chhmounh/` THE platform: chh/chh-hub/chhmounh-host/psmux/eye, extension, docs, tests
- `archive/<date>/` legacy, moved with MANIFEST.tsv; restore = verify sha256, move back
- `.runtime/` live scratch (auto-pruned; never store anything important here)
- `bin/` symlink → 5_system/chhmounh/bin (do not move anything inside chhmounh/)

## Naming policy
Canonical spelling is `chhmounh`. Anything spelled `chhmuonh` is legacy → archive
(stub left behind; never renamed in place — hardcoded paths break).

## Memory
Home = 3_agents/ (per-agent short-term/long-term/handoffs + global-memory).
Reset procedure: `mem.py reset` (snapshots first, always). Hub memd captures
auto-summarized into the owning agent's files. brain/ is retired → archive.

## Ops chain (2026-12-18)
wake_guard_v2.py (this dir) = 5-min/9h watchdog, armed via ts-state/wake_state.json;
autostart: wake-watch.desktop; log: wake.log. Platform sweeps re-enter the z.ai
agent turn; baton + resume chain makes cuts cost nothing.
