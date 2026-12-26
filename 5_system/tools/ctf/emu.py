#!/usr/bin/env python3
# emu.py BIN ADDR [s:TEXT|i:NUM ...] [hook:ADDR=strlen|ret0|ret1 ...]  x86-64 ELF function emulator. No args = selftest. ADDR = Ghidra address (base 0x100000).
import sys, struct, os
from unicorn import *
from unicorn.x86_const import *
M = 0xFFFFFFFF
PATCH = {"strlen": bytes.fromhex("31c0803c0700740548ffc0ebf5c3"), "ret0": bytes.fromhex("31c0c3"), "ret1": bytes.fromhex("b801000000c3")}
def load(uc, d, base=0x100000):
    po = struct.unpack_from("<Q", d, 0x20)[0]
    es, n = struct.unpack_from("<HH", d, 0x36)
    for i in range(n):
        t, fl, off, va, pa, fs, ms, al = struct.unpack_from("<IIQQQQQQ", d, po + i * es)
        if t != 1:
            continue
        for pg in range((base + va) & ~0xfff, base + va + ms + 0xfff, 0x1000):
            try:
                uc.mem_map(pg, 0x1000)
            except UcError:
                pass
        uc.mem_write(base + va, d[off:off + fs])
def emu(d, addr, args=(), hooks=(), maxins=2000000):
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    load(uc, d)
    uc.mem_map(0x7000000, 0x100000)
    uc.mem_map(0x9000000, 0x10000)
    for a, h in hooks:
        uc.mem_write(a, PATCH[h])
    regs = [UC_X86_REG_RDI, UC_X86_REG_RSI, UC_X86_REG_RDX, UC_X86_REG_RCX, UC_X86_REG_R8, UC_X86_REG_R9]
    p = 0x9000000
    for r, v in zip(regs, args):
        if isinstance(v, bytes):
            n = len(v) + 1
            uc.mem_write(p, v + b"\0")
            v = p
            p += (n + 15) & ~15
        uc.reg_write(r, v)
    rsp = 0x7080000
    uc.mem_write(rsp, struct.pack("<Q", 0x9008000))
    uc.reg_write(UC_X86_REG_RSP, rsp)
    uc.emu_start(addr, 0x9008000, count=maxins)
    return uc.reg_read(UC_X86_REG_RAX)
def ref(s):
    K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5]
    x = K[0]
    for i, c in enumerate(s):
        x = ((x * 31 + c) & M) ^ K[i & 3]
    return int(x == 0x1234)
def selftest():
    d = open(os.path.expanduser("~/Claude/5_system/tools/ghidra/test/t"), "rb").read()
    ok = True
    r = emu(d, 0x101040, [b"hello"], [(0x101040, "strlen")])
    print("PASS" if r == 5 else "FAIL", "patched strlen", r)
    ok = ok and r == 5
    for s in [b"abc", b"", b"flag{test}", b"Xz}- 0"]:
        g = emu(d, 0x101149, [s], [(0x101040, "strlen")]) & 0xff
        print("PASS" if g == ref(s) else "FAIL", "check", s, g, ref(s))
        ok = ok and g == ref(s)
    print("SELFTEST", "PASS" if ok else "FAIL")
if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        selftest()
    else:
        args = []
        hooks = []
        for x in a[2:]:
            if x.startswith("s:"):
                args.append(x[2:].encode())
            elif x.startswith("i:"):
                args.append(int(x[2:], 0))
            elif x.startswith("hook:"):
                k, v = x[5:].split("=")
                hooks.append((int(k, 0), v))
        r = emu(open(a[0], "rb").read(), int(a[1], 0), args, hooks)
        print("RAX=0x%x (%d)" % (r, r))
