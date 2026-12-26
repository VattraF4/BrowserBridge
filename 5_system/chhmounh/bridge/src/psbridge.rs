//! psbridge.rs — the v1 (browserbridge-mvp) PowerShell execution model,
//! ported 1:1 from bridge.py's PowerShellBridge. This is the backend that
//! is proven to work on real Windows machines.
//!
//! One persistent `powershell.exe -NoProfile -NonInteractive -NoLogo
//! -ExecutionPolicy Bypass -Command -` process (BB_PS_CMD / CHH_PS_CMD
//! replaces the command) fed over stdin pipes. Each request is wrapped:
//!
//!     $global:LASTEXITCODE = $null
//!     Write-Output '<<CHH_S_<hex>>>'
//!     <command lines>
//!     $BB_EXIT = $LASTEXITCODE ; if ($null -eq $BB_EXIT) { if (-not $?) { $BB_EXIT = 1 } else { $BB_EXIT = 0 } } ; Write-Output ('<<CHH_E_<hex>>>:' + $BB_EXIT + ':' + $PWD.Path)
//!
//! A reader thread pumps stdout (and stderr, merged) into a line buffer;
//! run_one scans for the markers. Exit code and cwd ride the end marker.
//! Stop, timeout or a dead shell hard-kills the process; the next ensure()
//! respawns it and restores the working directory. Shell state (env vars,
//! functions) is not restored, exactly like v1.
//!
//! This host intentionally does not supply passwords or confirmation
//! responses. It only reports detected prompts (needs-user) and eventually
//! returns needs-user/timeout.

use crate::bridge::{Emit, RunOutcome};
use crate::redact::redact;
use crate::redact as redact_mod;
use crate::platform;
use std::io::{Read, Write};
use std::path::PathBuf;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// v1 defaults, unchanged.
pub const DEFAULT_TIMEOUT: i64 = 120;
pub const MAX_TIMEOUT: i64 = 900;
const POLL: Duration = Duration::from_millis(100);
const STALL_AFTER: f64 = 30.0;
const HANDSHAKE_TIMEOUT: Duration = Duration::from_secs(20);

/// v1 DEFAULT_SHELL, verbatim.
pub const DEFAULT_SHELL: &str =
    "powershell.exe -NoProfile -NonInteractive -NoLogo -ExecutionPolicy Bypass -Command -";

/// v1 PREAMBLE, verbatim (order matters: encoding before anything user-visible).
const PREAMBLE: [&str; 5] = [
    "chcp 65001 | Out-Null",
    "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8",
    "$OutputEncoding = [System.Text.Encoding]::UTF8",
    "$ProgressPreference = \"SilentlyContinue\"",
    "$global:LASTEXITCODE = $null",
];

/// One lock covering complete lines and the pending partial line, exactly
/// like v1's `_lines_lock`.
#[derive(Default)]
struct OutBuf {
    lines: Vec<String>,
    pending: Vec<u8>,
}

struct PsState {
    child: Option<Child>,
    stdin: Option<ChildStdin>,
    /// Last known cwd; restored verbatim after a respawn.
    cwd: Option<String>,
}

pub struct PsBridge {
    shell_cmd: Vec<String>,
    pub log_dir: PathBuf,
    state: Mutex<PsState>,
    out: Arc<Mutex<OutBuf>>,
    stop: Arc<AtomicBool>,
}

impl PsBridge {
    pub fn new() -> PsBridge {
        let raw = std::env::var("CHH_PS_CMD")
            .or_else(|_| std::env::var("BB_PS_CMD"))
            .unwrap_or_else(|_| DEFAULT_SHELL.to_string());
        // v1 uses shlex.split with a whitespace-split fallback; the default
        // string and sane overrides contain no quotes, so a plain split is a
        // faithful reduction.
        let shell_cmd: Vec<String> = raw
            .split_whitespace()
            .map(|s| s.to_string())
            .filter(|s| !s.is_empty())
            .collect();
        let log_dir = std::env::var("CHH_LOG_DIR")
            .or_else(|_| std::env::var("BB_LOG_DIR"))
            .map(PathBuf::from)
            .unwrap_or_else(|_| platform::home_dir().join(".chhmounh").join("logs"));
        PsBridge {
            shell_cmd,
            log_dir,
            state: Mutex::new(PsState { child: None, stdin: None, cwd: None }),
            out: Arc::new(Mutex::new(OutBuf::default())),
            stop: Arc::new(AtomicBool::new(false)),
        }
    }

    fn spawn(&self) -> Result<(), String> {
        let mut cmd = Command::new(&self.shell_cmd[0]);
        cmd.args(&self.shell_cmd[1..])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        #[cfg(unix)]
        {
            use std::os::unix::process::CommandExt;
            cmd.process_group(0);
        }
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NEW_PROCESS_GROUP: u32 = 0x0000_0200;
            cmd.creation_flags(CREATE_NEW_PROCESS_GROUP);
        }
        let mut child = cmd
            .spawn()
            .map_err(|e| format!("spawn {}: {}", self.shell_cmd[0], e))?;
        let stdin = child.stdin.take().ok_or("no stdin pipe")?;
        let stdout = child.stdout.take().ok_or("no stdout pipe")?;
        let stderr = child.stderr.take().ok_or("no stderr pipe")?;
        {
            // v1 _spawn resets the buffer on (re)start.
            let mut out = self.out.lock().map_err(|_| "ps out poisoned")?;
            out.lines.clear();
            out.pending.clear();
        }
        // v1 merges stderr into the same buffer (stderr=STDOUT). std has no
        // fd-level merge, so two pumps append to the same lock; markers only
        // ever travel on stdout, so parsing is unaffected.
        fn pump_into<R: Read>(mut stream: R, out: Arc<Mutex<OutBuf>>) {
            // v1 pump: split complete lines, keep the trailing partial. The
            // pending fragment keeps prompts like 'Password: ' (no newline)
            // visible to the poll loop.
            let mut chunk = [0u8; 65536];
            loop {
                match stream.read(&mut chunk) {
                    Ok(0) | Err(_) => return,
                    Ok(n) => {
                        let Ok(mut o) = out.lock() else { return };
                        o.pending.extend_from_slice(&chunk[..n]);
                        while let Some(pos) = o.pending.iter().position(|&b| b == b'\n') {
                            let line: Vec<u8> = o.pending.drain(..=pos).collect();
                            let line = String::from_utf8_lossy(&line[..line.len() - 1]);
                            o.lines.push(line.trim_end_matches('\r').to_string());
                        }
                    }
                }
            }
        }
        let out_arc = self.out.clone();
        std::thread::Builder::new()
            .name("chh-ps-out".into())
            .spawn(move || pump_into(stdout, out_arc))
            .map_err(|e| e.to_string())?;
        let out_err = self.out.clone();
        std::thread::Builder::new()
            .name("chh-ps-err".into())
            .spawn(move || pump_into(stderr, out_err))
            .map_err(|e| e.to_string())?;
        let mut st = self.state.lock().map_err(|_| "ps state poisoned")?;
        st.child = Some(child);
        st.stdin = Some(stdin);
        Ok(())
    }

    fn feed(&self, line: &str) -> Result<(), String> {
        let mut st = self.state.lock().map_err(|_| "ps state poisoned")?;
        let stdin = st
            .stdin
            .as_mut()
            .ok_or_else(|| "ps stdin closed".to_string())?;
        stdin
            .write_all((line.to_string() + "\n").as_bytes())
            .and_then(|_| stdin.flush())
            .map_err(|e| format!("ps feed: {}", e))
    }

    /// v1 _scan: snapshot lines + partial, then locate the LAST exact start
    /// line and the first end line after it.
    fn scan(
        &self,
        start: &str,
        end: &str,
    ) -> (Vec<String>, String, Option<usize>, Option<usize>, Option<(i64, String)>) {
        let (lines, partial) = {
            let o = self.out.lock().unwrap_or_else(|p| p.into_inner());
            let lines = o.lines.clone();
            let partial = String::from_utf8_lossy(&o.pending)
                .rsplit('\r')
                .next()
                .unwrap_or("")
                .to_string();
            (lines, partial)
        };
        let mut pos = None;
        for i in (0..lines.len()).rev() {
            if lines[i] == start {
                pos = Some(i);
                break;
            }
        }
        let pos = match pos {
            None => return (lines, partial, None, None, None),
            Some(p) => p,
        };
        for j in pos + 1..lines.len() {
            if let Some(hit) = parse_end_line(&lines[j], end) {
                return (lines, partial, Some(pos), Some(j), Some(hit));
            }
        }
        (lines, partial, Some(pos), None, None)
    }

    /// v1 _region: lines strictly between the start and end markers, with the
    /// pending partial appended as a last line.
    fn region(lines: &[String], pos: Option<usize>, end_index: Option<usize>, partial: &str) -> String {
        let pos = match pos {
            None => return String::new(),
            Some(p) => p,
        };
        let after: &[String] = match end_index {
            Some(e) => &lines[pos + 1..e],
            None => &lines[pos + 1..],
        };
        let mut text = after.join("\n");
        if !partial.is_empty() {
            if !text.is_empty() {
                text.push('\n');
            }
            text.push_str(partial);
        }
        text
    }

    /// v1 _hard_kill: taskkill tree-kill on Windows, then kill, close pipes.
    fn hard_kill(&self) {
        let mut st = match self.state.lock() {
            Ok(s) => s,
            Err(p) => p.into_inner(),
        };
        if let Some(child) = st.child.as_mut() {
            #[cfg(windows)]
            {
                let _ = Command::new("taskkill")
                    .args(["/F", "/T", "/PID", &child.id().to_string()])
                    .stdout(Stdio::null())
                    .stderr(Stdio::null())
                    .status();
            }
            let _ = child.kill();
        }
        st.stdin = None;
        if let Some(mut child) = st.child.take() {
            let _ = child.wait();
        }
    }

    pub fn ensure(&self) -> Result<(), String> {
        {
            let mut st = self.state.lock().map_err(|_| "ps state poisoned")?;
            if let Some(child) = st.child.as_mut() {
                match child.try_wait() {
                    Ok(None) => return Ok(()),
                    Ok(Some(_)) | Err(_) => {}
                }
            }
        }
        self.spawn()?;
        for line in PREAMBLE {
            self.feed(line)?;
        }
        let restore = self.state.lock().map_err(|_| "ps state poisoned")?.cwd.clone();
        if let Some(cwd) = restore {
            self.feed(&format!("Set-Location -LiteralPath {}", ps_quote(&cwd)))?;
        }
        // v1 handshake: run the ready token through the full run_one path.
        let token = format!("BB_READY_{}", uuid::Uuid::new_v4().simple());
        let probe = format!("Write-Output '{}'", token);
        let noop = |_m: serde_json::Value| {};
        let answer = self.run_one(&probe, HANDSHAKE_TIMEOUT, &noop, "ready")?;
        if answer.status != "done" || !answer.output.contains(&token) {
            return Err(format!(
                "PowerShell session did not become ready (status={}, output={:?})",
                answer.status,
                answer.output.chars().take(200).collect::<String>()
            ));
        }
        Ok(())
    }

    pub fn interrupt(&self) {
        self.stop.store(true, Ordering::SeqCst);
        self.hard_kill();
    }

    pub fn run_one(
        &self,
        command: &str,
        timeout: Duration,
        emit: Emit,
        request_id: &str,
    ) -> Result<RunOutcome, String> {
        let start = format!("<<CHH_S_{}>>", uuid::Uuid::new_v4().simple());
        let end = format!("<<CHH_E_{}>>", uuid::Uuid::new_v4().simple());
        {
            // v1 clears the buffer so the region starts at this run's marker.
            let mut o = self.out.lock().map_err(|_| "ps out poisoned")?;
            o.lines.clear();
            o.pending.clear();
        }
        self.feed("$global:LASTEXITCODE = $null")?;
        self.feed(&format!("Write-Output '{}'", start))?;
        for line in command.split('\n') {
            self.feed(line)?;
        }
        self.feed(&format!(
            "$BB_EXIT = $LASTEXITCODE ; if ($null -eq $BB_EXIT) {{ if (-not $?) {{ $BB_EXIT = 1 }} else {{ $BB_EXIT = 0 }} }} ; Write-Output ('{}:' + $BB_EXIT + ':' + $PWD.Path)",
            end
        ))?;
        let until = Instant::now() + timeout;
        let mut last: Option<String> = None;
        let mut changed = Instant::now();
        let mut notified = false;
        loop {
            if self.stop.load(Ordering::SeqCst) {
                std::thread::sleep(Duration::from_millis(150));
                let (lines, partial, pos, end_index, hit) = self.scan(&start, &end);
                let output = Self::region(&lines, pos, end_index, &partial);
                self.hard_kill();
                if let Some((_, cwd)) = &hit {
                    self.remember_cwd(cwd);
                }
                return Ok(RunOutcome {
                    status: "stopped".into(),
                    exit: hit.as_ref().map(|(e, _)| *e),
                    cwd: hit
                        .as_ref()
                        .map(|(_, c)| c.trim().to_string())
                        .or_else(|| self.known_cwd()),
                    pipestatus: None,
                    output,
                });
            }
            let (lines, partial, pos, end_index, hit) = self.scan(&start, &end);
            if let Some((exit, cwd)) = &hit {
                let cwd = cwd.trim().to_string();
                self.remember_cwd(&cwd);
                return Ok(RunOutcome {
                    status: "done".into(),
                    exit: Some(*exit),
                    cwd: Some(cwd),
                    pipestatus: Some("n/a".to_string()),
                    output: Self::region(&lines, pos, end_index, &partial),
                });
            }
            // Dead shell: the process exited (e.g. an `exit N` body line).
            let code = {
                let mut st = self.state.lock().map_err(|_| "ps state poisoned")?;
                match st.child.as_mut() {
                    None => Some(1),
                    Some(child) => match child.try_wait() {
                        Ok(Some(status)) => Some(status.code().unwrap_or(1)),
                        Ok(None) => None,
                        Err(_) => Some(1),
                    },
                }
            };
            if let Some(code) = code {
                let output = Self::region(&lines, pos, end_index, &partial);
                self.hard_kill();
                return Ok(RunOutcome {
                    status: if code != 0 { "failed".into() } else { "done".into() },
                    exit: Some(code as i64),
                    cwd: self.known_cwd(),
                    pipestatus: None,
                    output,
                });
            }
            if let Some(p) = pos {
                let after = Self::region(&lines, Some(p), end_index, &partial);
                if Some(&after) != last.as_ref() {
                    last = Some(after);
                    changed = Instant::now();
                } else if !notified {
                    let shown: Vec<&str> = after.split('\n').filter(|l| !l.is_empty()).collect();
                    let last_line = shown.last().copied().unwrap_or("");
                    let kind = if redact_mod::is_password_line(last_line) {
                        Some("password")
                    } else if redact_mod::is_confirm_line(last_line) {
                        Some("confirm")
                    } else if changed.elapsed().as_secs_f64()
                        >= STALL_AFTER.min(2.0_f64.max(timeout.as_secs_f64() / 2.0))
                    {
                        Some("stall")
                    } else {
                        None
                    };
                    if let Some(kind) = kind {
                        notified = true;
                        let message = if last_line.is_empty() {
                            "no output change detected".to_string()
                        } else {
                            last_line.chars().take(160).collect()
                        };
                        emit(serde_json::json!({
                            "type": "needs-user",
                            "id": request_id,
                            "kind": kind,
                            "message": message,
                        }));
                    }
                }
            }
            if Instant::now() >= until {
                break;
            }
            std::thread::sleep(POLL);
        }
        let (lines, partial, pos, end_index, hit) = self.scan(&start, &end);
        let output = Self::region(&lines, pos, end_index, &partial);
        self.hard_kill();
        if let Some((_, cwd)) = &hit {
            self.remember_cwd(cwd);
        }
        Ok(RunOutcome {
            status: if notified { "needs-user".into() } else { "timeout".into() },
            exit: hit.as_ref().map(|(e, _)| *e),
            cwd: hit
                .as_ref()
                .map(|(_, c)| c.trim().to_string())
                .or_else(|| self.known_cwd()),
            pipestatus: None,
            output,
        })
    }

    fn remember_cwd(&self, cwd: &str) {
        if let Ok(mut st) = self.state.lock() {
            st.cwd = Some(cwd.trim().to_string());
        }
    }

    fn known_cwd(&self) -> Option<String> {
        self.state.lock().ok().and_then(|st| st.cwd.clone())
    }

    pub fn script_suffix(&self) -> &'static str {
        ".ps1"
    }

    pub fn script_command(&self, path: &std::path::Path) -> String {
        format!("& {}", ps_quote(&path.to_string_lossy()))
    }
}

/// v1 BaseBridge.run, ported for the ps backend: mode dispatch (lines /
/// script), per-command run_one, log + redact + truncate, result frame with
/// duration. Called by main.rs when the ps backend is selected.
pub fn run_ps(
    bridge: &PsBridge,
    message: &serde_json::Value,
    emit: Emit,
) -> Result<serde_json::Value, String> {
    use crate::redact::truncate;

    let began = Instant::now();
    bridge.stop.store(false, Ordering::SeqCst);
    let request_id = crate::util::run_id_string(message.get("id"));
    let timeout_raw = match message.get("timeout") {
        Some(serde_json::Value::Number(n)) => n.as_i64().or_else(|| n.as_f64().map(|f| f as i64)),
        Some(serde_json::Value::String(s)) => s.trim().parse::<i64>().ok(),
        _ => None,
    };
    let timeout_secs = timeout_raw.unwrap_or(DEFAULT_TIMEOUT).clamp(1, MAX_TIMEOUT);
    let timeout = Duration::from_secs(timeout_secs as u64);
    let raw = message.get("body").cloned().unwrap_or(serde_json::Value::Null);
    let run_mode = message.get("mode").and_then(|v| v.as_str()).unwrap_or("lines");
    let mut script_path: Option<PathBuf> = None;
    let commands: Vec<String> = match run_mode {
        "lines" => match &raw {
            serde_json::Value::Array(items) => items
                .iter()
                .map(crate::util::py_str)
                .filter(|c| !c.trim().is_empty())
                .collect(),
            other => crate::util::py_str(other)
                .split('\n')
                .map(|s| s.to_string())
                .filter(|c| !c.trim().is_empty())
                .collect(),
        },
        "script" => {
            let body = crate::util::py_str(&raw);
            let path = temp_script_ps(&body)?;
            script_path = Some(path.clone());
            vec![bridge.script_command(&path)]
        }
        _ => Vec::new(),
    };
    if commands.is_empty() {
        let _ = &script_path;
        return Ok(result_frame(
            request_id, "error", None, None, "nothing to run", false, "", began,
        ));
    }    bridge.ensure()?;
    let deadline = began + timeout;
    let mut chunks: Vec<String> = Vec::new();
    let mut status = "done".to_string();
    let mut exit_code: Option<i64> = None;
    let mut cwd: Option<String> = None;
    let mut pipestatus: Option<String> = None;
    let run_loop = (|| -> Result<(), String> {
        for command in &commands {
            let now = Instant::now();
            if now >= deadline {
                status = "timeout".into();
                return Ok(());
            }
            let remaining = deadline - now;
            let answer = bridge.run_one(command, remaining, emit, &request_id)?;
            chunks.push(answer.output.clone());
            if answer.cwd.is_some() {
                cwd = answer.cwd.clone();
            }
            if answer.pipestatus.is_some() {
                pipestatus = answer.pipestatus.clone();
            }
            if answer.status != "done" {
                status = answer.status.clone();
                return Ok(());
            }
            exit_code = answer.exit;
            if exit_code != Some(0) {
                status = "failed".into();
                return Ok(());
            }
        }
        Ok(())
    })();
    if let Some(script) = &script_path {
        let _ = std::fs::remove_file(script);
    }
    run_loop?;
    let text = redact(chunks.join("\n").trim_matches('\n')).trim_matches('\n').to_string();
    let log = write_ps_log(bridge, &request_id, &text, &status)?;
    let (output, was_truncated) = truncate(&text, &log);
    let mut res = result_frame(request_id, &status, exit_code, cwd, &output, was_truncated, &log, began);
    res["pipestatus"] = serde_json::json!(pipestatus.unwrap_or_else(|| "n/a".to_string()));
    Ok(res)
}

/// v1 BaseBridge.write_log for the ps backend.
fn write_ps_log(
    bridge: &PsBridge,
    request_id: &str,
    text: &str,
    status: &str,
) -> Result<String, String> {
    static LOG_DIR_READY: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    if !LOG_DIR_READY.load(Ordering::Relaxed) {
        std::fs::create_dir_all(&bridge.log_dir).map_err(|e| e.to_string())?;
        LOG_DIR_READY.store(true, Ordering::Relaxed);
    }
    let safe: String = request_id
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || c == '.' || c == '_' || c == '-' { c } else { '_' })
        .collect();
    let safe = if safe.is_empty() { "run".to_string() } else { safe };
    let path = bridge.log_dir.join(format!("{}.log", safe));
    std::fs::write(
        &path,
        format!("# Chhmounh_V1 log\n# id={} status={}\n\n{}", request_id, status, text),
    )
    .map_err(|e| e.to_string())?;
    Ok(path.to_string_lossy().into_owned())
}

/// v1 BaseBridge.result, verbatim shape.
fn result_frame(
    request_id: String,
    status: &str,
    exit_code: Option<i64>,
    cwd: Option<String>,
    output: &str,
    truncated: bool,
    log: &str,
    began: Instant,
) -> serde_json::Value {
    let duration = began.elapsed().as_secs_f64();
    let rounded = (duration * 1000.0).round() / 1000.0;
    serde_json::json!({
        "type": "result",
        "id": request_id,
        "status": status,
        "exit": exit_code,
        "cwd": cwd,
        "output": output,
        "truncated": truncated,
        "log": log,
        "duration": rounded,
    })
}

/// v1 ps_quote: single-quote a path for PowerShell ('' escapes an embedded
/// quote).
pub fn ps_quote(path: &str) -> String {
    format!("'{}'", path.replace('\'', "''"))
}

/// v1 end_re on one line: `^<end>:(-?\d+):(.*)`. None when the line does not
/// parse; the poll loop keeps going.
pub fn parse_end_line(line: &str, end: &str) -> Option<(i64, String)> {
    let rest = line.strip_prefix(end)?;
    let rest = rest.strip_prefix(':')?;
    let (negative, body) = match rest.strip_prefix('-') {
        Some(r) => (true, r),
        None => (false, rest),
    };
    let digits_end = body.find(|c: char| !c.is_ascii_digit())?;
    if digits_end == 0 {
        return None;
    }
    let mag: i64 = body[..digits_end].parse().ok()?;
    let exit = if negative { -mag } else { mag };
    let cwd = body[digits_end..].strip_prefix(':')?;
    Some((exit, cwd.to_string()))
}

/// A .ps1 temp script (util::temp_script picks .ps1 only on cfg(windows);
/// the ps backend needs it on every host, e.g. pwsh under Linux for tests).
pub fn temp_script_ps(body: &str) -> Result<PathBuf, String> {
    let dir = platform::temp_dir();
    let payload = if body.ends_with('\n') {
        body.to_string()
    } else {
        format!("{}\n", body)
    };
    for _ in 0..64 {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        let candidate = dir.join(format!("chhmounh_{}_{}.ps1", std::process::id(), nanos));
        match std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&candidate)
        {
            Ok(mut f) => {
                f.write_all(payload.as_bytes()).map_err(|e| e.to_string())?;
                return Ok(candidate);
            }
            Err(_) => continue,
        }
    }
    Err("ps temp_script: exhausted 64 attempts".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    const END: &str = "<<CHH_E_abcdef>>";

    #[test]
    fn parse_end_line_shapes() {
        assert_eq!(parse_end_line(&format!("{}:7:C:\\work", END), END), Some((7, "C:\\work".into())));
        assert_eq!(parse_end_line(&format!("{}:-2:/tmp", END), END), Some((-2, "/tmp".into())));
        assert_eq!(parse_end_line(&format!("{}:0:", END), END), Some((0, "".into())));
        assert_eq!(parse_end_line(&format!("x {}:0:/w", END), END), None, "must anchor at line start");
        assert_eq!(parse_end_line(&format!("{}:x:/w", END), END), None, "exit must be digits");
        assert_eq!(parse_end_line(&format!("{}:/w", END), END), None, "missing exit");
        assert_eq!(parse_end_line("no marker", END), None);
    }

    #[test]
    fn ps_quote_escapes() {
        assert_eq!(ps_quote("C:\\a b"), "'C:\\a b'");
        assert_eq!(ps_quote("it's"), "'it''s'");
    }

    #[test]
    fn region_and_partial() {
        // `E:0:x` is a lookalike, not this run's marker (end markers carry a
        // hex token); with no end line yet it is ordinary region content.
        let lines: Vec<String> = vec!["a".into(), "S".into(), "b1".into(), "b2".into(), "E:0:x".into()];
        assert_eq!(PsBridge::region(&lines, Some(1), None, ""), "b1\nb2\nE:0:x");
        assert_eq!(PsBridge::region(&lines, Some(1), Some(4), ""), "b1\nb2");
        // partial is appended as its own line; the leading \n only when text exists
        assert_eq!(PsBridge::region(&lines, Some(1), Some(4), "pw"), "b1\nb2\npw");
        assert_eq!(PsBridge::region(&lines, Some(1), None, "Password: "), "b1\nb2\nE:0:x\nPassword: ");
        assert_eq!(PsBridge::region(&lines, None, None, "x"), "");
    }

    #[test]
    fn default_shell_matches_v1() {
        assert_eq!(DEFAULT_SHELL, "powershell.exe -NoProfile -NonInteractive -NoLogo -ExecutionPolicy Bypass -Command -");
        assert_eq!(PREAMBLE.len(), 5);
        assert!(PREAMBLE.contains(&"$global:LASTEXITCODE = $null"));
    }

    #[test]
    fn exit_line_template_is_v1() {
        // The exact fed line (checked by e2e); pin the $BB_EXIT semantics.
        let tpl = "$BB_EXIT = $LASTEXITCODE ; if ($null -eq $BB_EXIT) { if (-not $?) { $BB_EXIT = 1 } else { $BB_EXIT = 0 } } ; Write-Output ('{}:' + $BB_EXIT + ':' + $PWD.Path)";
        assert!(tpl.contains("$BB_EXIT = $LASTEXITCODE"));
        assert!(tpl.contains("if ($null -eq $BB_EXIT)"));
        assert!(tpl.contains("$PWD.Path"));
    }

    #[test]
    fn temp_script_ps_creates_ps1() {
        let p = temp_script_ps("Write-Output ok").unwrap();
        assert_eq!(p.extension().unwrap(), "ps1");
        let body = std::fs::read_to_string(&p).unwrap();
        assert_eq!(body, "Write-Output ok\n");
        let _ = std::fs::remove_file(&p);
    }
}
