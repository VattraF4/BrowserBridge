import sys
SIGS = [("png", bytes.fromhex("89504e470d0a1a0a")), ("zip", bytes.fromhex("504b0304")), ("pdf", b"%PDF-"), ("elf", bytes.fromhex("7f454c46")), ("gzip", bytes.fromhex("1f8b08")), ("rar", b"Rar!"), ("7z", bytes.fromhex("377abcaf271c")), ("jpeg", bytes.fromhex("ffd8ff")), ("iso9660", b"CD001"), ("udf-bea", b"BEA01"), ("udf-nsr", b"NSR0")]
def find(data):
    hits = []
    for name, sig in SIGS:
        i = data.find(sig)
        while i != -1:
            hits.append((i, name))
            i = data.find(sig, i + 1)
    return sorted(hits)
def selftest():
    d = b"xx" + bytes.fromhex("504b0304") + b"yy" + b"%PDF-1" + b"zz" + bytes.fromhex("504b0304")
    h = find(d)
    ok = h == [(2, "zip"), (8, "pdf"), (16, "zip")]
    ok = ok and find(b"nothing here") == []
    print("selftest", "PASS" if ok else "FAIL", h)
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 1:
        print("usage: carve.py FILE | --selftest")
        return 2
    for off, name in find(open(a[0], "rb").read()):
        print("%08x %s" % (off, name))
    return 0
sys.exit(main(sys.argv[1:]))
