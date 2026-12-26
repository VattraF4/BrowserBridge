
#!/usr/bin/python3
"""deob.py - stdlib-only CTF deobfuscation helper.

Tries EBCDIC/Unicode codecs, strict hex/base64, single and repeating XOR,
x86 stack-string extraction, layered decoding chains and a FLOSS wrapper.
"""

import base64
import binascii
import os
import re
import subprocess
import sys
from collections import Counter

ALLOWED_CHARS = set(" _-.{}:/")
CODECS = ("cp037", "cp500", "cp1140", "cp1026", "utf-8", "utf-16-le", "utf-16-be", "latin-1")
FLOSS_PATH = "/home/akari/ctf-env/bin/floss"
HEX_RE = re.compile(r"[0-9a-fA-F]+\Z")
OUTPUT_LIMIT = 5900
LINE_LIMIT = 200
PREVIEW_LIMIT = 160


def score(s):
    """Return the share of characters that are alnum or in " _-.{}:/" (0.0 when empty)."""
    if isinstance(s, (bytes, bytearray)):
        try:
            s = bytes(s).decode("latin-1")
        except Exception:
            return 0.0
    elif not isinstance(s, str):
        return 0.0
    if not s:
        return 0.0
    good = sum(1 for c in s if c.isalnum() or c in ALLOWED_CHARS)
    return float(good) / len(s)


def decode_auto(raw):
    """Decode bytes with 8 candidate codecs and return the top 3 (codec, text) pairs.

    Sorted by score descending with a stable sort, so ties keep cp037 first.
    """
    if not raw:
        return []
    try:
        raw = bytes(raw)
    except Exception:
        return []
    results = []
    for codec in CODECS:
        try:
            text = raw.decode(codec)
        except (UnicodeDecodeError, LookupError):
            continue
        results.append((codec, text))
    results.sort(key=lambda item: -score(item[1]))
    return results[:3]


def b64_try(text):
    """Strictly try standard and urlsafe base64; return decoded bytes or None.

    Strict means the input must use the proper alphabet, have correct length
    modulo 4, and the decoded result must score above 0.85.
    """
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("latin-1")
    elif not isinstance(text, str):
        return None
    if not text:
        return None
    variants = (text, text.replace("-", "+").replace("_", "/"))
    for variant in variants:
        if len(variant) % 4:
            continue
        try:
            out = base64.b64decode(variant, validate=True)
        except (binascii.Error, ValueError):
            continue
        if out and score(out) > 0.85:
            return out
    return None


def hex_try(text):
    """Try hex decoding (ASCII whitespace ignored); return bytes or None."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("latin-1")
    elif not isinstance(text, str):
        return None
    stripped = "".join(text.split())
    if not stripped or len(stripped) % 2:
        return None
    if any(c not in "0123456789abcdefABCDEF" for c in stripped):
        return None
    try:
        return bytes.fromhex(stripped)
    except ValueError:
        return None


def xor_single(raw):
    """Return [(key, text)] for keys 1..255 whose single-byte XOR scores above 0.95."""
    try:
        raw = bytes(raw)
    except Exception:
        return []
    if len(raw) < 4:
        return []
    out = []
    for key in range(1, 256):
        text = bytes(b ^ key for b in raw).decode("latin-1")
        if score(text) > 0.95:
            out.append((key, text))
    return out


def xor_repeating(raw, maxlen=8):
    """Return [(keybytes, text)] for repeating-XOR keys of length 2..maxlen scoring above 0.95.

    Per column the most common byte is tested against the 0x20 (space) and
    0x65 ('e') plaintext hypotheses; both uniform keys and a per-column greedy
    key are decrypted and only results above the score threshold are kept.
    """
    try:
        raw = bytes(raw)
    except Exception:
        return []
    n = len(raw)
    if n < 4 or not isinstance(maxlen, int) or maxlen < 2:
        return []
    seen = set()
    out = []
    for klen in range(2, min(maxlen, n // 2) + 1):
        cand = {}
        for col in range(klen):
            common = Counter(raw[col::klen]).most_common(1)[0][0]
            cand[col] = (common ^ 0x20, common ^ 0x65)
        keys = [
            bytes(cand[c][0] for c in range(klen)),
            bytes(cand[c][1] for c in range(klen)),
        ]
        greedy = bytearray()
        for c in range(klen):
            best_key = cand[c][0]
            best_sc = -1.0
            for kb in cand[c]:
                sc = score(bytes(b ^ kb for b in raw[c::klen]).decode("latin-1"))
                if sc > best_sc:
                    best_sc = sc
                    best_key = kb
            greedy.append(best_key)
        keys.append(bytes(greedy))
        for key in keys:
            if key in seen:
                continue
            text = bytes(b ^ key[i % klen] for i, b in enumerate(raw)).decode("latin-1")
            if score(text) > 0.95:
                seen.add(key)
                out.append((key, text))
    return out


def _s8(v):
    """Interpret a byte as a signed 8-bit displacement."""
    return v - 256 if v >= 128 else v


def _s32(raw):
    """Interpret 4 bytes as a signed little-endian 32-bit displacement."""
    v = int.from_bytes(raw, "little")
    return v - (1 << 32) if v >= (1 << 31) else v


def stack_strings(data, minlen=4):
    """Return [(offset, text)] for strings built by chains of x86/x86-64 immediate stores.

    Recognised forms: C6 44 24 disp8 imm8, C6 45 disp8 imm8, C6 85 disp32 imm8
    (byte stores) and C7 44 24 disp8 imm32, C7 45 disp8 imm32 (dword stores).
    Stores are chained when they follow each other within 16 bytes and their
    displacements rise by at most 16; immediates are joined ordered by
    displacement and printable runs of at least minlen characters are kept.
    """
    try:
        data = bytes(data)
    except Exception:
        return []
    n = len(data)
    if minlen is None or not isinstance(minlen, int) or minlen < 1:
        minlen = 1
    stores = []
    i = 0
    while i < n:
        b0 = data[i]
        if b0 == 0xC6:
            if i + 4 < n and data[i + 1] == 0x44 and data[i + 2] == 0x24:
                stores.append((i, i + 5, _s8(data[i + 3]), data[i + 4:i + 5]))
            elif i + 3 < n and data[i + 1] == 0x45:
                stores.append((i, i + 4, _s8(data[i + 2]), data[i + 3:i + 4]))
            elif i + 6 < n and data[i + 1] == 0x85:
                stores.append((i, i + 7, _s32(data[i + 2:i + 6]), data[i + 6:i + 7]))
        elif b0 == 0xC7:
            if i + 7 < n and data[i + 1] == 0x44 and data[i + 2] == 0x24:
                stores.append((i, i + 8, _s8(data[i + 3]), data[i + 4:i + 8]))
            elif i + 6 < n and data[i + 1] == 0x45:
                stores.append((i, i + 7, _s8(data[i + 2]), data[i + 3:i + 7]))
        i += 1
    stores.sort(key=lambda st: st[0])
    chains = []
    cur = []
    for st in stores:
        if cur and st[0] - cur[-1][1] <= 16 and st[2] > cur[-1][2] and st[2] - cur[-1][2] <= 16:
            cur.append(st)
        elif not cur:
            cur = [st]
        else:
            chains.append(cur)
            cur = [st]
    if cur:
        chains.append(cur)
    results = []
    for chain in chains:
        buf = bytearray()
        offs = []
        for off, _end, _disp, val in sorted(chain, key=lambda st: st[2]):
            buf.extend(val)
            offs.extend([off] * len(val))
        run = bytearray()
        run_off = None
        for pos, byte in enumerate(buf):
            if 0x20 <= byte <= 0x7E:
                if not run:
                    run_off = offs[pos]
                run.append(byte)
                continue
            if len(run) >= minlen:
                results.append((run_off, run.decode("ascii")))
            run = bytearray()
            run_off = None
        if len(run) >= minlen:
            results.append((run_off, run.decode("ascii")))
    return results


def _quality(data):
    """Best decode_auto readability score for bytes (higher means closer to text)."""
    top = decode_auto(data)
    return score(top[0][1]) if top else 0.0


def _enc_text(text):
    """Encode decoded text back to bytes; latin-1 first, utf-8 as fallback."""
    try:
        return text.encode("latin-1")
    except UnicodeEncodeError:
        return text.encode("utf-8")


def auto_chain(raw, depth=3):
    """Recursively peel hex, base64, cp037 and single-byte XOR layers.

    Returns [(path, bytes)]. A layer is followed only while the output keeps
    improving: readability rises, or readability holds while the length
    shrinks. Stops when no layer improves anymore or depth is exhausted.
    """
    try:
        raw = bytes(raw)
    except Exception:
        return []
    if not raw or not isinstance(depth, int) or depth < 1:
        return []
    results = []
    seen = {raw}
    budget = [200]

    def walk(data, prefix, q, dlen, level):
        """Expand one node of the decoding search graph."""
        if level >= depth:
            return
        layers = []
        h = hex_try(data.decode("latin-1"))
        if h and h not in seen:
            layers.append(("hex", h))
        b = b64_try(data.decode("latin-1"))
        if b and b not in seen:
            layers.append(("b64", b))
        try:
            enc = _enc_text(data.decode("cp037"))
        except (UnicodeDecodeError, UnicodeEncodeError):
            enc = None
        if enc and enc not in seen:
            layers.append(("cp037", enc))
        for key, xtext in xor_single(data)[:4]:
            xenc = _enc_text(xtext)
            if xenc not in seen:
                layers.append(("xor:0x%02x" % key, xenc))
        for name, out in layers:
            if budget[0] <= 0 or len(results) >= 32:
                return
            budget[0] -= 1
            nq = _quality(out)
            nlen = len(out)
            if (nq, -nlen) <= (q, -dlen):
                continue
            seen.add(out)
            results.append((prefix + name, out))
            walk(out, prefix + name + ">", nq, nlen, level + 1)

    walk(raw, "", _quality(raw), len(raw), 0)
    return results


def _is_banner(line):
    """Return True for FLOSS banner / decorative lines that carry no strings."""
    s = line.strip()
    if not s:
        return True
    low = s.lower()
    if low.startswith(("floss", "flare", "warning")):
        return True
    if all(c in "=-_+*#|\\<>~^v. " for c in s):
        return True
    return False


def floss_run(path, timeout=120):
    """Run the FLOSS binary on a file; return its output lines with banner stripped."""
    try:
        proc = subprocess.run(
            [FLOSS_PATH, os.fspath(path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
    except FileNotFoundError:
        return ["floss not found"]
    except subprocess.TimeoutExpired:
        return ["floss timeout"]
    except (OSError, ValueError, TypeError):
        return ["floss not found"]
    return [ln for ln in proc.stdout.decode("utf-8", "replace").splitlines()
            if not _is_banner(ln)]


def _clean(text, limit=PREVIEW_LIMIT):
    """Make text printable and truncate it for one-line display."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("latin-1")
    out = "".join(c if c.isprintable() else "." for c in text)
    return out[:limit]


def _report(raw):
    """Build the decode report lines for a blob (codec, xor and chain results)."""
    lines = []
    for codec, text in decode_auto(raw):
        lines.append("%-10s %s" % (codec, _clean(text)))
    xor_lines = ["xor 0x%02x %s" % (key, _clean(text)) for key, text in xor_single(raw)]
    xor_lines.extend("xor 0x%s %s" % (key.hex(), _clean(text))
                     for key, text in xor_repeating(raw))
    lines.extend(xor_lines[:5])
    for path, data in auto_chain(raw):
        top = decode_auto(data)
        shown = _clean(top[0][1]) if top else ""
        lines.append("%s -> %s" % (path, shown))
    return lines


def _cap_lines(lines):
    """Trim report lines so the whole output stays under OUTPUT_LIMIT bytes."""
    out = []
    total = 0
    for ln in lines:
        ln = ln[:LINE_LIMIT]
        if total + len(ln) + 1 > OUTPUT_LIMIT:
            break
        out.append(ln)
        total += len(ln) + 1
    return out


def selftest():
    """Run synthetic self-tests; print SELFTEST ok (exit 0) or SELFTEST FAIL (exit 1)."""
    try:
        raw = bytes.fromhex("88859393966da696999384")
        top = decode_auto(raw)
        assert top and top[0][0] == "cp037" and top[0][1] == "hello_world", \
            "cp037 first: %r" % (top,)
        assert len(top) == 3, "decode_auto top3: %r" % (top,)

        b64s = base64.b64encode(b"hello world").decode("ascii")
        assert b64_try(b64s) == b"hello world", "b64_try standard"
        perm = b"abco\xffdefghijk"
        assert b64_try(base64.b64encode(perm).decode("ascii")) == perm, "b64_try plus-slash"
        assert b64_try(base64.urlsafe_b64encode(perm).decode("ascii")) == perm, "b64_try urlsafe"
        assert b64_try("!!!!") is None, "b64_try garbage"
        assert hex_try("68 65 6c 6c 6f") == b"hello", "hex_try spaced"

        enc = bytes(b ^ 0x5A for b in b"hello world")
        keys = [k for k, _t in xor_single(enc)]
        assert keys and 0x5A in keys, "xor_single keys: %r" % (keys[:5],)

        sentence = "the eagle will land at dawn by the mills"
        assert len(sentence) == 40, "sentence length %d" % len(sentence)
        enc2 = bytes(c ^ b"ab"[i % 2] for i, c in enumerate(sentence.encode("ascii")))
        reps = xor_repeating(enc2, 8)
        assert any(k == b"ab" for k, _t in reps), "repeating ab: %r" % (reps[:5],)

        blob = b"\x90\x90" + b"".join(
            b"\xc6\x45" + bytes([0x30 + i]) + bytes([c])
            for i, c in enumerate(b"secret")) + b"\x90\x90"
        st = stack_strings(blob)
        assert any(t == "secret" for _o, t in st), "stack secret: %r" % (st,)
        assert stack_strings(b"\x00" * 64) == [], "stack empty"

        hexs = "88859393966da696999384"
        assert hex_try(hexs) == raw, "hex_try cp037"
        b64h = base64.b64encode(hexs.encode("ascii")).decode("ascii")
        chains = auto_chain(b64h.encode("ascii"))
        assert chains, "auto_chain empty"
        assert any("b64" in p and "hex" in p for p, _b in chains), "no b64>hex: %r" % (chains,)
        assert any(b == raw for _p, b in chains), "chain bytes"
        xor_chains = auto_chain(bytes(b ^ 0x5A for b in b"hello world"))
        assert any("xor:0x5a" in p and b == b"hello world" for p, b in xor_chains), \
            "xor chain: %r" % (xor_chains,)

        assert decode_auto(b"") == [], "decode_auto empty"
        assert xor_single(b"") == [], "xor_single empty"
        assert xor_repeating(b"") == [], "xor_repeating empty"
        assert auto_chain(b"") == [], "auto_chain empty"
        assert b64_try("") is None, "b64 empty"
        assert hex_try("") is None, "hex empty"
        garbage = bytes(range(256))
        assert xor_single(garbage) == [], "xor garbage"
        assert xor_repeating(garbage) == [], "xor_rep garbage"
        assert stack_strings(garbage) == [], "stack garbage"
        assert auto_chain(garbage) == [], "chain garbage: %r" % (auto_chain(garbage),)
        assert isinstance(floss_run("/nonexistent-file-xyz"), list), "floss missing"
    except AssertionError as exc:
        print("SELFTEST FAIL: %s" % exc)
        return 1
    except Exception as exc:  # never crash on unexpected states
        print("SELFTEST FAIL: %s: %s" % (type(exc).__name__, exc))
        return 1
    print("SELFTEST ok")
    return 0


def main(argv):
    """CLI entry point; returns the process exit status."""
    if len(argv) < 2:
        print("usage: deob.py HEX|b64:TEXT|FILE|--stack FILE|--floss FILE|--selftest")
        return 1
    arg = argv[1]
    if arg == "--selftest":
        return selftest()
    if arg == "--stack":
        if len(argv) < 3:
            print("usage: deob.py --stack FILE")
            return 1
        try:
            with open(argv[2], "rb") as fh:
                data = fh.read()
        except OSError as exc:
            print("cannot read: %s" % exc)
            return 1
        for off, text in stack_strings(data):
            print("0x%x %s" % (off, text))
        return 0
    if arg == "--floss":
        if len(argv) < 3:
            print("usage: deob.py --floss FILE")
            return 1
        for ln in floss_run(argv[2]):
            print(ln)
        return 0
    raw = None
    if arg.startswith("b64:"):
        raw = b64_try(arg[4:])
        if raw is None:
            print("bad b64")
            return 1
    elif HEX_RE.match(arg) and len(arg) % 2 == 0:
        raw = bytes.fromhex(arg)
    elif os.path.isfile(arg):
        try:
            with open(arg, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            print("cannot read: %s" % exc)
            return 1
    else:
        print("cannot read input")
        return 1
    for ln in _cap_lines(_report(raw)):
        print(ln)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))