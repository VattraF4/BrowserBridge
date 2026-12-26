(function () {
  var ad = (typeof BB !== "undefined" && BB.adapters && typeof BB.adapters.claude === "function") ? BB.adapters.claude() : null;
  if (ad === null) return;
  if (typeof validPath !== "function" || typeof parseHeader !== "function" || typeof tooBig !== "function" || typeof buildCmd !== "function") return;
  if (location.hostname.indexOf("arena") !== -1) return;
  var AT = String.fromCharCode(64, 64);
  var HEAD = AT + "FILE";
  var ENDM = AT + "END";
  var key = null;
  var ready = false;
  var seen = {};
  var counter = 0;
  var MYGEN = (BB.__genFileV2 = (BB.__genFileV2 || 0) + 1); function stale() { return BB.__genFileV2 !== MYGEN; } /* FIX: generation tag — no double saves after re-injection */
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
  chrome.runtime.sendMessage({ type: "bb:hello" }, function (reply) { void chrome.runtime.lastError; if (reply && reply.key) key = reply.key; });
  setTimeout(function () {
    if (stale()) return; /* FIX: zombie stands down */
    var msgs = ad.assistantMessages();
    for (var m = 0; m < msgs.length; m++) {
      var pres = msgs[m].querySelectorAll("pre");
      for (var i = 0; i < pres.length; i++) { var t = pres[i].textContent || ""; if (firstLine(t).trim().indexOf(HEAD) === 0) seen[hash(t)] = true; }
    }
    ready = true;
  }, 4000);
  function tick() {
    if (stale()) return; /* FIX: zombie stands down */
    if (!ready || !key) return;
    if (ad.isGenerating()) return;
    var msgs = ad.assistantMessages();
    if (msgs.length === 0) return;
    var pres = msgs[msgs.length - 1].querySelectorAll("pre");
    for (var i = 0; i < pres.length; i++) {
      var t = pres[i].textContent || "";
      var h = hash(t);
      if (seen[h]) continue;
      var nl = t.indexOf("\n");
      if (nl === -1) continue;
      var first = t.slice(0, nl).trim();
      if (first.indexOf(HEAD) !== 0) continue;
      var header = parseHeader(first);
      if (!header) continue;
      var content = stripEnd(t.slice(nl + 1));
      if (content === null) continue;
      if (header.key !== key) continue;
      if (!validPath(header.path) || tooBig(content)) continue;
      seen[h] = true;
      var b64 = btoa(unescape(encodeURIComponent(content)));
      var cmd = buildCmd(header.path, b64, header.overwrite);
      counter++;
      chrome.runtime.sendMessage({ type: "bb:run-request", id: "file-" + Date.now().toString(36) + counter, body: cmd, timeout: 30, mode: "ask" }, function () { void chrome.runtime.lastError; });
    }
  }
  setInterval(tick, 1000);
})();
