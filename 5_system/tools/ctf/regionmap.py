import sys, math, collections
SIGS = [("png", bytes.fromhex("89504e470d0a1a0a")), ("zip", bytes.fromhex("504b0304")), ("pdf", b"%PDF-"), ("elf", bytes.fromhex("7f454c46")), ("gzip", bytes.fromhex("1f8b08")), ("jpeg", bytes.fromhex("ffd8ff")), ("iso9660", b"CD001"), ("udf-bea", b"BEA01")]
def ent(b):
    if not b:
        return 0.0
    c = collections.Counter(b)
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values())
def kind(e):
    return "empty" if e < 0.5 else "text" if e < 5.0 else "mixed" if e < 7.2 else "packed"
def regions(data, block=4096):
    hits = sorted((data.find(s, i), n) for n, s in SIGS for i in [0])
    marks = []
    for n, s in SIGS:
        i = data.find(s)
        while i != -1:
            marks.append((i, n))
            i = data.find(s, i + 1)
    marks.sort()
    out = []
    for i in range(0, len(data), block):
        e = ent(data[i:i + block])
        sig = [n for o, n in marks if i <= o < i + block]
        out.append((i, min(i + block, len(data)), e, kind(e), sig))
    return out
def selftest():
    d = bytes(4096) + bytes(range(256)) * 16 + b"PK" + bytes.fromhex("0304") + bytes(100)
    r = regions(d, 4096)
    ok = len(r) == 3 and r[0][3] == "empty" and r[1][3] == "packed" and r[1][4] == []
    ok = ok and r[2][4] == ["zip"] and r[0][0] == 0 and r[2][1] == len(d)
    ok = ok and regions(b"", 4096) == []
    print("selftest", "PASS" if ok else "FAIL", [(x[0], x[3], x[4]) for x in r])
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 1:
        print("usage: regionmap.py FILE [BLOCK] | --selftest")
        return 2
    for s, e, en, k, sg in regions(open(a[0], "rb").read(), int(a[1]) if len(a) > 1 else 4096):
        print("%08x-%08x ent=%.2f %-6s %s" % (s, e, en, k, ",".join(sg)))
    return 0
sys.exit(main(sys.argv[1:]))
