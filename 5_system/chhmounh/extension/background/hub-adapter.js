(function () {
var api = self.BB && self.BB.hub, inst = null, handler = null;
if (api) {
api.bind = function (i) { inst = i; };
api.name = function () { return inst ? inst.describe().name : ""; };
api.connected = function () { return inst ? (inst.isConnected() || inst.describe().lastError === "") : false; };
api.forward = function (peer, pl) { return inst ? inst.msg(peer, pl.id, "r:hub:0", { t: "bbr", d: pl }) : false; };
api.on = function (fn) { handler = fn; };
api.take = function (m) { var p = m && m.kind === "send" ? m.payload : null; if (p && p.t === "bbr") { if (handler) handler(m.from, p.d); return true; } return false; };
}
})();
