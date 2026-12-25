# zk-audit-kit

A first-pass constraint-review kit for [circom](https://docs.circom.io/) circuits: a dependency-free risky-idiom scanner, a measured pattern library, and two scoped case dossiers.

It does **not** find bugs for you. It turns a pile of `.circom` files into a short list of lines with a concrete question for each — so the read produces a reusable pattern, not just "I read it".

## What's here

| File | What it is |
|---|---|
| `zk_gate_scan.py` | Lexical first pass (Python 3 stdlib only). Prints one candidate per risky idiom (R1–R8) with the question to answer. |
| `PATTERNS.md` | Fourteen patterns (P1–P14) distilled from nine case dossiers, each with a one-step test and the measured evidence. |
| `cases/zk-kit.circom.md` | Case dossier: 11 circuits @ `c322e17`, 0 high/medium, 3 Low/Info observations with witness PoCs. |
| `cases/semaphore.md` | Case dossier: `semaphore.circom` @ `1d0388e9`, 0 high/medium, 1 Low/Info depth-bound observation with witness PoC. |
| `cases/poc/` | Harness circuits + witness inputs for the observations in the dossiers. |
| `examples/` + `selftest.sh` | Must-hit / must-not-hit check for the scanner itself. |

## Quick start

```bash
python3 zk_gate_scan.py examples/risky.circom
python3 zk_gate_scan.py /path/to/repo/packages
bash selftest.sh        # 0 hits on safe fixture, all 9 rules on risky fixture
```

Rules: R1 `IsZero`, R2 `Num2Bits`/slice, R3 template parameters, R4 `scope`/`dummy*`, R5 comparator width, R6 `assert`, R7 `<--` hints, R8 `main` public list.

## Cases and PoCs

The case dossiers record what was actually run. The two dossiers included here used circom2 0.2.23 (compiler 2.2.3, wasm) + snarkjs, with circomlib 2.0.5 as the pinned dependency, and record 0 high/medium findings **within their stated scope**. Patterns P7–P14 come from later dossiers (iden3/circuits, keyless-zk-proofs, hash-circuits, longfellow-zk, zk-ballot-stellar); each entry records its own measured evidence and upstream pin. The Low/Info items were not filed upstream as of 2026-12-24 (P12 dossier 2026-12-25). P13/P14 come from blind calibration against published audit reports (Hexens 2025-04; PSE 2024-03).

Witness PoCs are reproducible from `cases/poc/`; they need `circom`/`circom2`, `snarkjs`, and the upstream repo at its pinned commit, plus circomlib 2.0.5. See `cases/poc/README.md`.

## What this is not

- Not an automatic finder, not a fuzzer, not a formal verifier. Each hit is a question, and an unanswered hit means "not read yet".
- Not a claim about any project's security. The dossiers say what was covered and what was not (`范围声明`).
- Not exhaustive. Coverage is the file list recorded in each dossier.

## How the kit grows

Every dossier should add at least one testable pattern to `PATTERNS.md`, or disprove one. A read that leaves the pattern library unchanged is treated as "not finished". The scanner is the mechanical first step; it is intentionally lexical and cheap.

## License

MIT — see `LICENSE`.

