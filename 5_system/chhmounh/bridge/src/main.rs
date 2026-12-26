//! Chhmounh_V1 Native Messaging host — Rust port of bridge.py, made
//! cross-platform: tmux / psmux / plain execution backends, Windows-ready
//! paths, plus GitHub updater frames (`update-check` / `update-run`) that
//! power the extension's update button.
//!
//! A local-only bridge to one persistent tmux shell. Chrome talks through
//! stdin/stdout Native Messaging frames; no network listener is opened. The
//! extension sends {type:'run'|'ping'|'save'|'stop', ...} frames; results use
//! the JSON shape consumed by background/router.js.
//!
//! This host intentionally does not supply passwords or confirmation responses.
//! It only reports detected prompts and eventually returns needs-user/timeout.
//!
//! CLI: (no args) host loop | --selftest (savefile + mux checks) | --version.

mod bridge;
mod hubinfo;
mod mux;
mod platform;
mod protocol;
mod psbridge;
mod redact;
mod savefile;
mod update;
mod util;

use protocol::{parse_payload, read_frame, FrameError, FrameWriter};
use serde_json::{json, Value};
use std::io::{BufReader, Write};
use std::process::exit;
use std::sync::mpsc;
use std::sync::{Arc, Mutex};

const VERSION: &str = env!("CARGO_PKG_VERSION");

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(|s| s.as_str()) {
        Some("--version") | Some("-V") => {
            println!("chhmounh-host {}", VERSION);
        }
        Some("--selftest") => {
            exit(savefile::selftest());
        }
        Some("--bench-redact") => {
            // v1.6 microbenchmark: single-pass vs three-pass redaction on a
            // 588 KB secret corpus (the end-to-end bench is spawn-dominated
            // and cannot resolve this path).
            let lines: Vec<String> = (0..20000)
                .map(|i| format!("line{} password=secret{} token=tok{} authorization: Bearer b{}", i, i, i, i))
                .collect();
            let corpus = lines.join("\n");
            let iterations: usize = args.get(2).and_then(|n| n.parse().ok()).unwrap_or(50);
            let oracle = savefile::selftest_oracle_redact(&corpus);
            assert_eq!(oracle, redact::redact(&corpus), "single-pass diverged from oracle");
            let t = std::time::Instant::now();
            for _ in 0..iterations { let _ = redact::redact(&corpus); }
            let single = t.elapsed().as_secs_f64() / iterations as f64 * 1000.0;
            let t = std::time::Instant::now();
            for _ in 0..iterations { let _ = savefile::selftest_oracle_redact(&corpus); }
            let three = t.elapsed().as_secs_f64() / iterations as f64 * 1000.0;
            println!("redact {}KB x{}: single-pass {:.2} ms/iter, three-pass {:.2} ms/iter, speedup {:.2}x",
                corpus.len() / 1024, iterations, single, three, three / single);
        }
        Some("--help") | Some("-h") => {
            println!("chhmounh-host {} — Chhmounh_V1 Native Messaging host", VERSION);
            println!("Usage: chhmounh-host [--selftest|--version]");
            println!("With no arguments it serves the framed JSON host loop on stdio.");
        }
        _ => host_loop(),
    }
}

fn emit_error(writer: &Mutex<FrameWriter<impl Write>>, id: Value, error: &str) {
    let frame = json!({"type": "error", "id": id, "error": error});
    let _ = writer.lock().unwrap().write(&frame);
}

/// The active execution engine. The ps engine is the v1
/// (browserbridge-mvp) PowerShell model, ported 1:1 from bridge.py — the
/// backend that is proven to work on real Windows machines. The mux engine
/// is the v2 tmux/psmux/plain model (Linux/macOS).
enum Engine {
    Mux(Arc<bridge::TmuxBridge>),
    Ps(Arc<psbridge::PsBridge>),
}

impl Engine {
    fn label(&self) -> String {
        match self {
            Engine::Mux(b) => format!("mux:{}", b.mux.backend.label()),
            Engine::Ps(_) => "ps:powershell".to_string(),
        }
    }

    fn run(&self, message: &Value, emit: &dyn Fn(Value)) -> Result<Value, String> {
        match self {
            Engine::Mux(b) => b.run(message, emit),
            Engine::Ps(b) => psbridge::run_ps(b, message, emit),
        }
    }

    fn interrupt(&self) {
        match self {
            Engine::Mux(b) => b.interrupt(),
            Engine::Ps(b) => b.interrupt(),
        }
    }
}

fn host_loop() {
    // v1.2: pick the engine. CHH_BRIDGE (or legacy BB_BRIDGE) = ps|mux
    // forces one; otherwise ps on Windows, mux elsewhere. The ps engine is
    // the v1 execution model: one persistent piped PowerShell fed over
    // stdin, no terminal, no prompts, no marker echo corruption.
    let forced = std::env::var("CHH_BRIDGE")
        .or_else(|_| std::env::var("BB_BRIDGE"))
        .unwrap_or_default()
        .trim()
        .to_lowercase();
    let use_ps = if forced == "ps" {
        true
    } else if forced == "mux" {
        false
    } else if forced.is_empty() {
        cfg!(windows)
    } else {
        eprintln!(
            "chhmounh-host {}: unknown CHH_BRIDGE {:?} (expected ps or mux); using default",
            VERSION, forced
        );
        cfg!(windows)
    };
    let engine = if use_ps {
        Engine::Ps(Arc::new(psbridge::PsBridge::new()))
    } else {
        match bridge::TmuxBridge::new() {
            Ok(b) => Engine::Mux(Arc::new(b)),
            Err(e) => {
                eprintln!("RuntimeError: {}", e);
                exit(1);
            }
        }
    };
    let engine = Arc::new(engine);
    eprintln!("chhmounh-host {} starting (backend: {})", VERSION, engine.label());
    let (inbox_tx, inbox_rx) = mpsc::channel::<Value>();
    let writer = Arc::new(Mutex::new(FrameWriter::new(std::io::stdout())));

    // Reader thread: parse frames, answer ping/save/stop inline, queue runs.
    {
        let inbox_tx = inbox_tx.clone();
        let writer = writer.clone();
        let engine = engine.clone();
        std::thread::spawn(move || {
            let stdin = std::io::stdin();
            let mut reader = BufReader::new(stdin.lock());
            loop {
                let payload = match read_frame(&mut reader) {
                    Ok(Some(p)) => p,
                    Ok(None) => {
                        // EOF: tell the worker to exit.
                        let _ = inbox_tx.send(Value::Null);
                        return;
                    }
                    Err(FrameError::Oversized) => {
                        emit_error(&writer, Value::Null, "invalid message: oversized native-messaging frame");
                        continue;
                    }
                    Err(FrameError::Truncated) => {
                        // Python returns None on a short payload: treat as EOF.
                        let _ = inbox_tx.send(Value::Null);
                        return;
                    }
                    Err(FrameError::Invalid(e)) => {
                        emit_error(&writer, Value::Null, &format!("invalid message: {}", e));
                        continue;
                    }
                };
                let message = match parse_payload(&payload) {
                    Ok(Value::Object(m)) => Value::Object(m),
                    Ok(other) => {
                        // Python: `if not isinstance(message, dict): continue`
                        let _ = other;
                        continue;
                    }
                    Err(FrameError::Invalid(e)) => {
                        emit_error(&writer, Value::Null, &format!("invalid message: {}", e));
                        continue;
                    }
                    Err(_) => continue,
                };
                match message.get("type").and_then(|t| t.as_str()) {
                    Some("ping") => {
                        let id = message.get("id").cloned().unwrap_or(Value::Null);
                        let _ = writer.lock().unwrap().write(&json!({"type": "pong", "id": id}));
                    }
                    Some("hello") => {
                        // v1.1: zero-config hub discovery. The extension asks
                        // once at startup (and when its popup opens); we answer
                        // with the token/port the installer wrote plus a
                        // live agents/mesh/traffic snapshot. No more pasting
                        // ~/.chhmounh/token into the popup.
                        let reply = hubinfo::handle_hello(&message);
                        let _ = writer.lock().unwrap().write(&reply);
                    }
                    Some("save") => {
                        let reply = savefile::handle(
                            &message,
                            &savefile::default_root(),
                            &savefile::default_log(),
                        );
                        let _ = writer.lock().unwrap().write(&reply);
                    }
                    Some("snap") => {
                        // v1.6: image frames. Content is base64 (or a data: URL);
                        // the savefile security model applies to the decoded bytes.
                        let reply = savefile::handle_image(
                            &message,
                            &savefile::default_root(),
                            &savefile::default_log(),
                        );
                        let _ = writer.lock().unwrap().write(&reply);
                    }
                    Some("stop") => {
                        engine.interrupt();
                        let id = message.get("id").cloned().unwrap_or(Value::Null);
                        let _ = writer.lock().unwrap().write(&json!({"type": "stopped", "id": id}));
                    }
                    Some("update-check") => {
                        // v1.0: powers the extension popup's "Check for
                        // updates" button. Runs `chh update --check --json`
                        // (bounded) and forwards the report.
                        let reply = update::handle_update(&message, false);
                        let _ = writer.lock().unwrap().write(&reply);
                    }
                    Some("update-run") => {
                        // Applying an update is an explicit user action from
                        // the popup button; the host only runs the updater.
                        let reply = update::handle_update(&message, true);
                        let _ = writer.lock().unwrap().write(&reply);
                    }
                    _ => {
                        if inbox_tx.send(message).is_err() {
                            return;
                        }
                    }
                }
            }
        });
    }

    // Worker loop: one native run at a time, in arrival order.
    let emit = |frame: Value| {
        let _ = writer.lock().unwrap().write(&frame);
    };
    for message in inbox_rx {
        if message.is_null() {
            return;
        }
        if message.get("type").and_then(|t| t.as_str()) != Some("run") {
            let id = message.get("id").cloned().unwrap_or(Value::Null);
            emit_error(&writer, id, "unsupported message type");
            continue;
        }
        let result = engine.run(&message, &emit);
        match result {
            Ok(frame) => emit(frame),
            Err(error) => {
                emit(json!({
                    "type": "result",
                    "id": message.get("id").cloned().unwrap_or(Value::Null),
                    "status": "error",
                    "exit": Value::Null,
                    "cwd": Value::Null,
                    "output": format!("bridge error: {}", error),
                    "truncated": false,
                    "log": "",
                    "duration": 0,
                }));
            }
        }
    }
}
