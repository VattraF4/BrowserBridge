#!/usr/bin/env python3
"""CTF first-hour triage: magic scan, entropy map, trailing data, and
structure checks for ZIP / PDF / ISO-UDF / VHD / fat Mach-O.
No root. Read-only: never extracts or executes anything.
Usage: triage.py FILE
"""
import sys, struct, hashlib, math, collections, re

SIGS = [
    ("MZ(PE)", b"MZ"),
    ("ELF", b"\x7fELF"),
    ("Mach-O fat", b"\xca\xfe\xba\xbe"),
    ("Mach-O fat(cigam)", b"\xbe\xba\xfe\xca"),
    ("Mach-O 64 LE", b"\xcf\xfa\xed\xfe"),
    ("Mach-O 32 LE", b"\xce\xfa\xed\xfe"),
    ("ZIP local hdr", b"PK\x03\x04"),
    ("ZIP central dir", b"PK\x01\x02"),
    ("ZIP EOCD", b"PK\x05\x06"),
    ("ZIP64 EOCD", b"PK\x06\x06"),
    ("GZIP", b"\x1f\x8b"),
    ("PDF", b"%PDF-"),
    ("PDF EOF", b"%%EOF"),
    ("ISO9660 PVD", b"CD001"),
    ("UDF BEA01", b"BEA01"),
    ("UDF NSR02", b"NSR02"),
    ("UDF NSR03", b"NSR03"),
    ("UDF TEA01", b"TEA01"),
    ("VHD footer", b"conectix"),
    ("7z", b"7z\xbc\xaf\x27\x1c"),
    ("RAR5", b"Rar!\x1a\x07\x01\x00"),
    ("BZIP2", b"BZh"),
    ("XZ", b"\xfd7zXZ\x00"),
    ("EICAR", b"X5O!P%@AP"),
]


def all_offsets(data, sig):
    out = []
    i = data.find(sig)
    while i != -1:
        out.append(i)
        i = data.find(sig, i + 1)
    return out


def entropy(block):
    if not block:
        return 0.0
    c = collections.Counter(block)
    n = len(block)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def magic_scan(data):
    print("== MAGIC SCAN (all offsets) ==")
    for name, sig in SIGS:
        offs = all_offsets(data, sig)
        if offs:
            shown = offs[:10]
            more = f" (+{len(offs)-10} more)" if len(offs) > 10 else ""
            print(f"{name:20s} x{len(offs):<4d} {['0x%x'%o for o in shown]}{more}")


def trailing_data(data):
    print("== TRAILING DATA AFTER END MARKERS ==")
    n = len(data)
    markers = [
        ("ZIP EOCD", b"PK\x05\x06", 22),
        ("PDF %%EOF", b"%%EOF", 6),
        ("VHD footer", b"conectix", 512),
    ]
    for name, sig, fixedlen in markers:
        i = data.rfind(sig)
        if i == -1:
            continue
        end = i + fixedlen
        after = n - end
        print(f"{name}: last_sig=0x{i:x} assumed_end=0x{end:x} bytes_after_end={after}")
        if 0 < after <= 64:
            print(f"  tail: {data[end:n].hex()}")


def entropy_summary(data, win=4096):
    print("== ENTROPY MAP (4KB windows, bits/byte) ==")
    rows = []
    for off in range(0, len(data), win):
        blk = data[off:off + win]
        rows.append((off, round(entropy(blk), 2)))
    hi = [r for r in rows if r[1] > 7.5]
    lo = [r for r in rows if r[1] < 1.0]
    print(f"windows={len(rows)} high(>7.5)={len(hi)} low(<1.0)={len(lo)}")
    for off, e in hi[:15]:
        print(f"  HIGH 0x{off:x} e={e}")
    for off, e in lo[:10]:
        print(f"  LOW  0x{off:x} e={e}")


def zip_analysis(data):
    print("== ZIP STRUCTURE ==")
    los = all_offsets(data, b"PK\x03\x04")
    cds = all_offsets(data, b"PK\x01\x02")
    print(f"local headers: {len(los)}  central dir entries: {len(cds)}")
    for off in los:
        hdr = data[off:off + 30]
        if len(hdr) < 30:
            continue
        try:
            (sig, ver, flags, method, mtime, mdate, crc, csize, usize,
             nlen, elen) = struct.unpack("<IHHHHHIIIHH", hdr)
        except struct.error:
            continue
        name = data[off + 30:off + 30 + nlen].decode("latin1", "replace")
        bit3 = bool(flags & 0x0008)
        print(f"0x{off:x} name={name!r} method={method} flags=0x{flags:04x} "
              f"bit3={bit3} crc=0x{crc:08x} csize={csize} usize={usize}")
        if method != 99 and (flags & 1) and csize >= 12:
            enc_off = off + 30 + nlen + elen
            enc_hdr = data[enc_off:enc_off + 12]
            if len(enc_hdr) == 12:
                check_byte = enc_hdr[11]
                crc_hi = (crc >> 24) & 0xff
                mtime_hi = (mtime >> 8) & 0xff
                rule = "DOS-time-high (bit3 set)" if bit3 else "CRC-high (normal)"
                expect = mtime_hi if bit3 else crc_hi
                print(f"    ZipCrypto check_byte=0x{check_byte:02x} rule={rule} "
                      f"expected=0x{expect:02x} match={check_byte == expect}")
                if check_byte != expect:
                    print("      note: 1-byte check is a filter only (false negatives "
                          "happen) -- confirm a candidate password by full decode+CRC, "
                          "never by this byte alone")
    for off in cds:
        hdr = data[off:off + 46]
        if len(hdr) < 46:
            continue
        try:
            fields = struct.unpack("<IHHHHHHIIIHHHHHII", hdr)
        except struct.error:
            continue
        csize_cd, usize_cd, nlen = fields[8], fields[9], fields[10]
        name = data[off + 46:off + 46 + nlen].decode("latin1", "replace")
        for lo in los:
            if lo + 28 > len(data):
                continue
            lname_len = struct.unpack("<H", data[lo + 26:lo + 28])[0]
            lname = data[lo + 30:lo + 30 + lname_len].decode("latin1", "replace")
            if lname == name:
                lcsize, lusize = struct.unpack("<II", data[lo + 18:lo + 26])
                if (lcsize, lusize) != (csize_cd, usize_cd):
                    print(f"  SIZE MISMATCH {name!r}: local=({lcsize},{lusize}) "
                          f"central=({csize_cd},{usize_cd})")
                break


def pdf_analysis(data):
    print("== PDF OBJECTS ==")
    objs = list(re.finditer(rb"(\d+)\s+(\d+)\s+obj", data))
    print(f"objects found: {len(objs)}")
    for m in objs[:200]:
        num = m.group(1).decode()
        start = m.start()
        end = data.find(b"endobj", start)
        chunk = data[start:end if end != -1 else start + 300]
        flags = [kw.decode() for kw in (
            b"/Encrypt", b"/JavaScript", b"/EmbeddedFile", b"/ObjStm",
            b"/JBIG2Decode", b"/ASCIIHexDecode", b"/FlateDecode") if kw in chunk]
        if flags:
            print(f"  obj {num}: {','.join(flags)}")
    if b"/Encrypt" in data:
        print("  PDF has /Encrypt dict: try empty user password (qpdf --password='' "
              "--decrypt), check /Filter /Standard /R /V")
    print(f"  %%EOF markers: {len(all_offsets(data, b'%%EOF'))}")


def udf_analysis(data):
    print("== ISO9660 / UDF DESCRIPTORS ==")
    for name, sig in [("CD001 PVD", b"CD001"), ("BEA01", b"BEA01"),
                       ("NSR02", b"NSR02"), ("NSR03", b"NSR03"), ("TEA01", b"TEA01")]:
        offs = all_offsets(data, sig)
        if offs:
            print(f"  {name}: {['0x%x'%o for o in offs]}")
    print("  next: isoinfo -i FILE -R -l    and    isoinfo -i FILE -l")


def vhd_analysis(data):
    print("== VHD FOOTER ==")
    i = data.rfind(b"conectix")
    if i == -1:
        print("  no VHD footer found")
        return
    foot = data[i:i + 512]
    if len(foot) < 512:
        print("  truncated footer")
        return
    features = foot[8:12]
    creator_app = foot[28:32]
    creator_os = foot[36:40]
    orig_size, cur_size = struct.unpack(">QQ", foot[40:56])
    disk_type = struct.unpack(">I", foot[60:64])[0]
    checksum = struct.unpack(">I", foot[64:68])[0]
    uuid = foot[68:84]
    print(f"  offset=0x{i:x} features={features.hex()} app={creator_app} os={creator_os}")
    print(f"  orig_size={orig_size} cur_size={cur_size} disk_type={disk_type}")
    print(f"  checksum=0x{checksum:08x} uuid_hex={uuid.hex()}")
    print(f"  app_ascii={creator_app.decode('latin1','replace')!r} "
          f"uuid_ascii={uuid.decode('latin1','replace')!r}")


def macho_analysis(data):
    print("== MACH-O / FAT SLICES ==")
    for off in all_offsets(data, b"\xca\xfe\xba\xbe") + all_offsets(data, b"\xbe\xba\xfe\xca"):
        if off + 8 > len(data):
            continue
        magic = data[off:off + 4]
        big = magic == b"\xca\xfe\xba\xbe"
        n = struct.unpack(">I" if big else "<I", data[off + 4:off + 8])[0]
        if n == 0 or n > 20:
            continue
        print(f"  fat header at 0x{off:x}, nfat_arch={n}")
        for k in range(n):
            base = off + 8 + k * 20
            if base + 20 > len(data):
                break
            cputype, cpusub, foff, fsize, align = struct.unpack(
                ">iiIII" if big else "<iiIII", data[base:base + 20])
            print(f"    slice {k}: cputype={cputype} offset=0x{foff:x} size={fsize}")


def main():
    if len(sys.argv) != 2:
        print("usage: triage.py FILE")
        sys.exit(1)
    data = open(sys.argv[1], "rb").read()
    print(f"FILE {sys.argv[1]}  size={len(data)}  sha256={hashlib.sha256(data).hexdigest()}")
    print()
    magic_scan(data)
    print()
    trailing_data(data)
    print()
    entropy_summary(data)
    print()
    if b"PK\x03\x04" in data:
        zip_analysis(data)
        print()
    if b"%PDF-" in data:
        pdf_analysis(data)
        print()
    if b"CD001" in data or b"BEA01" in data:
        udf_analysis(data)
        print()
    if b"conectix" in data:
        vhd_analysis(data)
        print()
    if b"\xca\xfe\xba\xbe" in data or b"\xbe\xba\xfe\xca" in data:
        macho_analysis(data)
        print()
    print("== DONE. Next: binwalk -a FILE ; binwalk -E FILE ; binwalk -z FILE ; "
          "7z l -slt FILE ; isoinfo -i FILE -R -l ==")


if __name__ == "__main__":
    main()
