import sys, struct, hashlib, os, shlex, subprocess
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1048576), b""):
            h.update(c)
    return h.hexdigest()
def zip_anomalies(data):
    out = []
    try:
        e = data.rfind(b"PK\x05\x06")
        if e < 0 or e + 22 > len(data):
            return out
        n, size, off = struct.unpack("<HII", data[e + 10:e + 20])
        p = off
        if off + size > len(data) or off > e:
            return out
        for _ in range(n):
            if data[p:p + 4] != b"PK\x01\x02":
                break
            c, u, nl, xl, cl = struct.unpack("<IIHHH", data[p + 20:p + 34])
            name = data[p + 46:p + 46 + nl].decode("utf-8", "replace")
            if not (c == 0 and u == 0) and ((c > 0 and c > 2 * u) or (c > 0 and u > 100 * c)):
                out.append("ZIP-ANOMALY %s comp=%d uncomp=%d" % (name, c, u))
            p += 46 + nl + xl + cl
    except Exception:
        return []
    return out
def trailing_data(data):
    out = []
    try:
        i = data.rfind(b"%%EOF")
        if data.find(b"%PDF-") >= 0 and i >= 0:
            e = i + 5
            while e < len(data) and data[e] in (10, 13):
                e += 1
            if len(data) - e > 0:
                out.append("TRAILING pdf off=0x%x bytes=%d" % (e, len(data) - e))
        z = data.rfind(b"PK\x05\x06")
        if z >= 0 and z + 22 <= len(data):
            e = z + 22 + struct.unpack("<H", data[z + 20:z + 22])[0]
            if len(data) - e > 0:
                out.append("TRAILING zip off=0x%x bytes=%d" % (e, len(data) - e))
        tail = max(0, len(data) - 4096)
        v = data.rfind(b"conectix", tail)
        if v >= 0:
            e = v + 512
            if len(data) - e > 0:
                out.append("TRAILING vhd off=0x%x bytes=%d" % (e, len(data) - e))
    except Exception:
        return []
    return out
def dedupe_offsets(items):
    s = set(items)
    keep = [(o, l) for (o, l) in s if not any(o2 == o and l2 != l and l2.startswith(l) for (o2, l2) in s)]
    return sorted(keep)
def ledger_variants(token):
    p = token.encode("utf-8")
    return [("plain", p), ("prefix-U+00D8", b"\xc3\x98" + p), ("prefix-0xD8", b"\xd8" + p)]
def md_cell(v):
    return v.replace(chr(92), chr(92) * 2).replace("|", chr(92) + "|").replace(chr(13) + chr(10), "<br>").replace(chr(10), "<br>").replace(chr(13), "<br>")
def ledger_row(channel, name, raw, verify_cmd, status):
    dec = raw.decode("utf-8", "replace")
    return "| " + " | ".join([channel, name, md_cell(verify_cmd or "-"), raw.hex(), md_cell(dec), status]) + " |"
def run_ledger(case_dir, channel, token, verify_cmd=None):
    rows = []
    for name, raw in ledger_variants(token):
        st = "untested"
        if verify_cmd and "{TOKEN}" in verify_cmd:
            try:
                env = dict(os.environb)
                env[b"CANDIDATE_TOKEN"] = raw
                cmd = verify_cmd.replace("{TOKEN}", chr(34) + "$CANDIDATE_TOKEN" + chr(34))
                r = subprocess.run(["/bin/sh", "-c", cmd], timeout=10, capture_output=True, env=env)
                st = "verified" if r.returncode == 0 else "rejected exit=" + str(r.returncode)
            except Exception:
                st = "error"
        rows.append(ledger_row(channel, name, raw, verify_cmd, st))
    os.makedirs(case_dir, exist_ok=True)
    p = os.path.join(case_dir, "tokens.md")
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8") as f:
        if new:
            f.write("| channel | variant | verification command | raw bytes (hex) | utf-8 decode | status |\n|---|---|---|---|---|---|\n")
        f.write("\n".join(rows) + "\n")
    return rows
def selftest():
    import tempfile
    def ent(name, c, u):
        return b"PK\x01\x02" + b"\0" * 16 + struct.pack("<IIHHH", c, u, len(name), 0, 0) + b"\0" * 12 + name
    def eocd(n, size, cm=b""):
        return b"PK\x05\x06" + b"\0" * 4 + struct.pack("<HHIIH", n, n, size, 0, len(cm)) + cm
    ents = ent(b"a.bin", 222, 18) + ent(b"b.txt", 10, 20)
    r = zip_anomalies(ents + eocd(2, len(ents)))
    assert len(r) == 1 and "a.bin comp=222 uncomp=18" in r[0], r
    assert zip_anomalies(b"junk") == []
    p = b"%PDF-1.4 body %%EOF"
    t = trailing_data(p + b"ABCDEFG")
    assert t == ["TRAILING pdf off=0x%x bytes=7" % len(p)], t
    zc = ents + eocd(2, len(ents), b"abc")
    t = trailing_data(zc + b"12345")
    assert t == ["TRAILING zip off=0x%x bytes=5" % len(zc)], t
    v = b"x" * 100 + b"conectix" + b"\0" * 504
    t = trailing_data(v + b"123456789")
    assert t == ["TRAILING vhd off=0x%x bytes=9" % len(v)], t
    d = dedupe_offsets([(1, "zip"), (1, "zip-local-hdr"), (1, "zip"), (2, "udf-nsr"), (2, "udf-nsr02"), (3, "pdf"), (3, "pdf")])
    assert d == [(1, "zip-local-hdr"), (2, "udf-nsr02"), (3, "pdf")], d
    assert [x[1] for x in ledger_variants("ab")] == [b"ab", b"\xc3\x98ab", b"\xd8ab"]
    td = tempfile.mkdtemp()
    r1 = run_ledger(td, "c", "tok", "true {TOKEN}")
    assert all(x.endswith("| verified |") for x in r1), r1
    r2 = run_ledger(td, "c", "tok", "false {TOKEN}")
    assert all("rejected exit=1" in x for x in r2), r2
    assert open(os.path.join(td, "tokens.md"), encoding="utf-8").read().count("| channel |") == 1
if __name__ == "__main__":
    if "--selftest" in sys.argv:
        try:
            selftest()
            print("SELFTEST ok")
        except Exception as ex:
            print("SELFTEST FAIL", repr(ex))
            sys.exit(1)
