import sys
def dump(data, start=0, length=None):
    end = len(data) if length is None else min(len(data), start + length)
    out = []
    for i in range(start, end, 16):
        ch = data[i:min(i + 16, end)]
        h = " ".join("%02x" % b for b in ch)
        a = "".join(chr(b) if 32 <= b < 127 else "." for b in ch)
        out.append("%08x  %-47s  %s" % (i, h, a))
    return out
def selftest():
    d = bytes(range(32)) + b"ABC"
    l = dump(d, 0, None)
    ok = len(l) == 3 and l[0].startswith("00000000  00 01 02") and l[2].startswith("00000020  41 42 43") and l[2].endswith("ABC")
    ok = ok and dump(d, 16, 4)[0].startswith("00000010  10 11 12 13")
    ok = ok and dump(b"", 0, None) == []
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 1:
        print("usage: hexregion.py FILE [START] [LENGTH] | --selftest")
        return 2
    data = open(a[0], "rb").read()
    start = int(a[1], 0) if len(a) > 1 else 0
    length = int(a[2], 0) if len(a) > 2 else 256
    print("\n".join(dump(data, start, length)))
    return 0
sys.exit(main(sys.argv[1:]))
