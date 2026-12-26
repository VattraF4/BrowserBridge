var EXTS = ["py", "js", "ts", "json", "txt", "md", "html", "css", "sh", "rs", "go", "c", "h", "cpp", "java", "toml", "yaml", "yml", "csv"];

function isLetter(c) {
  return (c >= "a" && c <= "z") || (c >= "A" && c <= "Z");
}

function isDigit(c) {
  return c >= "0" && c <= "9";
}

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

function parseHeader(line) {
  if (typeof line !== "string") return null;
  var parts = line.split(" ");
  if (parts.length !== 5) return null;
  if (parts[0] !== "@@FILE") return null;
  var names = ["key=", "id=", "path=", "overwrite="];
  var vals = [];
  for (var i = 0; i < 4; i++) {
    var part = parts[i + 1];
    if (part.indexOf(names[i]) !== 0) return null;
    var v = part.slice(names[i].length);
    if (v.length === 0) return null;
    vals.push(v);
  }
  for (var j = 0; j < vals[1].length; j++) {
    if (!isDigit(vals[1][j])) return null;
  }
  if (vals[3] !== "yes" && vals[3] !== "no") return null;
  return { key: vals[0], id: vals[1], path: vals[2], overwrite: vals[3] === "yes" };
}

function tooBig(s) {
  return s.length > 200000;
}

if (typeof module !== "undefined") module.exports = { validPath, parseHeader, tooBig };