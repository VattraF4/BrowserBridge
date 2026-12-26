var delivered = [];
var adapter = { input: function () { return {}; } };
var BB = { format: { formatResult: function (r) { return r.id; } } };
function insert(box, text) { delivered.push(text); return true; }
function submit() {}
var setTimeout = function (f) { f(); };

var failedBases = {};
function deliver(result) {
  var id = result.id || "";
  var chunkRegex = /^file-[a-z0-9]+-[0-9]+$/;
  if (chunkRegex.test(id)) {
    var lines = (result.output || "").split("\n");
    var hasSaved = false;
    var isChunkOk = false;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      if (line.indexOf("saved") === 0) { hasSaved = true; }
      var parts = line.trim().split(" ");
      if (parts.length >= 3 && parts[0] === "chunk" && parts[2] === "ok") {
        var nm = parts[1].split("/");
        if (nm.length === 2) {
          var n = parseInt(nm[0], 10);
          var m = parseInt(nm[1], 10);
          if (!isNaN(n) && !isNaN(m) && n < m) { isChunkOk = true; }
        }
      }
    }
    if (result.status === "done" && isChunkOk && !hasSaved) { return; }
    if (result.status !== "done") {
      var lastDash = id.lastIndexOf("-");
      var baseId = lastDash !== -1 ? id.slice(0, lastDash) : id;
      if (failedBases[baseId]) { return; }
      failedBases[baseId] = true;
    }
  }
  var box = adapter.input();
  if (!box) return;
  var text = BB.format.formatResult({ id: result.id, status: result.status, exit: result.exit, durationMs: result.time, output: result.output });
  if (insert(box, text)) setTimeout(submit, 40);
}

var pass = 0;
var fail = 0;

function reset() {
  delivered = [];
  failedBases = {};
}

// (1) base file-aaa: results file-aaa-1 to file-aaa-6 with status done and output "chunk N/7 ok", then file-aaa-7 with output "saved specialists/x.txt 100 bytes OK".
reset();
for (var i = 1; i <= 6; i++) {
  deliver({ id: "file-aaa-" + i, status: "done", exit: 0, time: 10, output: "chunk " + i + "/7 ok" });
}
deliver({ id: "file-aaa-7", status: "done", exit: 0, time: 10, output: "saved specialists/x.txt 100 bytes OK" });
if (delivered.length !== 1 || delivered[0] !== "file-aaa-7") {
  console.log("FAIL: test1");
  fail++;
} else {
  pass++;
}

// (2) reset delivered and failedBases. Base file-bbb: file-bbb-1 and file-bbb-2 done with chunk output "chunk 1/5 ok" and "chunk 2/5 ok"; file-bbb-3 with status failed and output "error"; file-bbb-4 with status failed and output "error".
reset();
deliver({ id: "file-bbb-1", status: "done", exit: 0, time: 10, output: "chunk 1/5 ok" });
deliver({ id: "file-bbb-2", status: "done", exit: 0, time: 10, output: "chunk 2/5 ok" });
deliver({ id: "file-bbb-3", status: "failed", exit: 1, time: 10, output: "error" });
deliver({ id: "file-bbb-4", status: "failed", exit: 1, time: 10, output: "error" });
if (delivered.length !== 1 || delivered[0] !== "file-bbb-3") {
  console.log("FAIL: test2");
  fail++;
} else {
  pass++;
}

// (3) reset. A normal result with id "7", status done, output "hello".
reset();
deliver({ id: "7", status: "done", exit: 0, time: 10, output: "hello" });
if (delivered.length !== 1 || delivered[0] !== "7") {
  console.log("FAIL: test3");
  fail++;
} else {
  pass++;
}

// (4) reset. Single chunk file: id file-ccc-1, status done, output "file: p 5 bytes, chunk 1/1" then a line "saved p 5 bytes OK".
reset();
deliver({ id: "file-ccc-1", status: "done", exit: 0, time: 10, output: "file: p 5 bytes, chunk 1/1\nsaved p 5 bytes OK" });
if (delivered.length !== 1 || delivered[0] !== "file-ccc-1") {
  console.log("FAIL: test4");
  fail++;
} else {
  pass++;
}

console.log("selftest done, pass=" + pass + " fail=" + fail);
if (fail > 0) {
  process.exit(1);
}
