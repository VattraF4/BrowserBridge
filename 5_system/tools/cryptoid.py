import sys, struct
SHA_H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
SHA_K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5]
DELTA = [0x9E3779B9]
AES_SBOX = bytes([0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76])
def find_words(data, words):
    hits = {}
    for w in words:
        for end in ("<", ">"):
            p = data.find(struct.pack(end + "I", w))
            if p >= 0:
                hits[w] = p
                break
    return hits
def scan(data):
    out = []
    h = find_words(data, SHA_H)
    k = find_words(data, SHA_K)
    if len(h) == 8:
        out.append("SHA256 init: all 8 H constants present (standard)")
    elif len(h) >= 5:
        miss = [hex(w) for w in SHA_H if w not in h]
        out.append("SHA256 init: MODIFIED, %d/8 present, missing %s, near 0x%x" % (len(h), miss, min(h.values())))
    if len(k) == 8:
        out.append("SHA256 K: first 8 round constants present")
    elif len(k) >= 5:
        out.append("SHA256 K: MODIFIED, %d/8 present, missing %s" % (len(k), [hex(w) for w in SHA_K if w not in k]))
    d = find_words(data, DELTA)
    if d:
        out.append("TEA/XTEA delta 0x9e3779b9 at 0x%x" % d[DELTA[0]])
    p = data.find(AES_SBOX)
    if p >= 0:
        out.append("AES S-box head at 0x%x" % p)
    return out
def near_pairs(data):
    out = []
    for nm, a, b in (("SHA256 H0", 0x6a09e667, 0xbb67ae85), ("SHA256 K0", 0x428a2f98, 0x71374491)):
        for e in ("<", ">"):
            ca = struct.pack(e + "I", a)
            nb = struct.pack(e + "I", b)
            i = data.find(nb)
            while i >= 4:
                w = data[i - 4:i]
                d = sum(1 for x, y in zip(w, ca) if x - y)
                if d == 1:
                    out.append("NEAR " + nm + " variant at " + hex(i - 4) + ": " + w.hex() + " vs std " + ca.hex() + " (1 byte differs, next const exact)")
                i = data.find(nb, i + 1)
    return out
def main(argv):
    if len(argv) < 2:
        print("usage: cryptoid.py FILE")
        return 2
    d = open(argv[1], "rb").read()
    r = scan(d) + near_pairs(d) + rc4_tables(d)
    print("\n".join(r) if r else "no crypto constants found")
    return 0
IDENT = bytes(range(256))
def rc4_tables(data, maxhits=5):
    out = []
    p = data.find(IDENT)
    if p >= 0:
        out.append("RC4/identity table 0..255 at 0x%x (lead, not proof)" % p)
    i = 0
    n = len(data) - 255
    while i < n and len(out) < maxhits:
        c = data[i:i + 256]
        if len(set(c)) == 256 and c != IDENT:
            out.append("256-byte permutation of 0..255 at 0x%x (lead: custom RC4/S-box, not proof)" % i)
            i += 256
        else:
            i += 1
    return out
def selftest():
    import tempfile, os
    h = b"".join(struct.pack("<I", w) for w in SHA_H)
    assert len(scan(h)) == 1 and "standard" in scan(h)[0]
    h2 = b"".join(struct.pack("<I", w) for w in SHA_H[:7]) + struct.pack("<I", 0xdeadbeef)
    assert any("MODIFIED" in x and "0x5be0cd19" in x for x in scan(h2)), scan(h2)
    assert any("delta" in x for x in scan(b"xx" + struct.pack("<I", 0x9E3779B9)))
    assert rc4_tables(b"a" + IDENT)[0].startswith("RC4/identity")
    perm = bytes((i * 7 + 3) % 256 for i in range(256))
    assert any("permutation" in x for x in rc4_tables(b"zz" + perm))
    assert scan(b"nothing here") == []
if "--selftest" in sys.argv:
    try:
        selftest()
        print("SELFTEST ok")
    except Exception as ex:
        print("SELFTEST FAIL", repr(ex))
        sys.exit(1)
    sys.exit(0)
if __name__ == "__main__":
    sys.exit(main(sys.argv))
