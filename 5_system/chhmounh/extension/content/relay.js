/* Browser Bridge relay (page side): @@TO blocks from Claude go to another AI tab, its reply comes back as @@FROM. */
(function (root) {
"use strict"; var AUTO_RELAY = true;
var BB = root.BB || {}, host = String(location.hostname || "");
var site = /claude\.ai$/.test(host) ? "claude" : /chatgpt\.com$/.test(host) ? "chatgpt" : /gemini\.google\.com$/.test(host) ? "gemini" : /perplexity\.ai$/.test(host) ? "perplexity" : /arena\.ai$/.test(host) ? "arena" : /(^|\.)z\.ai$/.test(host) ? "zai" : /(^|\.)kimi\.(ai|com)$/.test(host) ? "kimi" : /(^|\.)qwen\.ai$/.test(host) ? "qwen" : /(^|\.)deepseek\.com$/.test(host) ? "deepseek" : /(^|\.)grok\.com$/.test(host) ? "grok" : /(^|\.)manus\.(im|ai)$/.test(host) ? "manus" : /(^|\.)mistral\.ai$/.test(host) ? "mistral" : null;
if (!site || !BB.adapters || typeof BB.adapters[site] !== "function") return;
var ad = BB.adapters[site](), key = null, started = false, handled = {}, port = null, busy = false;
function hash(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h.toString(16); }
function put(el, v) {
  if (!el) return false; el.focus(); var t = String(el.tagName || "").toLowerCase();
  if (site === "qwen" && t === "textarea" && (function () { try { el.select(); return document.execCommand("insertText", false, v); } catch (e) { return false; } })()) { } else if (t === "textarea" || t === "input") { var d = Object.getOwnPropertyDescriptor(t === "textarea" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype, "value"); if (d && d.set) d.set.call(el, v); else el.value = v; }
  else { var s = getSelection(), r = document.createRange(); if ((el.innerText || "").trim()) { r.selectNodeContents(el); s.removeAllRanges(); s.addRange(r); } var ok = false; try { ok = document.execCommand("insertText", false, v); } catch (e) {} if (!ok && site !== "chatgpt") el.textContent = v; }
  el.dispatchEvent(new Event("input", { bubbles: true })); return true;
}
function qsubmit() { var x = ad.input(); if (!x || !x.value) return; var o = { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }; x.focus(); x.dispatchEvent(new KeyboardEvent("keydown", o)); x.dispatchEvent(new KeyboardEvent("keypress", o)); x.dispatchEvent(new KeyboardEvent("keyup", o)); setTimeout(function () { var y = ad.input(); if (!y || !y.value || ad.isGenerating()) return; var w = document.querySelector(".message-input-right-button-send"); var b = w && (w.querySelector("button") || w); if (!b) return; ["pointerdown", "mousedown", "pointerup", "mouseup", "click"].forEach(function (t) { b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true })); }); }, 3000); }
function submit(n) {
  if (site === "qwen") { qsubmit(); return; }
  n = n || 0; var b = ad.send();
  if (b && !b.disabled && b.getAttribute("aria-disabled") !== "true") { b.click(); return; }
  if (n < 25) { setTimeout(function () { submit(n + 1); }, 120); return; }
  var x = ad.input(); if (x) x.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true, cancelable: true }));
}
function say(v) { if (put(ad.input(), v)) setTimeout(submit, 60); }
function banner(text, yes, no) { if (AUTO_RELAY && yes) { yes(); return; }
  var old = document.getElementById("bb-relay-banner"); if (old) old.remove();
  var d = document.createElement("div"); d.id = "bb-relay-banner";
  d.style.cssText = "position:fixed;bottom:16px;right:16px;z-index:2147483647;max-width:360px;background:#222;color:#fff;padding:12px;border-radius:8px;font:13px sans-serif;white-space:pre-wrap";
  var p = document.createElement("div"); p.textContent = text; d.appendChild(p);
  function btn(l, f) { var b = document.createElement("button"); b.textContent = l; b.style.cssText = "margin:8px 8px 0 0;padding:4px 10px;cursor:pointer"; b.onclick = function () { d.remove(); if (f) f(); }; d.appendChild(b); }
  if (yes) { btn("Approve", yes); btn("Deny", no); } else btn("OK");
  document.body.appendChild(d);
}
function clean(s) { return String(s || "").replace(/@@/g, "@ @"); }
function parseTo(txt) {
  var lines = txt.replace(/\r/g, "").split("\n"), h = /^\s*@@TO\s+(.*)$/.exec(lines[0]); if (!h) return null;
  var f = {}; h[1].replace(/(\w+)=(\S+)/g, function (_, k, v) { f[k.toLowerCase()] = v; });
  var body = [], end = false;
  for (var i = 1; i < lines.length; i++) { if (/^\s*@@END\s*$/.test(lines[i])) { end = true; break; } body.push(lines[i]); }
  if (!end || !f.key || f.key !== key || !f.to || !f.id) return null;
  return { to: f.to.toLowerCase(), id: f.id, body: body.join("\n").trim() };
}
var queue = [];
function stripUi(t) { var l = String(t || "").replace(/\r/g, "").split("\n"); while (l.length && /^\s*(thinking( complete)?|thought for.*|copy|retry|share)\s*$/i.test(l[0])) l.shift(); return l.join("\n").trim(); }
var AT = String.fromCharCode(64, 64);
var FIXMSG = "Wrong format: you put a SAVE block inside the REPLY block, so they cancel each other. Send two separate fenced blocks: first the SAVE block ending with its END line, then the REPLY block, words only, max 500 words.";
function nested(el) { var inR = false; return String(el.innerText || "").split("\n").some(function (l) { var x = l.trim(); if (x.indexOf(AT + "REPLY") === 0) inR = true; else if (x.indexOf(AT + "END") === 0) inR = false; else return inR && x.indexOf(AT + "SAVE ") === 0; return false; }); }
function pick(el) { var pr = BB.blocks(el), i, m; for (i = pr.length - 1; i >= 0; i--) { m = /^\s*@@REPLY[^\n]*\n([\s\S]*?)\n?\s*@@END\s*$/.exec(BB.ptext(pr[i]) || ""); if (m) return m[1].replace(/\x40\x40SAVE\s+name=(\S+)[\s\S]*?(\x40\x40END|$)/g, "[save block $1, content not sent]").trim(); } return stripUi(el.innerText).replace(/\x40\x40SAVE\s+name=(\S+)[\s\S]*?(\x40\x40END|$)/g, "[save block $1, content not sent]"); }
function intro(m) { if (/^(deepseek|qwen|mistral)$/.test(site) && /SAVE name=/.test(m.body)) return "[From " + m.from + " via Browser Bridge, msg " + m.id + "]\n" + m.body + "\n\nPut each file in its own fenced code block, first line the SAVE line, last line the END line. After the SAVE blocks, add one separate fenced block that starts with a line " + AT + "REPLY and ends with a line " + AT + "END, containing words only. Never put a SAVE block inside the REPLY block."; var s = "[From " + m.from + " via Browser Bridge, msg " + m.id + "]\n" + m.body + "\n\nReply with ONE fenced code block that starts with a line @@REPLY and ends with a line @@END. Only that block is sent back."; if (site === "arena") s += " You are the code writer. To save a file, put ONE fenced code block in your reply that starts with the line @@SAVE name=FILENAME (a plain file name, no folders) followed by the file content, and ends with a line @@END. It is saved automatically into your own folder, so you never need a key or commands. Add overwrite=yes on the @@SAVE line only when you must replace an existing file."; return s; }
function pump() { if (busy || !queue.length) return; var m = queue.shift(); busy = true; if (m.img && m.img.plain) { attach(m, function () { setTimeout(submit, 300); setTimeout(function () { busy = false; if (port) port.postMessage({ t: "reply", id: m.id, origin: m.origin, text: "[photo sent]" }); setTimeout(pump, 1500); }, 2000); }); return; } var before = ad.assistantMessages().length, t0 = Date.now(), stable = 0, lastLen = -1; attach(m, function () { say(intro(m)); }); var l0 = ad.assistantMessages(), le = l0[l0.length - 1], lt = le ? le.innerText : ""; function fresh(ms) { var c = ms[ms.length - 1]; return ms.length > before || (!!c && c !== le && c.innerText !== lt); } var fixed = false; var iv = setInterval(function () { var ms = ad.assistantMessages(), done = false, text = ""; if (fresh(ms) && !ad.isGenerating()) { var tx = ms[ms.length - 1].innerText || ""; if (tx.length && tx.length === lastLen) stable++; else { stable = 0; lastLen = tx.length; } if (stable >= (site === "qwen" ? 20 : 5) && (stable >= 90 || tx.indexOf("@@REPLY") < 0 || /\x40\x40REPLY[^\n]*\n[\s\S]*?\n[ \t]*\x40\x40END/.test(tx) || Array.prototype.some.call(BB.blocks(ms[ms.length - 1]), function (p) { return /^\s*@@REPLY[\s\S]*@@END\s*$/.test(BB.ptext(p) || ""); })) && (site !== "qwen" || tx.indexOf("@@END") >= 0) && (/^thinking complete/i.test(tx.trim()) || !/^thinking/i.test(tx.trim()))) { if (!fixed && nested(ms[ms.length - 1])) { fixed = true; before = ms.length; le = ms[ms.length - 1]; lt = le.innerText; stable = 0; lastLen = -1; say(FIXMSG); return; } done = true; text = pick(ms[ms.length - 1]); } } if (Date.now() - t0 > (site === "qwen" ? 1800000 : /^(perplexity|gemini|kimi|deepseek|grok|manus|mistral)$/.test(site) ? 600000 : (site === "zai" ? 300000 : 180000))) { done = true; var pm = fresh(ms) ? ms[ms.length - 1] : null, pt = pm ? pick(pm) : ""; text = pt ? "[partial reply, timed out]\n" + pt : "[no reply within the time limit]"; } if (done) { clearInterval(iv); busy = false; var sendIt = function (tt) { if (port) port.postMessage({ t: "reply", id: m.id, origin: m.origin, text: tt }); }; if (BB.stubFiles && text.indexOf("FILE") !== -1) { var tries = 0; (function w() { var sf = BB.stubFiles(text); if (sf.pending > 0 && tries++ < 12) { setTimeout(w, 500); return; } sendIt(sf.text); })(); } else sendIt(text); setTimeout(pump, 1500); } }, 1000); }
function attach(m, go) { if (m.img && m.img.b64 && site === "deepseek") { var t0 = Date.now(); (function w() { var inp = document.querySelector("input[type=file]"), box = document.querySelector("textarea, [contenteditable=true]"), r = box ? box.getBoundingClientRect() : null, ok = inp && box && r.width > 0 && r.height > 0 && (box.disabled ? false : true); if (ok) { m.base = document.querySelectorAll("img[src^=blob], img[src^=data], [class*=preview], [class*=thumbnail], [class*=attachment]").length; attach0(m, go); return; } if (Date.now() - t0 > 90000) { m.body += " [image attach failed: composer not ready after 90s, file input=" + (inp ? "yes" : "no") + ", box=" + (box ? "yes" : "no") + "]"; go(); return; } setTimeout(w, 300); })(); } else { attach0(m, go); } }
 function attach0(m, go) { if (m.img && m.img.b64) { try { var b = atob(m.img.b64), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); var dt = new DataTransfer(); dt.items.add(new File([u], m.img.name || "shot.jpg", { type: m.img.mime || "image/jpeg" })); var inp = document.querySelector("input[type=file]"); var box = document.querySelector("textarea, rich-textarea, [contenteditable=true]"); if (inp) { inp.files = dt.files; inp.dispatchEvent(new Event("input", { bubbles: true })); inp.dispatchEvent(new Event("change", { bubbles: true })); } else if (box) { ["dragenter", "dragover", "drop"].forEach(function (n) { box.dispatchEvent(new DragEvent(n, { bubbles: true, cancelable: true, dataTransfer: dt })); }); try { box.dispatchEvent(new ClipboardEvent("paste", { bubbles: true, cancelable: true, clipboardData: dt })); } catch (e2) {} } else { m.body += " [image attach failed: no file input]"; go(); return; } var tries = 0, sel = "img[src^=blob], img[src^=data], [class*=preview], [class*=thumbnail], [class*=attachment]"; var iv = setInterval(function () { tries++; if (document.querySelectorAll(sel).length > (m.base || 0) || tries >= 40) { clearInterval(iv); if (tries >= 40) m.body += " [image attach unconfirmed]"; setTimeout(go, 1500); } }, 300); } catch (e) { m.body += " [image attach failed]"; go(); } } else { go(); } } function deliver(m) { queue.push(m); pump(); }
function onMsg(m) {
  if (bbStale()) return; /* FIX: zombies ignore relay traffic */
  if (!m || !m.t) return;
  if (m.t === "deliver") deliver(m);
  else if (m.t === "inbox") qsay("@@FROM from=" + m.from + " id=" + m.id + "\n" + clean(m.text) + "\n@@END");
  else if (m.t === "info") qsay("@@FROM from=" + m.to + " id=" + m.id + " status=done" + String.fromCharCode(10) + clean(m.text) + String.fromCharCode(10) + "@@END"); else if (m.t === "error") say("@@FROM from=" + m.to + " id=" + m.id + " status=failed\n" + clean(m.reason) + "\n@@END");
}
var inq = [], draining = false;
function qsay(v) { inq.push(v); drain(); }
function drain() { if (draining || !inq.length) return; draining = true; var t = inq.shift(), n = 0; (function w() { if (ad.isGenerating() && n++ < 120) { setTimeout(w, 1000); return; } say(t); setTimeout(function () { draining = false; drain(); }, 4000); })(); }
var bbLast = 0, bbEl = null;
var bbq = [];
function bbSend(m) { bbq.push({ m: m, t: Date.now() }); bbFlush(); }
function bbFlush() { while (port && bbq.length) { var it = bbq.shift(); if (Date.now() - it.t > 30000) continue; try { port.postMessage(it.m); } catch (e) { port = null; bbq.unshift(it); return; } } }
var BBGEN = (root.BB = root.BB || {}).__genRelay = ((root.BB && root.BB.__genRelay) || 0) + 1; /* FIX: generation tag — a re-injected instance takes over from any zombie left behind by an extension reload */
function bbStale() { return (root.BB && root.BB.__genRelay) !== BBGEN; } /* FIX: true once a newer relay instance has booted in this page */
function bbAlive() { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } }
var bbRetry = null;
function bbRetryLater(ms) { if (bbRetry) return; bbRetry = setTimeout(function () { bbRetry = null; if (!bbStale()) connect(); }, ms || 2000); } /* FIX: one scheduled retry, never stacked */
function bbDead() { if (bbStale()) return true; if (bbAlive()) return false; bbRetryLater(5000); return true; } /* FIX: never reload the page any more — just keep retrying; the service worker re-injects a fresh relay when the extension restarts, so no F5 is needed */
function bbStandDown() { if (port) { try { port.disconnect(); } catch (e) {} port = null; } } /* FIX: release the old port when a newer instance takes over */
function connect() {
  if (bbStale()) { bbStandDown(); return; } /* FIX: zombies stand down */
  try { port = chrome.runtime.connect({ name: "bb-relay" }); } catch (e) { if (!bbDead()) bbRetryLater(2000); return; }
  if (bbRetry) { clearTimeout(bbRetry); bbRetry = null; }
  port.postMessage({ t: "hello", site: site }); port.onMessage.addListener(onMsg); bbFlush();
  port.onDisconnect.addListener(function () { void chrome.runtime.lastError; if (!bbStale()) { port = null; setTimeout(connect, 1000); } });
}
function scan() { bbLast = Date.now();
  if (bbStale()) { bbStandDown(); return; } /* FIX: zombie scan stops and releases its port */
  if (!key || !started || ad.isGenerating()) return;
  var ms = ad.assistantMessages(); if (!ms.length) return;
  var pres = BB.blocks(ms[ms.length - 1]);
  for (var i = 0; i < pres.length; i++) {
    var txt = BB.ptext(pres[i]) || ""; var kind = /^[ ]*@@(OPEN|CLOSE)/.exec(txt); if (kind) txt = txt.replace(/@@(OPEN|CLOSE)/, "@@TO"); kind = kind ? kind[1].toLowerCase() : "send"; if (!/^[ ]*@@TO/.test(txt)) continue;
    var id = hash(txt); if (handled[id]) continue; handled[id] = true;
    var p = parseTo(txt); if (!p) continue; p.kind = kind;
    banner("Claude wants to send to " + p.to + ":\n" + p.body.slice(0, 300), function () { bbSend({ t: p.kind, id: p.id, to: p.to, body: p.body }); }, function () { say("@@FROM from=" + p.to + " id=" + p.id + " status=denied\nuser denied\n@@END"); });
  }
}
var timer = null; function sched() { if (!timer) timer = setTimeout(function () { timer = null; scan(); }, 300); }
function begin(k) {
  if (bbStale()) return; /* FIX: zombies ignore session pushes */
  if (typeof k !== "string" || !k) return; key = k;
  if (!started) {
    ad.assistantMessages().forEach(function (el) { Array.prototype.forEach.call(BB.blocks(el), function (pr) { handled[hash(BB.ptext(pr) || "")] = true; }); });
    started = true; connect(); new MutationObserver(sched).observe(document.documentElement, { childList: true, subtree: true, characterData: true }); setInterval(scan, 1500);
  }
}
chrome.runtime.onMessage.addListener(function (m) { if (bbStale()) return; if (m && m.type === "bb:session") begin(m.key); });
chrome.runtime.sendMessage({ type: "bb:hello", site: site }, function (r) { void chrome.runtime.lastError; if (r && r.ok) begin(r.key); });
})(typeof globalThis !== "undefined" ? globalThis : this);
