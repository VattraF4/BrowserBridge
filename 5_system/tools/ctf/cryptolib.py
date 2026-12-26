#!/usr/bin/env python3
# cryptolib.py: rc4, tea, xtea, lcg_stream. Run with no args for the selftest.
M = 0xFFFFFFFF
D = 0x9E3779B9
def rc4(key, data):
    S = list(range(256)); j = 0
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) & 255
        S[i], S[j] = S[j], S[i]
    i = j = 0; out = bytearray()
    for b in data:
        i = (i + 1) & 255; j = (j + S[i]) & 255
        S[i], S[j] = S[j], S[i]
        out.append(b ^ S[(S[i] + S[j]) & 255])
    return bytes(out)
def tea_enc(v, k, rounds=32):
    v0, v1 = v; s = 0
    for _ in range(rounds):
        s = (s + D) & M
        v0 = (v0 + (((v1 << 4) + k[0]) ^ (v1 + s) ^ ((v1 >> 5) + k[1]))) & M
        v1 = (v1 + (((v0 << 4) + k[2]) ^ (v0 + s) ^ ((v0 >> 5) + k[3]))) & M
    return v0, v1
def tea_dec(v, k, rounds=32):
    v0, v1 = v; s = (D * rounds) & M
    for _ in range(rounds):
        v1 = (v1 - (((v0 << 4) + k[2]) ^ (v0 + s) ^ ((v0 >> 5) + k[3]))) & M
        v0 = (v0 - (((v1 << 4) + k[0]) ^ (v1 + s) ^ ((v1 >> 5) + k[1]))) & M
        s = (s - D) & M
    return v0, v1
def xtea_enc(v, k, rounds=32):
    v0, v1 = v; s = 0
    for _ in range(rounds):
        v0 = (v0 + ((((v1 << 4) ^ (v1 >> 5)) + v1) ^ (s + k[s & 3]))) & M
        s = (s + D) & M
        v1 = (v1 + ((((v0 << 4) ^ (v0 >> 5)) + v0) ^ (s + k[(s >> 11) & 3]))) & M
    return v0, v1
def xtea_dec(v, k, rounds=32):
    v0, v1 = v; s = (D * rounds) & M
    for _ in range(rounds):
        v1 = (v1 - ((((v0 << 4) ^ (v0 >> 5)) + v0) ^ (s + k[(s >> 11) & 3]))) & M
        s = (s - D) & M
        v0 = (v0 - ((((v1 << 4) ^ (v1 >> 5)) + v1) ^ (s + k[s & 3]))) & M
    return v0, v1
def lcg_stream(seed, a, c, m, n):
    out = []; x = seed
    for _ in range(n):
        x = (a * x + c) % m; out.append(x)
    return out
def selftest():
    ok = [True]
    def chk(name, got, want):
        good = got == want
        ok[0] = ok[0] and good
        print(("PASS " if good else "FAIL ") + name, "" if good else "got %r want %r" % (got, want))
    chk("rc4 vector", rc4(b"Key", b"Plaintext").hex(), "bbf316e8d940af0ad3")
    chk("tea zero vector", tea_enc((0, 0), (0, 0, 0, 0)), (0x41ea3a0a, 0x94baa940))
    chk("xtea zero vector", xtea_enc((0, 0), (0, 0, 0, 0)), (0xdee9d4d8, 0xf7131ed9))
    k = (1, 2, 3, 0xdeadbeef); v = (0x11223344, 0x55667788)
    chk("tea roundtrip", tea_dec(tea_enc(v, k), k), v)
    chk("xtea roundtrip", xtea_dec(xtea_enc(v, k), k), v)
    chk("rc4 roundtrip", rc4(b"abc", rc4(b"abc", b"hello")), b"hello")
    chk("lcg", lcg_stream(1, 5, 3, 16, 4), [8, 11, 10, 5])
    print("SELFTEST", "PASS" if ok[0] else "FAIL")
if __name__ == "__main__":
    selftest()
