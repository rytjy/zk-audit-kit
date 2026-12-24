# ZK 审计 · 读法模式库（越读越强）

> 立 2026-12-24。解决的问题：读完 11 个 circuit 只记「0 high/medium」，下一次从零开始。
> 规则：**每份案卷至少新增 1 条带实测证据的模式，或证伪 1 条旧模式**；否则不算交付。
> 配套机械入口：`python3 scripts/zk_gate_scan.py <path>`（先扫，再读，不按兴趣读）。

## 增长账

| # | 日期 | 对象 | 规模 | 新增模式 | 复用 |
|---|---|---|---|---|---|
| 1 | 2026-12-24 | zk-kit.circom @ c322e17 | 11 个 .circom | P1 · P2 · P3 · P4 | — |
| 2 | 2026-12-24 | semaphore-protocol/semaphore · semaphore.circom @ 1d0388e9 | 1 文件 + TS 关键段 | P5 · P6 | 复用 P4 → 一步命中 depth 越界 root=0 |

产出计数：模式 0 → 6；可复跑 harness 2 套（cases/poc/）。

## 模式表（每条 = 可复跑测试，不是「注意一下」）

### P1 · IsZero(x) 被当群零点
- 长什么样：`IsZero()(p[0])` / 任意 `IsZero(x)` 用作「是否单位元」。
- 测法：取 x=0 的**非单位元**点。Baby Jubjub：`(0,1)=O` 与 `(0,-1)=p-1`（2 阶）；测 4 阶 / 8 阶点。
- 证据：zk-kit Ecdh，publicKey=(0,p-1)，privateKey=56 → witness 通过，sharedKey=(0,1)（PoC: cases/poc/in_t4.json）。
- 类：Low（除非调用方收不可信公钥）→ 送审看调用方是否校验子群。

### P2 · Num2Bits 位宽 > 输出位数 ⇒ 别名
- 长什么样：`Num2Bits_strict()` 给 254 位，但输出只取 `bits[(n-i-1)*50 + j]`。
- 测法：in=0 与 in=2^(输出总位数) 对比 witness 输出是否相同。
- 证据：zk-kit UnpackElement(5)：in=0 与 in=2^250 都输出 [0,0,0,0,0]（cases/poc/unpack5.*）。
- 类：文档/合同级，看调用方是否自行限界。

### P3 · 公开信号只进 dummy 约束
- 长什么样：`signal dummySquare <== scope * scope;`，scope 不参与 digest/nullifier。
- 测法：同 preimage、换 scope，两份 witness 的 digest/nullifier 是否相同。
- 证据：zk-kit PoseidonProof(2)：scope=1 与 999999999 都过，digest 相同（cases/poc/pp2.*）；semaphore 的 message 同理（只进 dummySquare）。
- 判读：不是缺陷；记「调用方责任」（必须把 scope 放进 public 并校验 nullifier）。

### P4 · 模板参数上界（depth / length / MAX_DEPTH）
- 长什么样：`Semaphore(MAX_DEPTH)` → `BinaryMerkleRoot(MAX_DEPTH)(..., merkleProofLength, ...)`；电路内不见 `merkleProofLength ≤ MAX_DEPTH`。
- 测法：调用处参数 = cap+1、255，看输出是否退化（root=0 / out=0）且 witness 仍通过。
- 证据：BinaryMerkleRoot 注释明说 depth>MAX_DEPTH 时 out=0、需调用方约束（zk-kit 时读到）；semaphore 上实测 Semaphore(10) depth=11 与 255 都过、root=0（cases/poc/in_sem_d11.json）。
- 关键：**只读 zk-kit 时它是「注记」，到 semaphore 变成 O1 —— 这就是复利。**
- 类：Low/Info（链上 Semaphore.sol 挡 root=0；off-chain verifyProof 不校验 root 归属，空组 app 可比对 0）。

### P5 · 比较器位宽 vs 被比较常数
- 长什么样：`LessThan(251)` 配 `l = 2736...`（≈2^251）；secret 上界是否被 251 位盖住。
- 测法：算 `2^b - 1` 与常数大小；输入 = 0、l-1、l、l+1、2^b。
- 证据：semaphore `LessThan(251)`：l<2^251，比较成立；对照测试 secret>l 拒绝。
- 类：若 2^b-1 < 比较常数 ⇒ 恒真绕过，需单独验。

### P6 · assert() 是编译期
- 长什么样：`assert(n > 1 && n <= 5)`、`assert(MAX_DEPTH < 128)`。
- 测法：参数拿越界值直接编译，看是否报错；别把它当运行时输入校验。
- 证据：UnpackElement assert(n>1&&n<=5) 是模板参数断言；输入信号另需约束。

## 读完判据（growth gate，替代「找到几条」）
一份案卷必须同时满足，才算「越读越强」：
1. `zk_gate_scan.py` 跑过，hits 每行回应（✓ 已核 / 不适用 + 理由）。
2. 至少 1 条模式**新增或证伪**，写成 P# 条目带命令与行号（写回本文件）。
3. 上游 issue 查重结果写明（搜了什么词、0 或链接）。
4. 范围声明四字段（对象+commit、覆盖、方法+版本、未做）+ 三桶（PoC / 设计边界 / 已证伪）。
5. 「本轮 0 发现」只能作为结论的一部分，不能作为交付物；交付物是**模式增量 + 可复跑 PoC**。

## 实战顺序（下一靶照这个走）
1. `git clone && git rev-parse HEAD`，记 commit；`package.json` 查 circomlib 版本（2.0.5 已实测）。
2. `python3 scripts/zk_gate_scan.py <repo>/packages` → 按 R1–R8 优先级读：R1/R2/R3-CALL/R5 → R4/R6/R7。
3. 每个候选按对应 P# 的 1 步测法跑 witness（circom2 wasm + snarkjs wtns check）；拒绝也要记「模板:行」。
4. 查 README/注释里的「caller must enforce」—— 这些就是 P3/P4 的入口。
5. 写案卷；把新发现回填这里。

## 机械扫描的 MUT-GATE 自检
- 正：semaphore.circom → 命中 R3-CALL（line 61）、R5（line 41）、R4（signal input scope / dummySquare）；zk-kit unpack-element → R2 + R6；poseidon-proof → R4 dummySquare。
- 负：`/tmp/zkneg/safe.circom`（`b <== a*a`）→ 只命中 R8 main，无 R1–R7。
- 命令：见 scripts/zk_gate_scan.py 头部注释。

