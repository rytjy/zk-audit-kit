# ZK 案卷 #2 · semaphore.circom · 2026-12-24

## 范围声明（S-GATE 四字段）
- **对象**：semaphore-protocol/semaphore @ 1d0388e9d877（2026-12-20）；packages/circuits/src/semaphore.circom（3,888 B）、tests/semaphore.test.ts、tests/common.ts、circuits.json；依赖 circomlib 2.0.5 + @zk-kit/binary-merkle-root.circom（同 zk-kit 主分支代码）。
- **方法**：逐行读 + 本地 circom2 0.2.23（compiler 2.2.3）+ snarkjs 实跑（bn128）；编译 Semaphore(10) 且 main public [message, scope]（同 circuits.json 的 pubs 写法）。
- **未做**：Groth16 fullProve / 端到端（只到 witness check）；未读全部 TS 库（只读 generate-proof.ts / verify-proof.ts / group/src/index.ts / contracts/Semaphore.sol 关键段）；未核 4.13.0 artifacts 与 pin 的一致性；未做 32 深度与合约 fork 测试。
- **结论范围**：仅限本轮已读代码与已跑 witness。

## 结论
1 条 Low/Info 约束缺口（有 witness PoC）；无鉴权/越权类结论（电路层无此概念）。

### O1 · merkleProofLength 未约束 ≤ MAX_DEPTH ⇒ depth>MAX_DEPTH 时 merkleRoot=0（Low/Info）
- 电路：semaphore.circom 只校验 secret < l（LessThan(251)），merkleProofLength 直接传给 BinaryMerkleRoot(MAX_DEPTH)，未见上界约束。
- BinaryMerkleRoot 注释明说：depth > MAX_DEPTH 时 out = 0，且 “Make sure to enforce depth <= MAX_DEPTH outside the circuit”；Semaphore 未做这一步。
- PoC（实跑通过）：Semaphore(10)，secret=1，index=0，siblings=10 个 0，message=43，scope=32：
  - depth=0 → merkleRoot = 14272291464647171305716854857059671144399282343430425676437089353517494350488（commitment），wtns check OK
  - depth=11 → merkleRoot = 0，nullifier 不变，wtns check OK
  - depth=255 → merkleRoot = 0，nullifier 不变，wtns check OK
- 下游检查：
  - contracts/Semaphore.sol：verifyProof 检查 depth 1..MAX_DEPTH；若 merkleTreeSize==0 直接 revert（GroupHasNoMembers）；root 必须等于当前 root 或未过期的旧 root；0 从不作为旧 root 存储 ⇒ 链上无法用 root=0 通过。
  - JS packages/proof/src/verify-proof.ts：只检查 merkleTreeDepth 1..32、字段形状、groth16.verify([merkleTreeRoot, nullifier, hash(message), hash(scope)])，不校验 root 归属某 group（按设计由调用方比对）；group/src/index.ts 空组 root 返回 0n。若 off-chain app 直接拿 group.root 比对且 group 为空 ⇒ root=0 匹配，可伪造“空组成员”证明。
  - generate-proof.ts：未传 merkleTreeDepth 时用 merkleProofLength !== 0 ? merkleProofLength : 1（无范围检查）；正常 API 路径不会生成 depth>MAX 的证明，但手写 snarkjs 输入可以。
- 建议：电路内加 merkleProofLength ≤ MAX_DEPTH（LessEqThan），或在文档/JS 层显式阻断；group/verify 或 app 拒绝 root=0 的空组。
- 上游查重：搜 merkleProofLength / MAX_DEPTH 无同题（3 条：PR #1110 是 Merkle proof 拷贝；#683/#480 无关）。
- 未发 issue / 未对外。

## 细节记录
- 公开信号：circuits.json pubs = [message, scope]；message 仅进入 dummySquare 约束（与注释一致）。
- secret 检查：LessThan(251) vs l（l≈2.738e75 < 2^251）；测试有 secret>l 与 secret=r-1 拒绝用例；4 条测试均未覆盖 depth > MAX_DEPTH。
- 编译/witness 命令与输入：cases/poc/sem10.*、in_sem_d0/d11/d255.json、w_sem_*.wtns。
