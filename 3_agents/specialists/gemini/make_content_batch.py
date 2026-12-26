import os
import subprocess
import sys

src_path = "/home/akari/Claude/Work with claude/extension/content/content.js"
dst_path = "/home/akari/Claude/bridge-test/extension2/content/content_batch.js"

if not os.path.exists(src_path):
    print(f"Error: {src_path} not found")
    sys.exit(1)

with open(src_path, "r", encoding="utf-8") as f:
    content = f.read()

old_deliver = """  function deliver(result) {
    var box = adapter.input();
    if (!box) return;
    var text = BB.format.formatResult({ id: result.id, status: result.status, exit: result.exit, durationMs: result.time, output: result.output });
    if (insert(box, text)) setTimeout(submit, 40);
  }"""

if content.count(old_deliver) != 1:
    print("Error: old deliver function occurrence count is not 1")
    sys.exit(1)

new_deliver = """  var failedBases = {};
  function deliver(result) {
    var id = result.id || "";
    var chunkRegex = /^file-[a-z0-9]+-[0-9]+$/;
    if (chunkRegex.test(id)) {
      var lines = (result.output || "").split("\\n");
      var hasSaved = false;
      var isChunkOk = false;
      for (var i = 0; i < lines.length; i++) {
        var line = lines[i];
        if (line.indexOf("saved") === 0) {
          hasSaved = true;
        }
        var parts = line.trim().split(" ");
        if (parts.length >= 3 && parts[0] === "chunk" && parts[2] === "ok") {
          var nm = parts[1].split("/");
          if (nm.length === 2) {
            var n = parseInt(nm[0], 10);
            var m = parseInt(nm[1], 10);
            if (!isNaN(n) && !isNaN(m) && n < m) {
              isChunkOk = true;
            }
          }
        }
      }
      if (result.status === "done" && isChunkOk && !hasSaved) {
        return;
      }
      if (result.status !== "done") {
        var lastDash = id.lastIndexOf("-");
        var baseId = lastDash !== -1 ? id.slice(0, lastDash) : id;
        if (failedBases[baseId]) {
          return;
        }
        failedBases[baseId] = true;
      }
    }
    var box = adapter.input();
    if (!box) return;
    var text = BB.format.formatResult({ id: result.id, status: result.status, exit: result.exit, durationMs: result.time, output: result.output });
    if (insert(box, text)) setTimeout(submit, 40);
  }"""

updated_content = content.replace(old_deliver, new_deliver)

os.makedirs(os.path.dirname(dst_path), exist_ok=True)
with open(dst_path, "w", encoding="utf-8") as f:
    f.write(updated_content)

res = subprocess.run(["node", "--check", dst_path], capture_output=True, text=True)
if res.returncode == 0:
    print("OK")
else:
    print(f"Node check failed:\\n{res.stderr}")
    sys.exit(1)
