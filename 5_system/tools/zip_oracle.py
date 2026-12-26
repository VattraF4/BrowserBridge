#!/usr/bin/env python3
"""ZIP password oracle: tests candidates with REAL decrypt+decompress+CRC
validation via stdlib zipfile (RuntimeError = wrong, success = right).
Stronger than a 1-byte ZipCrypto check -- use this to confirm any
candidate before trusting it.

Usage:
  zip_oracle.py selftest
  zip_oracle.py crack ZIPFILE WORDLISTFILE [--entry NAME] [--limit N]
  zip_oracle.py try ZIPFILE PASSWORD [--entry NAME]
"""
import sys, zipfile, subprocess, tempfile, os, argparse


def list_entries(zf):
    return [i.filename for i in zf.infolist() if i.flag_bits & 0x1 and not i.is_dir()]


def try_password(zippath, password, entry=None):
    """Return (ok, detail). ok True means full decrypt+decompress+CRC passed."""
    try:
        with zipfile.ZipFile(zippath) as z:
            targets = [entry] if entry else list_entries(z)
            if not targets:
                return False, "no encrypted entries found"
            for name in targets:
                data = z.read(name, pwd=password.encode("latin1", "replace"))
            return True, f"decoded {len(targets)} entr{'y' if len(targets)==1 else 'ies'}, " \
                         f"{len(data)} bytes on last"
    except RuntimeError as e:
        return False, f"RuntimeError: {e}"
    except zipfile.BadZipFile as e:
        return False, f"BadZipFile: {e}"
    except NotImplementedError as e:
        return False, f"unsupported method: {e}"


def cmd_try(args):
    ok, detail = try_password(args.zipfile, args.password, args.entry)
    print(("MATCH " if ok else "no    ") + f"{args.password!r}: {detail}")
    sys.exit(0 if ok else 1)


def cmd_crack(args):
    with open(args.wordlist, "r", errors="replace") as f:
        candidates = [l.rstrip("\n") for l in f if l.strip()]
    if args.limit:
        candidates = candidates[:args.limit]
    print(f"testing {len(candidates)} candidates against {args.zipfile}")
    found = []
    for i, pw in enumerate(candidates):
        ok, detail = try_password(args.zipfile, pw, args.entry)
        if ok:
            print(f"MATCH  [{i}] {pw!r}: {detail}")
            found.append(pw)
        if i and i % 5000 == 0:
            print(f"  ... {i}/{len(candidates)} tested, {len(found)} match so far")
    if not found:
        print("no candidate passed the full oracle (decrypt+decompress+CRC)")
    sys.exit(0 if found else 1)


def cmd_selftest(args):
    """Build our own encrypted zip with a known password, confirm the oracle
    finds it and rejects a wrong one, before trusting it on a real target."""
    tmp = tempfile.mkdtemp(prefix="zip_oracle_selftest_")
    plain = os.path.join(tmp, "known.txt")
    zippath = os.path.join(tmp, "control.zip")
    with open(plain, "wb") as f:
        f.write(b"self test plaintext 0123456789 abcdef")
    pw = "correct-horse-battery"
    r = subprocess.run(["zip", "-P", pw, "-X", zippath, plain],
                        capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL: could not build control zip:", r.stderr)
        sys.exit(2)
    ok_right, d1 = try_password(zippath, pw)
    ok_wrong, d2 = try_password(zippath, "definitely-not-it")
    print(f"right password  -> ok={ok_right}  {d1}")
    print(f"wrong password  -> ok={ok_wrong}  {d2}")
    passed = ok_right and not ok_wrong
    print("SELFTEST", "PASS" if passed else "FAIL")
    sys.exit(0 if passed else 2)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("selftest")
    sp.set_defaults(func=cmd_selftest)

    sp = sub.add_parser("try")
    sp.add_argument("zipfile")
    sp.add_argument("password")
    sp.add_argument("--entry")
    sp.set_defaults(func=cmd_try)

    sp = sub.add_parser("crack")
    sp.add_argument("zipfile")
    sp.add_argument("wordlist")
    sp.add_argument("--entry")
    sp.add_argument("--limit", type=int, default=0)
    sp.set_defaults(func=cmd_crack)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
