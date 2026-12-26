# chhmuonh orchestrator spec (T061 B2, agent2, 2026-11-29)
Source: bb-hub/hub_mem2.py Mem sweep/tick/pump/launch/take/run/process/shut/ask/rpc (read 2026-11-29). Capture already exists in src/memcap.rs. Research: perplexity id 18 (leads only).
## Design
- src/orch.rs: PURE state machine, no I/O, no threads, no sleeping. Time is an f64 in seconds passed in by the caller, so tests use a fake clock.
- The executor (hub.rs, written by Builder, not the coder) runs Actions in worker threads and feeds results back.
## API (orch.rs)
- Constants: RETRY = [60.0, 300.0, 900.0] f64. ASK_TIMEOUT 900.0. OPEN_TIMEOUT 90.0. LAUNCH_GAP 120.0. MAX_LAUNCH 2.
- enum Action: Take(String mode), Run(PathBuf), Launch, Shut, Log(String event, Vec of (String,String)), Fail(PathBuf) = move to failed, Done(PathBuf).
- struct Input: now f64, paused bool, nosum bool, pin_online bool, pending slice of PathBuf, due_mode Option of String, want_empty bool.
- struct Orch: busy bool, jobs HashMap PathBuf to (tries u32, next f64), opened bool, launched f64, nl u32.
- Orch::new(). fn step(&mut self, i: &Input) -> Vec of Action. At most one Take or Run per call, none while busy.
- fn take_finished(&mut self, mode: &str, rc_ok: bool, out: &str) -> Vec of Action. Clears busy. If rc not ok: Log memd_error err="take MODE: " + out cut to 150 chars. Else Log memd_take mode, slices = 0 if out == NONE else line count of out.
- fn job_finished(&mut self, path: &Path, res: Result of unit or String, now: f64) -> Vec of Action. Clears busy. Ok: Done(path), drop job, Log memd_ok file=basename. Err(msg): tries += 1. If tries >= 3: Fail(path), drop job, Log memd_failed file, err (msg cut to 200 chars). Else next = now + RETRY[tries-1], Log memd_retry file, tries, err.
- fn shut_finished(&mut self) clears busy. fn set_opened(&mut self) is called by the executor after a successful open.
## step() rules (port of pump and tick)
1. paused or nosum: return empty.
2. busy: return empty.
3. due_mode is Some(m): busy = true, return Take(m).
4. pin not online: if pending not empty apply launch rule; return. Launch rule: if now - launched < 120 return empty; launched = now; if nl >= 2 return empty; else nl += 1, return Launch plus Log memd_launch agent=agent1.
5. pin online: nl = 0. For each p in pending in order: job = jobs entry p default (0, 0.0). If job.next <= now: busy = true, return Run(p).
6. opened and want_empty and pending empty: opened = false, busy = true, return Shut.
## Tests (cargo test, same file, fake clock only)
- Retry ladder: Run fails 3 times starting at t=0. Next Run not offered before t=60, then not before t=360 (60 + 300). Third failure gives Fail. Assert the exact Action sequence.
- Success path: Run ok gives Done plus memd_ok.
- Busy blocks everything. Paused and nosum return empty.
- Launch gating: first launch ok, second within 120 s empty, after 120 s ok, third never (nl at 2), nl reset when pin comes online.
- Take: due_mode gives Take once. take_finished with NONE logs slices=0. Output of 3 lines logs slices=3.
- Shut only when opened and no pending and want_empty.
## Constraints
std only, ASCII only, no unwrap/expect/panic outside tests, cargo clippy -D warnings clean, complete file, no TODO, nothing beyond this spec. Log field values are Strings. Cut error text by chars, not bytes.
## Executor (Builder, not coder)
mem_add calls Capture.add. The 15 s ticker calls Capture.sweep and Orch.step. Take and Run workers call chhmuonh memd2 verbs (60 s timeout) and the rpc over the hub peer (fwd to pinned agent1, site qwen, 5 s poll, abort if the peer is replaced). Launch: google-chrome with profile-directory Profile 5 and start-minimized; URLs claude.ai plus chat.qwen.ai still to resolve; process_group(0), stdio null.
## Note
Earlier FILE-block attempts (ids 27, 28) never reached disk, cause unknown (angle brackets were one guess). This file was written with printf appends.
## Executor design (agent2, decided 2026-11-29, supersedes the Executor paragraph above)
- New file src/memexec.rs holds one global static MEM: Mutex of Option of MemExec (Capture, Orch, wait map from request id to mpsc Sender, counter n). hub.rs changes are only: PeerSink.mem_add calls memexec::add(name, role, text); PeerSink.mem_back calls memexec::back(payload); ticker_loop calls memexec::tick(now, online names) after state.tick; serve calls memexec::init(send_fn, online_fn, dirs) once.
- Lock order is hub then mem, never the reverse. Workers never hold the mem lock while calling send_fn or sleeping. send_fn(name, text) and online_fn() are Arc dyn closures built in serve that lock the hub briefly.
- tick(now, online): if paused or nosum return; Capture.sweep(now, online); due = Capture.due(now); pending = memcap::pending(runp); build Input; Orch.step returns Actions; execute: Take(m) -> spawn worker running chhmuonh memd2 take m (60 s timeout) then Orch.take_finished and Capture.took(m, out != NONE); Run(p) -> worker process(p) then Orch.job_finished; Launch -> Command google-chrome --profile-directory=Profile 5 --start-minimized https://claude.ai, process_group(0), stdio null (URL parity with hub_mem2.launch, claude.ai only); Shut -> worker rpc close qwen 60 s then shut_finished; Log(ev, fields) -> hubstate log_event; Fail/Done -> memcap::fail / memcap::done.
- process(p) ports Mem.process: build-sum, ask (send with NOTE suffix, rpc timeout 900, on error containing no open tab do one open rpc 90 s then retry once, set_opened), write p.reply, apply-sum up to 2 attempts (FULL on first attempt then compact is skipped and retried), error text FULL still full.
- rpc(kind, site, body, timeout): id mem{secs}-{n}; register Sender in wait map; send_fn(agent1, fwd frame with kind id site body from hub); poll recv_timeout 5 s up to timeout; abort Err agent disconnected if agent1 not in online_fn(); remove the wait entry on exit. back(payload) delivers msg to the Sender by payload id.
- Test plan: unit tests with a fake send_fn and online_fn; difftest vs live Python Mem is limited to log events and file effects on a temp tree, run only on ports 18788/18789 as in difftest61.
