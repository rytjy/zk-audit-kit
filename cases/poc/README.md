# PoC inputs

These files reproduce the observations in `../zk-kit.circom.md` and `../semaphore.md`.

They need:
- circom 2.2.3 (the npm `circom2` wasm CLI is enough), snarkjs
- circomlib 2.0.5 circuits
- the upstream repo at its pinned commit:
  - zk-kit: `github.com/PSE/zk-kit.circom` @ `c322e17` (ecdh / unpack-element / poseidon-proof)
  - semaphore: `github.com/semaphore-protocol/semaphore` @ `1d0388e9` (`packages/circuits`) plus the matching `binary-merkle-root.circom`

Compile recipe used in the dossiers: copy the target `.circom` files and circomlib's `circuits/*.circom` into one flat build dir, write a one-line harness (the `*.circom` files here), compile with `circom HARNESS.circom --r1cs --wasm --sym`, then:

```bash
snarkjs wtns calculate HARNESS_js/HARNESS.wasm INPUT.json W.wtns
snarkjs wtns check HARNESS.r1cs W.wtns
snarkjs wtns export json W.wtns W.json
```

Harness map:
- Ecdh: `ecdh_poc.circom` (needs `ecdh.circom` from zk-kit) — `in_t4.json` is the (0, p-1) order-2 input; `in_t1.json` is the privateKey=1 control.
- UnpackElement(5): `unpack5.circom` (needs `unpack-element.circom`) — `in_u0.json` vs `in_u250.json`.
- PoseidonProof(2): `pp2.circom` (needs `poseidon-proof.circom`) — `in_p1.json` vs `in_p2.json`.
- Semaphore(10): `sem10.circom` (needs `semaphore.circom` + `binary-merkle-root.circom`; main public `[message, scope]`) — `in_sem_d0.json`, `in_sem_d11.json`, `in_sem_d255.json`.

