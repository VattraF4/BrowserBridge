var DQ = String.fromCharCode(34);
var SQ = String.fromCharCode(39);
var CHUNK = 12000;
function dq(s) { return s.split("~").join(DQ); }
function pathAllowed(path, folders) {
  if (!folders) folders = ["specialists/"];
  for (var i = 0; i < folders.length; i++) {
    var f = folders[i];
    if (f.length > 1 && f[f.length - 1] === "/" && path.indexOf(f) === 0) return true;
  }
  return false;
}
function toB64(s) { if (typeof Buffer !== "undefined") return Buffer.from(s, "utf8").toString("base64"); return btoa(unescape(encodeURIComponent(s))); }
function byteLen(s) { if (typeof Buffer !== "undefined") return Buffer.byteLength(s, "utf8"); return new TextEncoder().encode(s).length; }
function splitChunks(b64) { var out = []; for (var i = 0; i < b64.length; i += CHUNK) out.push(b64.slice(i, i + CHUNK)); if (out.length === 0) out.push(""); return out; }
function okChars(p) { if (typeof p !== "string" || p.length === 0) return false; for (var i = 0; i < p.length; i++) { var c = p[i]; if (!((c >= "a" && c <= "z") || (c >= "A" && c <= "Z") || (c >= "0" && c <= "9") || c === "." || c === "_" || c === "-" || c === "/")) return false; } return true; }
function isSha(s) { if (typeof s !== "string" || s.length !== 64) return false; for (var i = 0; i < 64; i++) { if ("0123456789abcdef".indexOf(s[i]) === -1) return false; } return true; }
function pre(path, ow) {
  var s = "D=~$HOME/Claude~; P=~" + path + "~; F=~$D/$P~; W=~$D/scope/file-whitelist.txt~; ok=0; bad=0; ";
  s += "if [ -f ~$W~ ]; then while IFS= read -r l || [ -n ~$l~ ]; do case ~$l~ in */) [ ~${P#~$l~}~ != ~$P~ ] && ok=1;; esac; done < ~$W~; else case ~$P~ in specialists/*) ok=1;; esac; fi; ";
  s += "[ -L ~$F~ ] && bad=1; [ -L ~$F.part~ ] && bad=1; p=~$(dirname ~$F~)~; while [ ~$p~ != ~$D~ ] && [ ~$p~ != / ]; do [ -L ~$p~ ] && bad=1; p=~$(dirname ~$p~)~; done; ";
  if (!ow) s += "[ -e ~$F~ ] && bad=2; ";
  return dq(s);
}
function chunkCmd(path, b64, idx, total, ow, sha, size) {
  var s = "( echo " + dq("~file: " + path + " " + size + " bytes, chunk " + (idx + 1) + "/" + total + "~") + "; " + pre(path, ow);
  s += dq("[ $ok = 1 ] || { echo ~refused: not in whitelist~; exit 1; }; [ $bad = 0 ] || { echo ~refused: symlink or exists~; exit 1; }; mkdir -p ~$(dirname ~$F~)~; ");
  s += "echo " + SQ + b64 + SQ + " | base64 -d " + (idx === 0 ? ">" : ">>") + " " + dq("~$F.part~");
  if (idx < total - 1) {
    s += dq(" && echo ~chunk " + (idx + 1) + "/" + total + " ok~");
  } else {
    s += dq(" && H=$(sha256sum < ~$F.part~ | cut -d~ ~ -f1); N=$(wc -c < ~$F.part~); if [ ~$H~ = ~" + sha + "~ ]; then mv " + (ow ? "-f" : "-n") + " ~$F.part~ ~$F~ && echo ~saved " + path + " $N bytes OK~; else echo ~MISMATCH " + path + "~; fi");
  }
  return s + " )";
}
function buildChunks(path, content, ow, sha) {
  if (!okChars(path) || !isSha(sha)) return null;
  var chunks = splitChunks(toB64(content));
  var size = byteLen(content);
  var out = [];
  for (var i = 0; i < chunks.length; i++) out.push(chunkCmd(path, chunks[i], i, chunks.length, ow, sha, size));
  return out;
}
if (typeof module !== "undefined") module.exports = { pathAllowed: pathAllowed, toB64: toB64, byteLen: byteLen, splitChunks: splitChunks, buildChunks: buildChunks, chunkCmd: chunkCmd, CHUNK: CHUNK };
