(function () {
  var host = location.hostname;
  if (host.indexOf("arena") !== -1 || host === "claude.ai") return;
  var name = null;
  if (host.indexOf("gemini") !== -1) name = "gemini";
  else if (host.indexOf("perplexity") !== -1) name = "perplexity";
  else if (host.indexOf("chatgpt") !== -1) name = "chatgpt";
  else if (host === "z.ai" || host === "chat.z.ai") name = "zai";
  else if (host.indexOf("kimi") !== -1) name = "kimi";
  else if (host.indexOf("qwen") !== -1) name = "qwen";
  else if (host.indexOf("deepseek") !== -1) name = "deepseek";
  else if (host.indexOf("grok") !== -1) name = "grok";
  else if (host.indexOf("manus") !== -1) name = "manus";
  else if (host.indexOf("mistral") !== -1) name = "mistral";
  if (name === null) return;
  if (typeof BB === "undefined" || !BB.adapters || typeof BB.adapters[name] !== "function") return;
  var ad = BB.adapters[name]();
  if (!ad) return;
  if (typeof validPath !== "function" || typeof parseHeaderSpecialist !== "function" || typeof tooBig !== "function" || typeof buildChunks !== "function") return;
  var AT = String.fromCharCode(64, 64);
  var HEAD = AT + "FILE";
  var ENDM = AT + "END";
  var ready = false;
  var seen = {};
  var counter = 0;
  var MYGEN = (BB.__genFileAll = (BB.__genFileAll || 0) + 1); function stale() { return BB.__genFileAll !== MYGEN; } /* FIX: generation tag — no double saves after re-injection */
  function hash(s) { var h = 5381; for (var i = 0; i < s.length; i++) { h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; } return String(h) + ":" + s.length; }
  function firstLine(t) { var i = t.indexOf("\n"); return i === -1 ? t : t.slice(0, i); }
  function stripEnd(content) {
    var e = content.length;
    while (e > 0 && " \n\r\t".indexOf(content[e - 1]) !== -1) e--;
    var probe = content.slice(0, e);
    var idx = probe.lastIndexOf("\n");
    if (probe.slice(idx + 1).trim() === ENDM) { return idx === -1 ? "" : probe.slice(0, idx + 1); }
    return null;
  }
  function sha256(s) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
    });
  }
  var REPLY_MARKER = AT + "REPLY";
  var INNER_HEAD = AT + "FILE";
  var INNER_END = AT + "END";
  function extractNested(t) {
    var nl = t.indexOf("\n");
    var first = nl === -1 ? t.trim() : t.slice(0, nl).trim();
    if (first.indexOf(REPLY_MARKER) === 0) {
      var lines = t.split("\n");
      var innerHeader = null;
      var contentLines = [];
      var collecting = false;
      var foundEnd = false;
      for (var i = 1; i < lines.length; i++) {
        var line = lines[i];
        var trimmed = line.trim();
        if (!collecting) {
          if (trimmed.indexOf(INNER_HEAD) === 0) {
            innerHeader = parseHeaderSpecialist(trimmed);
            if (!innerHeader) return null;
            collecting = true;
          }
        } else {
          if (trimmed === INNER_END) {
            foundEnd = true;
            break;
          }
          contentLines.push(line);
        }
      }
      if (!innerHeader || !foundEnd) return null;
      var content = contentLines.length > 0 ? contentLines.join("\n") + "\n" : "";
      return { header: innerHeader, content: content };
    } else if (first.indexOf(HEAD) === 0) {
      var header = parseHeaderSpecialist(first);
      if (!header) return null;
      var content = stripEnd(t.slice(nl + 1));
      if (content === null) return null;
      return { header: header, content: content };
    }
    return null;
  }
    var SAVE_SITE = name === "zai" || name === "mistral" || name === "qwen" || name === "deepseek";
  var warned = {}; function warnOnce(m) { if (warned[m]) return; warned[m] = 1; console.warn(m); }
  function parseFiles(t) {
    var lines = t.split("\n"), out = [], cur = null;
    for (var i = 0; i < lines.length; i++) {
      var tr = lines[i].trim(); if (tr.indexOf(String.fromCharCode(64,32,64)) === 0) tr = String.fromCharCode(64,64) + tr.slice(3); if (tr.indexOf(AT + " ") === 0) tr = AT + tr.slice(AT.length).trim();
      if (cur === null) {
        if (tr.indexOf(HEAD + " ") === 0) {
          var p = tr.slice(HEAD.length).trim();
          var hs = parseHeaderSpecialist(tr); if (hs) p = hs.path; var okp = /^[A-Za-z0-9._\/-]+$/.test(p); cur = okp ? { path: p, lines: [] } : false; if (okp === false) warnOnce("[bb-save] DROPPED FILE block, bad header: " + tr.slice(0, 120));
        }
      } else if (tr === ENDM) {
        if (cur) out.push({ path: cur.path, content: cur.lines.length ? cur.lines.join("\n") + "\n" : "" });
        cur = null;
      } else if (cur) {
        cur.lines.push(lines[i]);
      }
    }
    if (cur) warnOnce("[bb-save] FILE block has no END marker, not saved: " + cur.path);
    return out.length ? out : null;
  }
  var receipts = {}; function rkey(p, c) { return p + "|" + hash(c); } BB.stubFiles = function (t) { var fl = SAVE_SITE ? parseFiles(t) : null, pending = 0, out = t; if (!fl) return { text: t, pending: 0 }; for (var i = 0; i < fl.length; i++) { var c = fl[i].content, r = receipts[rkey(fl[i].path, c)]; if (!r) { pending++; continue; } if (r.ok && c && out.indexOf(c) !== -1) { var n = c.split("\n").length - 1; out = out.split(c).join("[saved to disk: " + r.path + " | " + r.bytes + " bytes | " + n + " lines | sha256 " + String(r.sha).slice(0, 12) + " | body omitted, read it from disk if needed]\n"); } } return { text: out, pending: pending }; };
  function saveOne(f) {
    if (f.content.length > 20000000) { console.warn("[bb-save] too big", f.path); return; }
    sha256(f.content).then(function (sha) {
      chrome.runtime.sendMessage({ type: "bb:save", path: f.path, content: f.content, sha256: sha }, function (r) {
        void chrome.runtime.lastError;
        var m = r && r.result; receipts[rkey(f.path, f.content)] = m && m.type === "saved" ? { ok: true, path: m.path, bytes: m.bytes, sha: m.sha256 } : { ok: false };
        console.log("[bb-save]", m && m.type === "saved" ? m.status + " " + m.path + " " + m.bytes + "B " + m.sha256 : "FAILED " + f.path + " " + JSON.stringify(r));
      });
    });
  }
  function sendAll(cmds, i, base) {
    if (i >= cmds.length) return;
    chrome.runtime.sendMessage({ type: "bb:run-request", id: base + "-" + (i + 1), body: cmds[i], timeout: 30, mode: "ask" }, function () {
      void chrome.runtime.lastError;
      setTimeout(function () { sendAll(cmds, i + 1, base); }, 1500);
    });
  }
  setTimeout(function () {
    if (stale()) return; /* FIX: zombie stands down */
    var msgs = ad.assistantMessages();
    for (var m = 0; m < msgs.length; m++) {
      var pres = BB.blocks(msgs[m]);
      for (var i = 0; i < pres.length; i++) { var t = BB.ptext(pres[i]) || ""; if (extractNested(t) !== null || (SAVE_SITE && parseFiles(t))) seen[hash(t)] = true; }
    }
    ready = true;
  }, 4000);
  function tick() {
    if (stale()) return; /* FIX: zombie stands down */
    if (!ready) return;
    if (ad.isGenerating()) return;
    var msgs = ad.assistantMessages();
    if (msgs.length === 0) return;
    var pres = BB.blocks(msgs[msgs.length - 1]);
    for (var i = 0; i < pres.length; i++) {
      var t = BB.ptext(pres[i]) || "";
      var h = hash(t);
      if (seen[h]) continue;
      if (SAVE_SITE) { var fl = parseFiles(t); if (fl) { seen[h] = true; for (var k = 0; k < fl.length; k++) saveOne(fl[k]); continue; } }
      var parsed = extractNested(t);
      if (!parsed) continue;
      if (!validPath(parsed.header.path) || tooBig(parsed.content)) continue;
      seen[h] = true;
      counter++;
      (function (hd, ct, n) {
        sha256(ct).then(function (sha) {
          var cmds = buildChunks(hd.path, ct, hd.overwrite, sha);
          if (!cmds) return;
          sendAll(cmds, 0, "file-" + Date.now().toString(36) + n);
        });
      })(parsed.header, parsed.content, counter);
    }
  }
  setInterval(tick, 1000);
})();
