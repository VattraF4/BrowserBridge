import sys, math, collections
def entropy(b):
    if not b:
        return 0.0
    c = collections.Counter(b)
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values())
def scan(data, block=256):
    return [(i, entropy(data[i:i + block])) for i in range(0, len(data), block)]
def selftest():
    ok = entropy(b"") == 0.0 and entropy(b"aaaa") == 0.0
    ok = ok and abs(entropy(bytes(range(256))) - 8.0) < 1e-9 and abs(entropy(b"ab") - 1.0) < 1e-9
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 1:
        print("usage: entropy.py FILE [BLOCK] | --selftest")
        return 2
    data = open(a[0], "rb").read()
    block = int(a[1]) if len(a) > 1 else 256
    for off, e in scan(data, block):
        print("%08x %.3f" % (off, e))
    return 0
sys.exit(main(sys.argv[1:]))
