import sys, os, tempfile, shutil
ROOT = os.path.join(os.path.expanduser("~"), "Claude", "2_security", "cases")
def path(case, root):
    return os.path.join(root, case, "facts.tsv")
def load(case, root=ROOT):
    p = path(case, root)
    if not os.path.exists(p):
        return []
    rows = []
    for line in open(p, encoding="utf-8").read().splitlines():
        f = line.split("\t")
        if len(f) == 6:
            rows.append(dict(id=f[0], tag=f[1], parent=f[2], text=f[3], proof=f[4], control=f[5]))
    return rows
def add(case, text, proof="", guess=False, parent="", negative=False, control="", root=ROOT):
    if not text.strip():
        raise ValueError("empty text")
    if not guess and not proof.strip():
        raise ValueError("refused: needs PROOF or GUESS tag")
    if negative and not guess and not control.strip():
        raise ValueError("refused: negative result needs a CONTROL (checker accepted a known-good input)")
    rows = load(case, root)
    tag = "GUESS" if guess else "PROOF"
    if parent:
        par = [r for r in rows if r["id"] == parent]
        if not par:
            raise ValueError("unknown parent " + parent)
        if par[0]["tag"] == "GUESS":
            tag = "GUESS"
    nid = "F%03d" % (len(rows) + 1)
    os.makedirs(os.path.dirname(path(case, root)), exist_ok=True)
    clean = lambda s: " ".join(s.split())
    with open(path(case, root), "a", encoding="utf-8") as fh:
        fh.write("\t".join([nid, tag, parent, clean(text), clean(proof), clean(control)]) + "\n")
    return nid, tag
def selftest():
    root = tempfile.mkdtemp()
    ok = True
    try:
        def refused(**k):
            try:
                add("t", root=root, **k)
                return False
            except ValueError:
                return True
        ok = ok and refused(text="x")
        ok = ok and refused(text="no", proof="ran it", negative=True)
        a = add("t", "seen A", proof="cmd1", root=root)
        g = add("t", "maybe B", guess=True, root=root)
        c = add("t", "built on B", proof="cmd2", parent=g[0], root=root)
        d = add("t", "no match", proof="cmd3", negative=True, control="known-good ok", root=root)
        ok = ok and a == ("F001", "PROOF") and g == ("F002", "GUESS") and c == ("F003", "GUESS") and d[1] == "PROOF"
        ok = ok and refused(text="y", proof="p", parent="F099")
        ok = ok and len(load("t", root)) == 4 and load("none", root) == []
    finally:
        shutil.rmtree(root)
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) >= 2 and a[0] == "list":
        for r in load(a[1]):
            print(r["id"], r["tag"], r["text"], "| proof:", r["proof"], "| control:", r["control"] or "-", "| from:", r["parent"] or "-")
        return 0
    if len(a) >= 3 and a[0] == "add":
        o = a[3:]
        g = lambda k: o[o.index(k) + 1] if k in o and o.index(k) + 1 < len(o) else ""
        try:
            print(*add(a[1], a[2], proof=g("--proof"), guess="--guess" in o, parent=g("--from"), negative="--negative" in o, control=g("--control")))
        except ValueError as e:
            print(e)
            return 1
        return 0
    print("usage: facts.py add CASE TEXT [--proof P] [--guess] [--from ID] [--negative --control C] | list CASE | --selftest")
    return 2
sys.exit(main(sys.argv[1:]))
