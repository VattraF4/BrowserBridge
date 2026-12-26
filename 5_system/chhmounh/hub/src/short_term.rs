use std::{collections::HashMap, fs::{self, OpenOptions}, io::{self, Write}, path::Path, sync::Mutex};
static LAST: Mutex<Option<HashMap<String, String>>> = Mutex::new(None);
fn ok(s: &str) -> bool { !s.is_empty() && s.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || "_-".contains(c)) }
pub fn append_short_term(base: &Path, from: &str, text: &str) -> io::Result<bool> {
    if !ok(from) || text.trim().is_empty() { return Ok(false); }
    let mode = match fs::read_to_string(base.join("modes/.active").join(from)) {
        Ok(s) => s.trim().to_string(),
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(false),
        Err(e) => return Err(e),
    };
    if !ok(&mode) { return Ok(false); }
    let mut guard = LAST.lock().unwrap_or_else(|e| e.into_inner());
    let last = guard.get_or_insert_with(HashMap::new);
    let key = format!("{from} {mode}");
    if last.get(&key).map(String::as_str) == Some(text) { return Ok(false); }
    let dir = base.join("modes").join(&mode).join(format!("{mode} memory"));
    fs::create_dir_all(&dir)?;
    let lock = OpenOptions::new().create(true).append(true).open(dir.join("short-term.lock"))?;
    lock.lock()?;
    let now = chrono::Local::now().format("%Y-%m-%d %H:%M:%S");
    let record = format!("\n### {from} {now}\n{text}\n");
    let mut f = OpenOptions::new().create(true).append(true).open(dir.join("short-term.md"))?;
    f.write_all(record.as_bytes())?;
    f.sync_data()?;
    last.insert(key, text.to_string());
    Ok(true)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn saves_once_and_skips_unmarked() {
        let b = std::env::temp_dir().join(format!("st{}", std::process::id()));
        fs::create_dir_all(b.join("modes/.active")).unwrap();
        fs::write(b.join("modes/.active/agent1"), "builder\n").unwrap();
        assert!(append_short_term(&b, "agent1", "hello").unwrap());
        assert!(!append_short_term(&b, "agent1", "hello").unwrap());
        assert!(!append_short_term(&b, "agent2", "x").unwrap());
        let s = fs::read_to_string(b.join("modes/builder/builder memory/short-term.md")).unwrap();
        assert_eq!(s.matches("hello").count(), 1);
        fs::remove_dir_all(&b).unwrap();
    }
}
