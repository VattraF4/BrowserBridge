# chhmuonh research (Perplexity, 2026-11-27, relay id=3, citations not verified by Builder)
Q1: separate thin bins in one cargo workspace, shared lib crates; multicall only for tightly related hot tools.
Q2: ws hub tokio-tungstenite (axum only if HTTP needed); native messaging chrome_native_messaging 0.3.0 or native_messaging; atomic write tempfile persist or atomicwrites with fsync of file and parent dir; locks fs4 (advisory).
Q3: tokio::process with kill_on_drop(true); tokio-process-tools for graceful stop; portable-pty for ptys; tmux as external command; SIGTERM then SIGKILL.
Q4: difftest vs Python (same argv env cwd input; compare stdout stderr exit and fs effects), golden files via insta or goldenfile, cargo-fuzz plus arbitrary for parsers; normalize only timestamps pids paths ids.
Q5: do not port tkinter popups or one-off scripts (use zenity or kdialog); keep extension JS; port hub, locking, job and session control, summarizer first.
Extra: shared core crates, versioned JSON-lines IPC, bounded queues, auth even on loopback, length-limited messages, pinned Debian 13 compat report gating merges.
