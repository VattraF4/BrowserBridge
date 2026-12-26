var FA_HEAD = String.fromCharCode(64, 64) + "FILE";
var EXTS = ["py", "js", "ts", "json", "txt", "md", "html", "css", "sh", "rs", "go", "c", "h", "cpp", "java", "toml", "yaml", "yml", "csv"];
function isLetter(c) { return (c >= "a" && c <= "z") || (c >= "A" && c <= "Z"); }
function isDigit(c) { return c >= "0" && c <= "9"; }
function validPath(p) {
  if (typeof p !== "string") return false;
  if (p.length < 1 || p.length > 151) return false;
  if (!isLetter(p[0]) && !isDigit(p[0])) return false;
  for (var i = 0; i < p.length; i++) {
    var c = p[i];
    if (!isLetter(c) && !isDigit(c) && c !== "." && c !== "_" && c !== "-" && c !== "/") return false;
  }
  if (p.indexOf("..") !== -1) return false;
  if (p.indexOf("//") !== -1) return false;
  if (p[0] === "/" || p[p.length - 1] === "/") return false;
  var dot = p.lastIndexOf(".");
  if (dot === -1) return false;
  var ext = p.slice(dot + 1).toLowerCase();
  return EXTS.indexOf(ext) !== -1;
}
function parseHeaderSpecialist(line) {
  if (typeof line !== "string") return null;
  var parts = line.split(" ");
  if (parts.length !== 4) return null;
  if (parts[0] !== FA_HEAD) return null;
  var names = ["id=", "path=", "overwrite="];
  var vals = [];
  for (var i = 0; i < 3; i++) {
    var part = parts[i + 1];
    if (part.indexOf(names[i]) !== 0) return null;
    var v = part.slice(names[i].length);
    if (v.length === 0) return null;
    vals.push(v);
  }
  for (var j = 0; j < vals[0].length; j++) {
    if (!isDigit(vals[0][j])) return null;
  }
  if (vals[2] !== "yes" && vals[2] !== "no") return null;
  return { id: vals[0], path: vals[1], overwrite: vals[2] === "yes" };
}
function tooBig(s) {
  return s.length > 1000000;
}
if (typeof module !== "undefined") module.exports = { validPath: validPath, parseHeaderSpecialist: parseHeaderSpecialist, tooBig: tooBig, FA_HEAD: FA_HEAD };
