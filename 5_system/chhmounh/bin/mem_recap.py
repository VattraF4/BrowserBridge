import hashlib, json, subprocess, sys, time
from pathlib import Path
H = Path.home()
MEM = H / "Claude/brain/memory/modes/builder/builder memory/short-term.md"
K = H / ".chhmounh/mem/keeper"
OFF, STF, BIN = K / "offset", K / "state.json", H / "Claude/bin/chh"
raw = MEM.read_bytes()
off = 0
p = OFF.read_text().split() if OFF.is_file() else []
if len(p) >= 2 and p[0].isdigit() and int(p[0]) <= len(raw) and hashlib.sha256(raw[:int(p[0])]).hexdigest() == p[1]:
    off = int(p[0])
st = json.loads(STF.read_text()) if STF.is_file() else {}
if not st.get("off") == off:
    st = {"off": off, "ts": 0, "fails": 0}
new, now = len(raw) - off, time.time()
due = new >= 250 * 1024 and now - st["ts"] >= 3600 and st["fails"] < 3
if "--dry-run" in sys.argv:
    print("new_bytes", new, "offset", off, "fails", st["fails"], "would_send", due)
    sys.exit(0)
K.mkdir(parents=True, exist_ok=True)
if due:
    st["ts"], st["fails"] = now, st["fails"] + 1
STF.write_text(json.dumps(st))
if due:
    msg = "@deepseek MEMORY KEEPER: start a new recap now, follow your keeper steps from step 1, then save the offset."
    subprocess.run([str(BIN), "ask", "agent1", msg, "60"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
