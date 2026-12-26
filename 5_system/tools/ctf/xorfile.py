import sys, os
def xor(data, key):
    if not key:
        raise ValueError("empty key")
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))
def selftest():
    k = bytes.fromhex("8b8f92")
    ok = xor(bytes.fromhex("0001"), bytes.fromhex("ff")) == bytes.fromhex("fffe")
    ok = ok and xor(xor(b"hello world", k), k) == b"hello world"
    ok = ok and xor(b"AB", bytes.fromhex("010203")) == bytes.fromhex("4040")
    ok = ok and xor(b"", k) == b""
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1
def main(a):
    if a == ["--selftest"]:
        return selftest()
    if len(a) < 2:
        print("usage: xorfile.py FILE KEYHEX [OUT] | --selftest")
        return 2
    out = xor(open(a[0], "rb").read(), bytes.fromhex(a[1]))
    if len(a) > 2:
        if os.path.exists(a[2]):
            print("refusing, output exists")
            return 1
        open(a[2], "wb").write(out)
        print("wrote", len(out))
    else:
        print(out[:64].hex())
    return 0
sys.exit(main(sys.argv[1:]))
