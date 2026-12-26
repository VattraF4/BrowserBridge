(function () {
  "use strict";
  try {
    function format(est, limit) {
      if (typeof est !== "number" || !isFinite(est) || est < 0) {
        est = 0;
      }
      if (typeof limit !== "number" || !isFinite(limit) || limit <= 0) {
        limit = 200000;
      }
      var pct = Math.floor(est * 100 / limit);
      var level;
      if (pct < 70) {
        level = "ok";
      } else if (pct < 85) {
        level = "warn";
      } else if (pct < 95) {
        level = "high";
      } else {
        level = "critical";
      }
      function k(n) {
        if (n < 1000) {
          return String(n);
        }
        var s = (n / 1000).toFixed(1);
        if (s.length > 2 && s.slice(-2) === ".0") {
          s = s.slice(0, -2);
        }
        return s + "k";
      }
      var text = "~" + k(est) + " / " + k(limit) + "  " + pct + "%  " + level;
      return { text: text, level: level, pct: pct };
    }

    if (typeof module !== "undefined" && module.exports) {
      module.exports = { format: format };
    }

    if (typeof document === "undefined") {
      return;
    }

    var host = null;
    var root = null;
    var badge = null;
    var label = null;
    var observer = null;
    var lastEst = 0;
    var lastLimit = 200000;
    var MYGEN = (globalThis.__genTokBadge = (globalThis.__genTokBadge || 0) + 1); /* FIX: generation tag — newest instance owns the badge */
    function stale() { return globalThis.__genTokBadge !== MYGEN; }
    try { var prevHost = document.getElementById("__bb_tok_badge_host__"); if (prevHost && prevHost.parentNode) prevHost.parentNode.removeChild(prevHost); } catch (e) {} /* FIX: drop the orphan badge left by a zombie instance */

    var cssText = [
      ".badge{display:inline-flex;align-items:center;gap:6px;padding:5px 9px;",
      "border-radius:999px;font:500 12px/1.2 system-ui,sans-serif;white-space:nowrap;",
      "pointer-events:none;color:#1f2937;background:rgba(255,255,255,.92);",
      "border:1px solid rgba(0,0,0,.12);box-shadow:0 1px 3px rgba(0,0,0,.12);",
      "--dot:#16a34a;transform:translateX(-50%)}",
      ".dot{width:8px;height:8px;border-radius:50%;background:var(--dot,#16a34a)}",
      '.badge[data-level="ok"]{--dot:#16a34a}',
      '.badge[data-level="warn"]{--dot:#d97706}',
      '.badge[data-level="high"]{--dot:#dc2626}',
      '.badge[data-level="critical"]{--dot:#7f1d1d}',
      "@media (prefers-color-scheme: dark){.badge{color:#e5e7eb;",
      "background:rgba(17,24,39,.92);border-color:rgba(255,255,255,.14)}}",
      "@media (max-width: 640px){.badge{font-size:11px;padding:4px 7px}}"
    ].join("");

    function onMut() {
      try {
        if (stale()) return; /* FIX: zombie observer stands down */
        if (host && !document.documentElement.contains(host)) {
          document.documentElement.appendChild(host);
        }
      } catch (e) {}
    }

    function create() {
      try {
        host = document.createElement("div");
        host.id = "__bb_tok_badge_host__";
        var st = host.style;
        st.position = "fixed";
        st.left = "50%";
        st.top = "56px";
        st.zIndex = "2147483000";
        st.width = "0";
        st.height = "0";
        st.pointerEvents = "none";
        root = host.attachShadow({ mode: "closed" });
        var style = document.createElement("style");
        style.textContent = cssText;
        root.appendChild(style);
        badge = document.createElement("div");
        badge.className = "badge";
        var dot = document.createElement("span");
        dot.className = "dot";
        label = document.createElement("span");
        label.className = "label";
        badge.appendChild(dot);
        badge.appendChild(label);
        root.appendChild(badge);
        document.documentElement.appendChild(host);
        observer = new MutationObserver(onMut);
        observer.observe(document.documentElement, { childList: true, subtree: false });
        return true;
      } catch (e) {
        host = null;
        root = null;
        badge = null;
        label = null;
        return false;
      }
    }

    globalThis.__tokBadge = function (est, limit) {
      try {
        lastEst = typeof est === "number" && isFinite(est) && est >= 0 ? est : 0;
        lastLimit = typeof limit === "number" && isFinite(limit) && limit > 0 ? limit : 200000;
        if (!badge) {
          if (!create()) {
            return;
          }
        }
        var r = format(lastEst, lastLimit);
        badge.dataset.level = r.level;
        label.textContent = r.text;
        badge.title = "Estimated reply tokens in this chat vs the 20k cap. Visible text only.";
      } catch (e) {}
    };
  } catch (e) {}
})();
