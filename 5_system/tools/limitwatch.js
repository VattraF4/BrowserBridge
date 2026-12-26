(function () {
  "use strict";
  try {
    var SCAN_MS = 5000;
    var REPEAT_MS = 60000;
    var RANK = { ok: 0, warn: 1, limit: 2 };
    var accepted = "ok";
    var acceptedNote = "";
    var candidate = "ok";
    var candidateCount = 0;
    var okCount = 0;
    var lastSent = 0;

    function excluded(el) {
      try {
        return !!el.closest('pre, code, [role="article"], [data-message-author-role]');
      } catch (e) {
        return true;
      }
    }

    function scan() {
      var worst = "ok";
      var note = "";
      var nodes = document.querySelectorAll("div,span,p,section,aside,header");
      for (var i = 0; i < nodes.length; i++) {
        var el = nodes[i];
        var text = (el.textContent || "").trim();
        if (!text || text.length >= 200) continue;
        if (excluded(el)) continue;
        var state = "ok";
        var m = /(\d{2,3})\s*(?:%|percent)\s+of your[^.]{0,30}limit used/i.exec(text);
        if (m) {
          var pct = parseInt(m[1], 10);
          if (pct >= 100) state = "limit";
          else if (pct >= 90) state = "warn";
        }
        if (state === "ok" &&
            (/usage limit reached/i.test(text) ||
             /you(?:'|\u2019)ve hit your[^.]{0,20}limit/i.test(text))) {
          state = "limit";
        }
        if (RANK[state] > RANK[worst]) {
          worst = state;
          note = text;
        } else if (state !== "ok" && state === worst && note.length > text.length) {
          note = text;
        }
      }
      return { state: worst, note: note };
    }

    function send(state, note) {
      try {
        chrome.runtime.sendMessage(
          { type: "bb:limit", state: state, note: String(note || "").slice(0, 120) },
          function () { void chrome.runtime.lastError; }
        );
        lastSent = Date.now();
      } catch (e) {}
    }

    function tick() {
      try {
        var r = scan();
        if (r.state === "ok") {
          candidate = "ok";
          candidateCount = 0;
          okCount++;
          if (accepted !== "ok" && okCount >= 3) {
            accepted = "ok";
            acceptedNote = "";
            send(accepted, "");
          }
        } else {
          okCount = 0;
          if (r.state === candidate) candidateCount++;
          else {
            candidate = r.state;
            candidateCount = 1;
          }
          if (candidateCount >= 2 && accepted !== candidate) {
            accepted = candidate;
            acceptedNote = r.note;
            send(accepted, acceptedNote);
          } else if (accepted !== "ok" && accepted === r.state) {
            acceptedNote = r.note;
          }
        }
        if (Date.now() - lastSent >= REPEAT_MS) {
          send(accepted, acceptedNote);
        }
      } catch (e) {}
    }

    setInterval(tick, SCAN_MS);
  } catch (e) {}
})();
