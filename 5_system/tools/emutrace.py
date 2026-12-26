import sys, struct
from unicorn import *
from unicorn import x86_const as X
from unicorn import arm64_const as A
def regmap(arch):
    if arch == "x64":
        n = ["rax","rbx","rcx","rdx","rsi","rdi","rbp","rsp","r8","r9","r10","r11","r12","r13","r14","r15","rip"]
        return dict((r, getattr(X, "UC_X86_REG_" + r.upper())) for r in n)
    m = dict(("x%d" % i, getattr(A, "UC_ARM64_REG_X%d" % i)) for i in range(31))
    m["sp"] = A.UC_ARM64_REG_SP
    m["pc"] = A.UC_ARM64_REG_PC
    return m
def run(arch, code, base=0x100000, entry=None, regs=None, maxins=100000, trace=False, dump=()):
    rm = regmap(arch)
    uc = Uc(UC_ARCH_X86, UC_MODE_64) if arch == "x64" else Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    size = max(0x1000, (len(code) + 0xfff) // 0x1000 * 0x1000)
    uc.mem_map(base, size)
    uc.mem_write(base, code)
    uc.mem_map(0x7000000, 0x100000)
    uc.mem_map(0x9000000, 0x10000)
    stop = base + len(code)
    sp = 0x7080000
    if arch == "x64":
        sp -= 8
        uc.mem_write(sp, struct.pack("<Q", stop))
        uc.reg_write(X.UC_X86_REG_RSP, sp)
    else:
        uc.reg_write(A.UC_ARM64_REG_SP, sp)
        uc.reg_write(A.UC_ARM64_REG_X30, stop)
    for k, v in (regs or {}).items():
        uc.reg_write(rm[k], v)
    out = bytearray()
    tr = []
    if trace:
        def th(u, a, s, d):
            if len(tr) < 2000:
                tr.append((a, bytes(u.mem_read(a, s)).hex()))
        uc.hook_add(UC_HOOK_CODE, th)
    def sysx(u, d):
        n = u.reg_read(X.UC_X86_REG_RAX)
        if n == 1:
            p = u.reg_read(X.UC_X86_REG_RSI)
            c = u.reg_read(X.UC_X86_REG_RDX)
            out.extend(u.mem_read(p, c))
            u.reg_write(X.UC_X86_REG_RAX, c)
        elif n in (60, 231):
            u.emu_stop()
    def sysa(u, intno, d):
        n = u.reg_read(A.UC_ARM64_REG_X8)
        if n == 64:
            p = u.reg_read(A.UC_ARM64_REG_X1)
            c = u.reg_read(A.UC_ARM64_REG_X2)
            out.extend(u.mem_read(p, c))
            u.reg_write(A.UC_ARM64_REG_X0, c)
        elif n in (93, 94):
            u.emu_stop()
    if arch == "x64":
        uc.hook_add(UC_HOOK_INSN, sysx, None, 1, 0, X.UC_X86_INS_SYSCALL)
    else:
        uc.hook_add(UC_HOOK_INTR, sysa)
    crash = None
    try:
        uc.emu_start(entry or base, stop, count=maxins)
    except UcError as e:
        crash = str(e)
    res = dict((k, uc.reg_read(v)) for k, v in rm.items())
    mems = []
    for a, l in dump:
        try:
            mems.append((a, bytes(uc.mem_read(a, l)).hex()))
        except UcError:
            mems.append((a, "unmapped"))
    return {"regs": res, "crash": crash, "out": bytes(out), "trace": tr, "mem": mems}
def selftest():
    r = run("x64", bytes.fromhex("89f883c005c3"), regs={"rdi": 10})
    assert r["regs"]["rax"] == 15 and r["crash"] is None, r
    r = run("arm64", bytes.fromhex("00140091c0035fd6"), regs={"x0": 10})
    assert r["regs"]["x0"] == 15 and r["crash"] is None, r
    r = run("arm64", bytes.fromhex("200040f9c0035fd6"), regs={"x1": 0x50000000})
    assert r["crash"] is not None, r
    r = run("x64", bytes.fromhex("b83c0000000f05"), trace=True)
    assert r["crash"] is None and len(r["trace"]) >= 2, r
def main(argv):
    a = argv[1:]
    if len(a) < 2:
        print("usage: emutrace.py x64|arm64 hex:HEX|FILE [--off N] [--len N] [--entry A] [--reg k=v] [--max N] [--trace] [--mem A:L]")
        return 2
    arch, src = a[0], a[1]
    o = {"off": 0, "len": None, "entry": None, "max": 100000}
    regs = {}
    dump = []
    tr = False
    i = 2
    while i < len(a):
        k = a[i]
        if k == "--trace":
            tr = True
        elif k == "--reg":
            i += 1
            n, v = a[i].split("=")
            regs[n] = int(v, 0)
        elif k == "--mem":
            i += 1
            x, y = a[i].split(":")
            dump.append((int(x, 0), int(y, 0)))
        elif k in ("--off", "--len", "--entry", "--max"):
            i += 1
            o[k[2:]] = int(a[i], 0)
        i += 1
    code = bytes.fromhex(src[4:]) if src.startswith("hex:") else open(src, "rb").read()
    code = code[o["off"]:(o["off"] + o["len"]) if o["len"] else None]
    r = run(arch, code, entry=o["entry"], regs=regs, maxins=o["max"], trace=tr, dump=dump)
    for k, v in r["regs"].items():
        print("%s=0x%x" % (k, v))
    print("crash:", r["crash"])
    if r["out"]:
        print("stdout:", r["out"])
    for ad, h in r["trace"][:50]:
        print("T 0x%x %s" % (ad, h))
    for ad, h in r["mem"]:
        print("M 0x%x %s" % (ad, h))
    return 0
if __name__ == "__main__":
    if "--selftest" in sys.argv:
        try:
            selftest()
            print("SELFTEST ok")
        except Exception as ex:
            print("SELFTEST FAIL", repr(ex)[:300])
            sys.exit(1)
    else:
        sys.exit(main(sys.argv))
