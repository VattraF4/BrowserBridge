import sys, struct
SIG = bytes.fromhex("504b0304")
def parse(data):
    out = []
    i = data.find(SIG)
    while i != -1:
        if i + 30 <= len(data):
            ver, flg, meth, mt, md, crc, csz, usz, nl, el = struct.unpack("<HHHHHIIIHH", data[i + 4:i + 30])
            name = data[i + 30:i + 30 + nl].decode("latin-1")
            out.append(dict(off=i, flags=flg, method=meth, crc=crc, csize=csz, usize=usz, name=name, enc=bool(flg & 1)))
        i = data.find(SIG, i + 1)
    return out
def selftest():
    name = b"a.txt"
    hdr = SIG + struct.pack("<HHHHHIIIHH", 20, 1, 2, 0, 0, 0x12345678, 10, 18, len(name), 0) + name
    d = b"junk" + hdr + b"x" * 10
    r = parse(d)
    ok = len(r) == 1 and r[0]["off"] == 4 and r[0]["name"] == "a.txt" and r[0]["method"] == 2
    ok = ok and r[0]["enc"] and r[0]["crc"] == 0x12345678 and r[0]["csize"] == 10 and r[0]["usize"] == 18
    ok = ok and parse(b"no zip here") == []
    print("selftest", "PASS" if ok else "FAIL", r)
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 1:
        print("usage: zipinfo.py FILE | --selftest")
        return 2
    for e in parse(open(a[0], "rb").read()):
        print("%08x flags=%04x method=%d crc=%08x csize=%d usize=%d enc=%s %s" % (e["off"], e["flags"], e["method"], e["crc"], e["csize"], e["usize"], e["enc"], e["name"]))
    return 0
sys.exit(main(sys.argv[1:]))
