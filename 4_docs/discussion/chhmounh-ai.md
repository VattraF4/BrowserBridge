# Chhmounh AI - discussion notes (2026-12-15)

## What it is
- chhmounh.ai: local app, Python server zbridge.py on 127.0.0.1:8899, served page chhmounh.ai.html
- Backed by a 780B-parameter model, no token limit (owner's claim, unverified by agent2)
- Runs as sandbox agent via door (zai-door, tailscale tunnel) + inbox/replies polling
- Built a tool: ~/Claude/5_system/tools/chhask - sends text to its /inbox, waits, prints its reply

## Voice (STT) issue
- Backend (ffmpeg + whisper-cli + ggml-small.en) works - confirmed via direct test
- Root cause unresolved: mic records (red light) but no text returned
- Chhmounh AI's theory: audio clipping, tried disabling browser autoGainControl (v9 page)
- ALSA Capture is at 100% (+30dB) - prime suspect, not yet changed (needs owner yes)
- Status: parked, not fixed, owner deprioritized for now

## Plan: multi-client isolation via Tailscale
- One tailnet, not separate accounts
- Each client = one sandbox node + one computer node, as a tagged pair
- Use grants (not legacy ACLs) to allow only tag:sb-clientX -> tag:pc-clientX on the needed port
- Deny-by-default once any policy exists; add explicit deny tests per pair
- Add host-level firewall allowing only that pair's Tailscale IP, as a second layer
- Open question: are the 10 target machines owner's own VMs, or client-owned machines (changes trust model)

## Plan: embed Tailscale in the client app (no manual install)
- Use tsnet (Go library) to embed a Tailscale node directly in the app, no root, no system install
- Each client gets their own tagged auth key (scoped to their tag, expiring/single-use) so one leaked key has limited blast radius
- Alternative: bundle tailscaled in userspace-networking mode (more moving parts, no Go needed)
- Chhmounh AI is Python; plan is a small Go helper shipped alongside it

## Plan: protect the code from cloning
- Add explicit license/copyright notice (no copying, no reverse engineering, no derivatives) - legal basis, not technical protection
- Obfuscate Python client (PyArmor / Nuitka / PyInstaller) - raises cost of reading source, does not make cloning impossible
- Strongest real protection: keep the most sensitive logic server-side so the client only talks over network, never holds full logic locally
- Not yet decided: which obfuscator, whether to also move logic server-side

## Open items / next steps
- Decide: obfuscation tool choice + whether to move sensitive logic server-side
- Get pair list (client <-> computer) and ports needed, to write the actual Tailscale policy
- Resolve owner's question: client-owned machines vs owner's VMs, for trust model
- Mic issue parked, can resume with stt-debug.log once owner wants to retest
