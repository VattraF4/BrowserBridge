# chhmuonh hub spec (T061, agent8, 2026-11-28) from hub_auto.py 186 lines, read in full
## Process
- Listens 127.0.0.1 only, port env BB_HUB_PORT default 8788. Dir env BB_HUB_DIR default ~/Claude/5_system/bb-hub (status.json, overrides.json, messages.log). Token = first line of HOME/.bb-hub-token, read at start, never logged.
- Debug lines on stdout (journal): 1 NAME on connect, 2 LEN after first frame, 3 on origin reject, 4 NAME on disconnect.
## Handshake
- Read HTTP request up to CRLF CRLF within 10 s. Header Origin must start with chrome-extension:// and Sec-WebSocket-Key must exist, else print 3, log ws_reject, close. Reply 101 with Sec-WebSocket-Accept = base64(sha1(key + 258EAFA5-E914-47DA-95CA-C5AB0DC85B11)).
- First frame within 10 s is JSON with name and token. name must be alphanumeric and at most 20 chars, token compared in constant time. Failure: log auth_fail, send text frame {"t":"error","reason":"auth"}, close. QUIRK: non-dict JSON or non-ASCII token raises in python and closes silently with no auth_fail log.
- A second connection with the same name closes the old peer and replaces it.
## Frames
- Client frames: mask bit honoured, payload cap 200000 bytes (larger drops the connection), opcode 8 close, 9 ping answered with pong echo (opcode 10), 1 text handled, others ignored. QUIRK: FIN bit and continuation frames are ignored, so fragments are not reassembled. Server frames are unmasked text (opcode 1) with 2, 4 or 10 byte headers.
- Per peer outbound queue of 200 objects, write plus drain timeout 10 s, a full queue makes put fail. Read idle timeout 70 s drops the peer.
## On connect
- last_seen set, log connect, save status.json, send {"t":"ready","peers":[sorted names]}, then deliver mailbox items younger than 60 s.
## Messages from a peer (JSON text frames)
- status: state cut to 12 chars, note cut to 200. Updates last_seen and det_seen, logs status only when state changed, runs chain_handoff, saves.
- peers: replies {"t":"peers","peers":[...]}.
- mem: calls Mem.add(name, role, text).
- fwd with to=hub: calls Mem.on_back(payload), no ack. Other fwd: target online and queue ok gives ack delivered to sender, queue full gives busy, target known (SEEN) but offline gives mailbox plus ack queued (max 50 items per target, TTL 60 s, full gives busy), unknown target gives nopeer. Always log fwd with from, to, id, payload bytes (json compact) and result. Delivered object: {"t":"fwd","from":NAME,"payload":P}.
## Timers (every 15 s)
- ping to all peers, expire mailbox items, set last_seen for all connected, save, then Mem.tick.
## Files
- status.json: per name online, last_seen, state (overrides.json value wins, default ok), note, det_seen; written via tmp file plus rename, indent 1. messages.log: one JSON object per line with ts UTC and ev, rotated to .1 above 1048576 bytes.
## chain_handoff
- Only for state warn or limit, once per state change (state ok clears it). Target = lowest agent number above the sender that is connected and not in state limit. Cooldown 300 s per (name,state). Sends a fwd with kind send, site claude, id h-TIME-N, from hub, body text warn or limit. Logs handoff with result delivered, busy, no_target or cooldown.
## Port plan
- Subcommand chhmuonh hub, std threads only (reader thread plus writer thread per peer, bounded channel), own sha1 and base64 tested with the RFC 6455 vector (dGhlIHNhbXBsZSBub25jZQ== gives s3pPLMBiTxaQ9kYGzzhZRbK+xOo=). Reason: protocol subset is tiny, no new crates, no tokio build cost. Decision made by agent8, revisit only if a test shows trouble.
- Part A core hub (everything above, Mem hooks as a trait with a no-op default). Part B Mem orchestrator (capture add, sweep, take via memd2 verbs, retry 60 300 900, rpc to the pinned agent, launch) from 4_docs/chhmuonh-keeper-spec.md.
- Test: run python hub and rust hub on two ports with HOME and BB_HUB_DIR in temp dirs, drive both with one scripted websocket client, compare frames, status.json and messages.log (ts normalized). Install only in Phase 4.
