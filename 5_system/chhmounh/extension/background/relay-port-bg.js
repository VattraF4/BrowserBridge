/* Browser Bridge relay: routes @@TO between AI tabs in this profile and, through the hub, in other profiles; @@OPEN and @@CLOSE summon and dismiss AI tabs. */
(function () {
"use strict";
var ports = [], sends = [], opened = {}, pend = {};
var URLS = { claude: "https://claude.ai/new", chatgpt: "https://chatgpt.com/", gemini: "https://gemini.google.com/app", perplexity: "https://www.perplexity.ai/", arena: "https://arena.ai/", zai: "https://chat.z.ai/", kimi: "https://www.kimi.com/", qwen: "https://chat.qwen.ai/", deepseek: "https://chat.deepseek.com/", grok: "https://grok.com/", manus: "https://manus.im/", mistral: "https://chat.mistral.ai/code" };
function hub() { var h = self.BB && self.BB.hub; return h && typeof h.name === "function" ? h : null; }
function me() { var h = hub(); return h ? String(h.name() || "").toLowerCase() : ""; }
function tabOf(p) { return p.sender && p.sender.tab ? p.sender.tab.id : null; }
function safe(p, m) { try { p.postMessage(m); } catch (e) {} }
function bySite(s, not) { return ports.filter(function (p) { return p.bbSite === s && tabOf(p) !== not; })[0] || null; }
function byTab(id) { return ports.filter(function (p) { return tabOf(p) === id; })[0] || null; }
function rateOk() { var n = Date.now(); sends = sends.filter(function (t) { return n - t < 300000; }); return true; }
function save() { try { chrome.storage.session.set({ "bbrelay.opened": opened }); } catch (e) {} }
try { chrome.storage.session.get("bbrelay.opened", function (r) { if (r && r["bbrelay.opened"]) opened = r["bbrelay.opened"]; }); } catch (e) {}
function split(s) { var a = String(s || "").toLowerCase().split("@"); return { site: a[0].replace(/[^a-z]/g, ""), peer: (a[1] || "").replace(/[^a-z0-9]/g, "") }; }
function answer(origin, msg) {
  if (typeof origin === "number") { var o = byTab(origin); if (o) safe(o, msg); return; }
  var m = /^r:([a-z0-9]+):([0-9]+)$/.exec(String(origin)); if (m && hub()) hub().forward(m[1], { kind: "back", id: msg.id, originTab: Number(m[2]), msg: msg });
}
function who(origin, site) { return typeof origin === "number" ? site : site + "@" + me(); }
function route(origin, fromLabel, m) {
  var tg = bySite(m.site, typeof origin === "number" ? origin : null);
  if (!tg) return answer(origin, { t: "error", id: m.id, to: who(origin, m.site), reason: "no open tab for " + m.site + " (tabs here: " + ports.map(function (p) { return (p.bbSite || "?") + ":" + tabOf(p); }).join(",") + ") - use @@OPEN to summon it" });
  if (!rateOk()) return answer(origin, { t: "error", id: m.id, to: who(origin, m.site), reason: "rate limit: 30 relay messages per 5 minutes" });
  safe(tg, { t: "deliver", id: m.id, from: fromLabel, origin: origin, body: m.body, img: m.img });
}
function doOpen(origin, id, site) {
  var u = URLS[site], w = who(origin, site);
  if (!u) return answer(origin, { t: "error", id: id, to: w, reason: "unknown site" });
  if (bySite(site, null)) return answer(origin, { t: "info", id: id, to: w, text: site + " is already open" });
  if (!rateOk()) return answer(origin, { t: "error", id: id, to: w, reason: "rate limit: 30 relay messages per 5 minutes" });
  chrome.windows.create({ url: u, focused: false, width: 1000, height: 760 }, function (win) {
    var tab = win && win.tabs && win.tabs[0]; if (!tab) return answer(origin, { t: "error", id: id, to: w, reason: "could not open a window" });
    opened[tab.id] = site; save(); var n = 0;
    var iv = setInterval(function () { var p = bySite(site, null); if (p || ++n > 45) { clearInterval(iv); answer(origin, p ? { t: "info", id: id, to: w, text: site + " is open and ready" } : { t: "error", id: id, to: w, reason: site + " opened but did not respond in 45 s (not logged in?)" }); } }, 1000);
  });
}
function doClose(origin, id, site) {
  var w = who(origin, site), p = bySite(site, null);
  if (!p) return answer(origin, { t: "info", id: id, to: w, text: site + " is not open" });
  var tid = tabOf(p); if (!opened[tid]) return answer(origin, { t: "error", id: id, to: w, reason: site + " was not opened by Browser Bridge, so I will not close it" });
  chrome.tabs.remove(tid, function () { void chrome.runtime.lastError; delete opened[tid]; save(); answer(origin, { t: "info", id: id, to: w, text: site + " closed" }); });
}
chrome.runtime.onConnect.addListener(function (p) {
  if (p.name !== "bb-relay" || !p.sender || !p.sender.tab) return;
  ports.push(p);
  p.onDisconnect.addListener(function () { var i = ports.indexOf(p); if (i >= 0) ports.splice(i, 1); });
  p.onMessage.addListener(function (m) {
    if (!m || typeof m.t !== "string") return;
    if (m.t === "hello") { p.bbSite = String(m.site || ""); return; }
    var tab = tabOf(p), id = String(m.id || "");
    if (m.t === "send" || m.t === "open" || m.t === "close") {
      var a = split(m.to), h = hub(), to = String(m.to || "");
      if (!a.site) return safe(p, { t: "error", id: id, to: to, reason: "bad address" });
      if (a.peer && a.peer !== me()) {
        if (!h || !h.connected()) return safe(p, { t: "error", id: id, to: to, reason: "hub not connected: set the profile name and token in the popup and start hub.py" });
        if (!rateOk()) return safe(p, { t: "error", id: id, to: to, reason: "rate limit: 30 relay messages per 5 minutes" });
        pend[id] = tab;
        h.forward(a.peer, { kind: m.t, id: id, site: a.site, body: String(m.body || "").slice(0, 50000), from: p.bbSite + "@" + me(), originTab: tab });
        return;
      }
      if (m.t === "send") return route(tab, p.bbSite, { site: a.site, id: id, body: String(m.body || "").slice(0, 50000) });
      if (m.t === "open") return doOpen(tab, id, a.site);
      return doClose(tab, id, a.site);
    }
    if (m.t === "reply") answer(m.origin, { t: "inbox", id: id, from: typeof m.origin === "number" ? p.bbSite : p.bbSite + "@" + me(), text: String(m.text || "").slice(0, 50000) });
  });
});
if (hub()) hub().on(function (from, pl) {
  if (!pl) return;
  if (pl.kind === "nopeer") { var t = pend[pl.id], o = t != null ? byTab(t) : null; if (o) safe(o, { t: "error", id: pl.id, to: pl.to, reason: "no profile named " + pl.to + " is connected to the hub" }); return; }
  if (pl.kind === "busy") { var tb = pend[pl.id]; if (tb) { var ob = byTab(tb); if (ob) safe(ob, { t: "error", id: pl.id, to: pl.to, reason: pl.to + " is busy: its queue is full, try again later" }); } return; }
  if (pl.kind === "ack") return;
  if (pl.kind === "back") { var b = byTab(pl.originTab); if (b) safe(b, pl.msg); return; }
  var origin = "r:" + from + ":" + Number(pl.originTab || 0), site = split(pl.site).site, id = String(pl.id || "");
  if (pl.kind === "send") route(origin, String(pl.from || ""), { site: site, id: id, body: String(pl.body || "").slice(0, 1500000), img: pl.img });
  else if (pl.kind === "open") doOpen(origin, id, site);
  else if (pl.kind === "close") doClose(origin, id, site);
});
})();
