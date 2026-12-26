#!/usr/bin/env python3
"""ctfstart: run read-only triage tools over CTF artifact files and build one report."""

import os
import re
import subprocess
import sys

TRIAGE_TOOL = "/home/akari/Claude/5_system/tools/triage.py"
ENTROPY_TOOL = "/home/akari/Claude/5_system/tools/ctf/entropy.py"
CARVE_TOOL = "/home/akari/Claude/5_system/tools/ctf/carve.py"
EICAR_MARKER = b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE"
STDOUT_LIMIT = 3000
USAGE = "usage: python3 ctfstart.py CASE FILE [FILE2 ...]"


def run_cmd(cmd):
    try:
        proc = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError:
        return -1, ""
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace")


def parse_high_entropy(out):
    count = 0
    for line in out.splitlines():
        parts = line.split()
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{8}", parts[0]):
            continue
        try:
            value = float(parts[1])
        except ValueError:
            continue
        if value > 7.5:
            count += 1
    return count


def parse_carve(out):
    pairs = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{8}", parts[0]):
            continue
        pairs.append((int(parts[0], 16), parts[1]))
    return pairs


def scan_eicar(path):
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return []
    offset = data.find(EICAR_MARKER)
    if offset == -1:
        return []
    return [(offset, "eicar")]


def first_line(text):
    lines = text.splitlines()
    return lines[0].strip() if lines else ""


def parse_triage_magic(out):
    pairs = []
    for line in out.splitlines():
        m = re.match(r"^([A-Za-z0-9_.+/-]+(?: [A-Za-z0-9_.+/-]+)*)\s+x\d+\s+\[(.*)\]$", line.strip())
        if not m:
            continue
        label = re.sub(r"\s+", "-", m.group(1).strip().lower())
        for hexstr in re.findall(r"0x([0-9a-fA-F]+)", m.group(2)):
            pairs.append((int(hexstr, 16), label))
    return pairs


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ctfextra
def build_block(path):
    file_exit, file_out = run_cmd(["file", path])
    triage_exit, triage_out = run_cmd([sys.executable, TRIAGE_TOOL, path])
    strings_exit, strings_out = run_cmd(["strings", "-n", "6", path])
    entropy_exit, entropy_out = run_cmd([sys.executable, ENTROPY_TOOL, path])
    carve_exit, carve_out = run_cmd([sys.executable, CARVE_TOOL, path])

    offsets = parse_carve(carve_out) + scan_eicar(path) + parse_triage_magic(triage_out)
    data = open(path, "rb").read()
    offsets = ctfextra.dedupe_offsets(offsets)
    extra = ["sha256: " + ctfextra.sha256_file(path)] + ctfextra.zip_anomalies(data) + ctfextra.trailing_data(data)

    lines = [
        "== %s ==" % path,
        "type: %s" % first_line(file_out)[:120],
        "exit: file=%d triage=%d strings=%d entropy=%d carve=%d" % (
            file_exit, triage_exit, strings_exit, entropy_exit, carve_exit),
        "strings_lines: %d" % len(strings_out.splitlines()),
        "high_entropy_windows: %d" % parse_high_entropy(entropy_out),
        "offsets:",
    ]
    for offset, label in offsets:
        lines.append("0x%08x %s" % (offset, label))
    return "\n".join(lines + extra)


def cap_report(report):
    data = report.encode("utf-8")
    if len(data) <= STDOUT_LIMIT:
        return report + "\n"
    suffix = "... (truncated, %d bytes total)" % len(data)
    overhead = len(suffix.encode("ascii")) + 2
    text = data[:STDOUT_LIMIT - overhead].decode("utf-8", errors="ignore")
    cut = text.rfind("\n")
    if cut != -1:
        text = text[:cut + 1]
    return text + "\n" + suffix + "\n"


def write_report(case, report):
    directory = os.path.join(os.path.expanduser("~/Claude/2_security/cases"), case)
    os.makedirs(directory, exist_ok=True)
    final_path = os.path.join(directory, "map.md")
    tmp_path = os.path.join(directory, "map.md.tmp")
    with open(tmp_path, "wb") as handle:
        handle.write(report.encode("utf-8") + b"\n")
    os.replace(tmp_path, final_path)


def main(argv):
    if len(argv) < 3 and "--ledger" not in argv:
        sys.stderr.write(USAGE + "\n")
        return 2
    argv = list(argv)
    led = None
    if "--ledger" in argv:
        k = argv.index("--ledger")
        led = argv[k + 1:k + 4]
        del argv[k:k + 1 + len(led)]
    case = argv[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", case):
        sys.stderr.write(USAGE + " (bad CASE: %r)\n" % case)
        return 2
    if led and len(led) >= 2:
        cdir = os.path.join(os.path.expanduser("~/Claude/2_security/cases"), case)
        for row in ctfextra.run_ledger(cdir, led[0], led[1], led[2] if len(led) > 2 else None):
            print(row)
        if len(argv) < 3:
            return 0
    blocks = []
    for path in argv[2:]:
        if not os.path.isfile(path):
            sys.stderr.write("SKIP %s: not found\n" % path)
            continue
        blocks.append(build_block(path))
    report = "\n\n".join(blocks).encode("ascii", "replace").decode("ascii")
    write_report(case, report)
    sys.stdout.write(cap_report(report))
    return 0 if blocks else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
