(function () {
  "use strict";
  try {
    function estimate(text) {
      var total = 0;
      var run = 0;
      for (var i = 0; i < text.length; i += 1) {
        var code = text.charCodeAt(i);
        var isWord = (
          (code >= 65 && code <= 90) ||
          (code >= 97 && code <= 122) ||
          (code >= 48 && code <= 57) ||
          code === 95
        );
        if (isWord) {
          run += 1;
          continue;
        }
        if (run > 0) {
          total += Math.ceil(run / 4);
          run = 0;
        }
        if (code > 127) {
          total += 1;
        } else if (code === 32 || code === 9 || code === 10 || code === 11 || code === 12 || code === 13) {
          total += 0;
        } else {
          total += 1;
        }
      }
      if (run > 0) {
        total += Math.ceil(run / 4);
      }
      return total;
    }

    if (typeof module !== "undefined" && module.exports) {
      module.exports = { estimate: estimate };
    }

    if (typeof document === "undefined" || typeof chrome === "undefined") {
      return;
    }

    var USER = "[data-testid='user-message'], div.font-user-message";
    var ASSISTANT = "div.font-claude-message, [data-testid='assistant-message']";
    var SEL = USER + "," + ASSISTANT;
    var lastSent = 0;
    var lastTime = 0;
    var MYGEN = (globalThis.__genTok = (globalThis.__genTok || 0) + 1); /* FIX: generation tag — no double counting after re-injection */
    function stale() { return globalThis.__genTok !== MYGEN; }

    function shouldSend(total, now) {
      if (now - lastTime >= 60000) {
        return true;
      }
      if (lastSent === 0) {
        return total !== 0;
      }
      return Math.abs(total - lastSent) >= lastSent * 0.01;
    }

    function tick() {
      if (stale()) return; /* FIX: zombie stands down */
      var nodes = document.querySelectorAll(SEL);
      var total = 0;
      var msgs = 0;
      for (var i = 0; i < nodes.length; i += 1) {
        var el = nodes[i];
        if (el.matches(USER)) { continue; } var parent = el.parentElement;
        if (parent && parent.closest(SEL)) {
          continue;
        }
        var pres = el.querySelectorAll("pre"); for (var pi = 0; pi < pres.length; pi += 1) { if (pres[pi].parentElement && pres[pi].parentElement.closest("pre")) { continue; } var pt = (pres[pi].textContent || "").trim(); if (/^@{2}(RUN|TO|OPEN) /.test(pt)) { total += estimate(pt); } }
        msgs += 1;
      }
      if (msgs === 0 && !(lastSent > 0)) {
        return;
      }
      try { if (typeof globalThis.__tokBadge === "function") globalThis.__tokBadge(total, 20000); } catch (be) {}
      var gen = !!document.querySelector(
        "button[aria-label='Stop response'], button[aria-label='Stop generating'], [data-is-streaming='true']"
      );
      var now = Date.now();
      if (!shouldSend(total, now)) {
        return;
      }
      try {
        chrome.runtime.sendMessage(
          { type: "bb:tok", est: total, msgs: msgs, gen: gen },
          function () {
            void chrome.runtime.lastError;
          }
        );
      } catch (sendErr) {
        void sendErr;
      }
      lastSent = total;
      lastTime = now;
    }

    var tokIv = setInterval(function () { if (stale()) { clearInterval(tokIv); return; } tick(); }, 5000); /* FIX: newer instance clears the old loop */
  } catch (err) {
    void err;
  }
})();
