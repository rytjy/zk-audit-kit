#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import json, subprocess, sys

def scan(path):
    out = subprocess.check_output([sys.executable, "zk_gate_scan.py", path, "--json"])
    return json.loads(out)

safe = scan("examples/safe.circom")
assert safe["hits"] == [], safe["hits"]

risky = scan("examples/risky.circom")
rules = {h["rule"] for h in risky["hits"]}
want = {"R1-ISZERO", "R2-BITS", "R3-PARAM", "R3-CALL", "R4-DUMMY",
        "R5-CMP", "R6-ASSERT", "R7-HINT", "R8-PUBLIC"}
missing = want - rules
assert not missing, f"missing rules: {sorted(missing)}; got {sorted(rules)}"
print(f"ok: safe=0 hits; risky={len(risky['hits'])} hits covering all {len(want)} rules")
PY

