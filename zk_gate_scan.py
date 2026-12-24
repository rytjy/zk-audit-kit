#!/usr/bin/env python3
"""zk_gate_scan.py — mechanical first pass for circom audits (2026-12-24).

Turns a source pile into a prioritised review list. It never decides
"vulnerable"; it prints one candidate line per risky idiom with the question
to answer before the file may be marked "read".

Usage:
  python3 scripts/zk_gate_scan.py <path> [<path> ...] [--json]

Rules are grown from measured case dossiers (audit/zk/PATTERNS.md):
  R1-ISZERO   IsZero(x) used where x is a group point (x=0 != identity)
  R2-BITS     Num2Bits/Num2Bits_strict + output slicing (top bits dropped?)
  R3-PARAM    template parameter (depth/length/...) bound checked at caller?
  R3-CALL     template invocation with symbolic parameter
  R4-DUMMY    scope/message/dummy public signal only in dummy constraint
  R5-CMP      comparator bit-width constant vs compared bound
  R6-ASSERT   assert() is compile-time only
  R7-HINT     <-- witness hint needs its own constraint
  R8-PUBLIC   main public signal list
"""
import json
import os
import re
import sys

RULES = [
    ("R1-ISZERO", re.compile(r"\bIsZero\s*\("),
     "x==0 bound to a group point/identity? test small-order points, not just 0"),
    ("R2-BITS", re.compile(r"\bNum2Bits(_strict)?\s*\("),
     "bit width vs output slice: are top bits dropped? test in=0 vs 2^k alias"),
    ("R3-PARAM", re.compile(r"\btemplate\s+\w+\s*\(\s*[^)]+\s*\)"),
     "template parameter: who calls it, is the upper bound enforced at the call site?"),
    ("R3-CALL", re.compile(r"\b\w+\s*\(\s*[A-Za-z_]\w*(\s*[,)]\s*[A-Za-z_]\w*)*\s*\)\s*\("),
     "template invoked with symbolic parameter: test param=cap+1 / 0"),
    ("R4-DUMMY", re.compile(r"\b(dummy\w*|scope)\b"),
     "public signal only in dummy constraint? vary it and verify digest/nullifier/root"),
    ("R5-CMP", re.compile(r"\b(LessThan|LessEqThan|GreaterThan|GreaterEqThan)\s*\(\s*\d+\s*\)"),
     "comparator width: can the compared value reach 2^b-1 or above? is the constant < 2^b?"),
    ("R6-ASSERT", re.compile(r"\bassert\s*\("),
     "assert() is compile-time only; confirm it rejects the witness or is an assumption"),
    ("R7-HINT", re.compile(r"<--"),
     "witness hint: locate its === constraint; hints alone are unconstrained"),
    ("R8-PUBLIC", re.compile(r"\bcomponent\s+main\b|\bpublic\s*\["),
     "main public signal list: each public input must be bound by a constraint"),
]


def scan(path):
    files = []
    if os.path.isdir(path):
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "build", "target")]
            for n in sorted(names):
                if n.endswith(".circom"):
                    files.append(os.path.join(root, n))
    elif path.endswith(".circom"):
        files.append(path)
    hits = []
    for f in files:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            code_only = line.split('//', 1)[0]
            if not code_only.strip():
                continue
            for rid, rx, question in RULES:
                if rx.search(code_only):
                    hits.append({
                        "file": f, "line": i, "rule": rid,
                        "code": line.strip()[:180], "question": question,
                    })
    return files, hits


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    as_json = "--json" in argv
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    all_files, all_hits = [], []
    for a in args:
        files, hits = scan(a)
        all_files += files
        all_hits += hits
    if as_json:
        print(json.dumps({"files": all_files, "hits": all_hits}, ensure_ascii=False, indent=1))
        return 0
    print(f"files={len(all_files)} hits={len(all_hits)}")
    for f in all_files:
        print(f"READ {f}")
    cur = None
    for h in all_hits:
        if h["file"] != cur:
            cur = h["file"]
            print(f"\n== {cur}")
        print(f"  {h['line']:4d} {h['rule']:10s} {h['code']}")
        print(f"       ? {h['question']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

