#!/usr/bin/env python3
"""oracle: run an external checker over labeled cases and compare verdicts."""

import json
import subprocess
import sys

USAGE = "usage: python3 oracle.py CASES_JSON -- CHECKER_CMD [CHECKER_ARG ...]"


def load_cases(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None, "bad cases file: unreadable or malformed JSON"
    if not isinstance(data, dict):
        return None, "bad cases file: top-level value must be an object"
    cases = data.get("cases")
    if not isinstance(cases, list):
        return None, "bad cases file: missing cases list"
    accept_codes = data.get("accept_exit_codes")
    reject_codes = data.get("reject_exit_codes")
    if not isinstance(accept_codes, list) or not isinstance(reject_codes, list):
        return None, "bad cases file: missing exit-code lists"
    all_codes = accept_codes + reject_codes
    if not all(isinstance(code, int) and not isinstance(code, bool) for code in all_codes):
        return None, "bad cases file: exit codes must be integers"
    if set(accept_codes) & set(reject_codes):
        return None, "bad cases file: exit-code sets overlap"
    for case in cases:
        if not isinstance(case, dict):
            return None, "bad cases file: case must be an object"
        if not isinstance(case.get("name"), str):
            return None, "bad cases file: case missing name"
        if not isinstance(case.get("input"), str):
            return None, "bad cases file: case missing input"
        if case.get("expect") not in ("accept", "reject"):
            return None, "bad cases file: case expect must be accept or reject"
    return (cases, set(accept_codes), set(reject_codes)), None


def main(argv):
    if len(argv) < 4 or argv[2] != "--":
        sys.stderr.write(USAGE + "\n")
        return 2
    loaded, error = load_cases(argv[1])
    if error is not None:
        sys.stderr.write(error + "\n")
        return 2
    cases, accept_codes, reject_codes = loaded
    checker = argv[3:]
    ok = 0
    mismatch = 0
    for case in cases:
        try:
            proc = subprocess.run(
                checker + [case["input"]],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            code = proc.returncode
        except OSError:
            code = -1
        if code in accept_codes:
            observed = "accept"
        elif code in reject_codes:
            observed = "reject"
        else:
            observed = "unknown"
        if observed == case["expect"]:
            verdict = "OK"
            ok += 1
        else:
            verdict = "MISMATCH"
            mismatch += 1
        print("%s: expect=%s observed=%s exit=%d %s" % (
            case["name"], case["expect"], observed, code, verdict))
    print("SUMMARY: %d/%d ok, %d mismatch" % (ok, ok + mismatch, mismatch))
    return 0 if mismatch == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

