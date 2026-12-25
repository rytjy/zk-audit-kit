# ZK 审计 · 读法模式库（越读越强）

> 立 2026-12-24。解决的问题：读完 11 个 circuit 只记「0 high/medium」，下一次从零开始。
> 规则：**每份案卷至少新增 1 条带实测证据的模式，或证伪 1 条旧模式**；否则不算交付。
> 配套机械入口：`python3 scripts/zk_gate_scan.py <path>`（先扫，再读，不按兴趣读）。

## 增长账

| # | 日期 | 对象 | 规模 | 新增模式 | 复用 |
|---|---|---|---|---|---|
| 1 | 2026-12-24 | zk-kit.circom @ c322e17 | 11 个 .circom | P1 · P2 · P3 · P4 | — |
| 2 | 2026-12-24 | semaphore-protocol/semaphore · semaphore.circom @ 1d0388e9 | 1 文件 + TS 关键段 | P5 · P6 | 复用 P4 → 一步命中 depth 越界 root=0 |
| 3 | 2026-12-24 | iden3/circuits @ 4c47c4a9 | 71 .circom（读 16 文件） | P7 · P8 | 复用 P5 → 命中 O1（assert 上界 256 溢出 8 位比较器） |
| 4 | 2026-12-24 | aptos-labs/keyless-zk-proofs @ c7759a34 | 54 .circom（读 keyless 558 行 + helpers） | P9 | — |
| 5 | 2026-12-24 | bkomuves/hash-circuits @ 2a4bd4a2 | 52 .circom（读 40+ 文件 / 5253 行） | P10 | 无（新类：输入范围约束缺席；同仓 sha256_bytes 为正面样本） |
| 6 | 2026-12-24 | longfellow-zk/longfellow-zk @ fde2947a | rust 940 + lib 373（读 v1/v2 verifier） | P11 | 上游 #145「open 但已修」→ 查重先核 HEAD |
| 7 | 2026-12-25 | Muyideen-js/zk-ballot-stellar @ 450893cc | 69 blobs（读 22 文件） | P12 | — |
| 8 | 2026-12-25 | ava-labs/EncryptedERC @ 112183dd（校准 #1，Hexens 2025-04 对分） | 5 .circom + circomlib（读 components 381 行） | P13 | 证伪：校准 0/3，未命中 ETRP-16/18 |
| 10 | 2026-12-25 | zk-email-verify @ 1f28986e（校准 #3，yacademy 对分） | 8/11 文件全读 | P15 | 命中 2/6（Base64 非法字符、Modulo max_abs_value） |
| 9 | 2026-12-25 | anon-aadhaar @ bbdfd9d（校准 #2，PSE 2024-03 对分；错锁 fix commit） | 7 .circom + zk-email 6.1.1 | P14 | 0/5（无效：审的是修复后代码） |

产出计数：模式 0 → 15；可复跑 harness 3 套（本仓 cases/poc/；其余见各案卷记录）。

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

### P7 · assert 上界 vs 下游常数位宽（P5 的常数端）
- 长什么样：`assert(maxValueArraySize <= 256)` 配 `LessThan(8)([x, maxValueArraySize + 1])`。
- 测法：算 `(C+k)` 是否 `>= 2^b`（这里 C+1=257 > 255）；把参数设到 assert 允许的最大值，跑一个合法输入。
- 证据：iden3 `arraySizeValidator.circom`：T(255) + `valueArraySize=0/operator=0` → witness OK out=1；T(256) + 同输入 → `Assert Failed (Num2Bits_2 line:38 / LessThan_3 line:96 / ArraySizeValidator_11 line:38)`；T(256) + `valueArraySize=1/operator=4` → OK out=1（/tmp/iden3poc/）。
- 判读：合法 witness 被拒（unsatisfiable），不是伪造；生产中用 64 不受影响 → Info。
- 类：模板守卫 off-by-k；修法是 `<= 254` 或 `LessThan(9)`。

### P8 · ForceEqualIfEnabled 的 enabled 来源（线性约束会被优化掉）
- 长什么样：`ForceEqualIfEnabled(enabled, [a,b])` 里 enabled 若是纯线性常数（或调用方直接传 1），约束可被优化删除 → 等于没检查。
- 测法：grep 每个 `ForceEqualIfEnabled(` 的首参：必须来自 `SafeOne()` 或 `AddBinaryTag()`（或由它们推）；同时 grep `ForceBinary` / `ForceMaxbit` 是否被调用（伪造 tag）。
- 证据：iden3 `safeOne.circom` 注释明说线性约束在优化阶段会被删；全仓 ForceEqualIfEnabled 首参均为 `one=SafeOne()` 或 `AddBinaryTag` 结果；`tags-managing.circom` 的 `ForceBinary*` 全仓 0 调用（✓ 无违规）。
- 类：读取顺序上先看 enabled 来源，再看比较内容。

### P9 · 并列字段检查矩阵（copy-paste drift）
- 长什么样：同一模板里有 N 个同构字段（aud/uid/iss/iat/nonce/ev/extra），各有一串相同检查；其中某字段的检查被复制粘贴到别的字段上，漏掉一格。
- 测法：把「每字段应有的检查」做成矩阵（AssertIsSubstring(payload) / AssertIsSubstring(string_bodies) / EnforceNotNested / start_char / name 检查），用 grep 逐格填；空格或重复行就是候选，再对照参数名确认。
- 证据：keyless.circom `EnforceNotNested` grep 7 行 → 行 411 写的是 `iss_index`（与 378 重复），iat 没有 EnforceNotNested；iat 也缺 `string_bodies` 断言（只有 iat_start_char===0）。案件 #4 O1，Low/Info。
- 判读：签名载荷里若有可被选中的嵌套字段才可利用；未跑整条 witness PoC（RSA+SHA 大电路）。


### P10 · 字节/位输入数组缺范围约束（≥2^w 折叠）
- 长什么样：模板把 `inp_bytes[n]` / `inp_bits[n]` 直接加权组装成字（`acc += inp_bytes[u]*(256**q)`）或把位数组直接喂进 XOR/add，却没有 `ToBits(8)` / `Num2Bits` 约束。
- 测法：给某一个输入加 `2^w`（blake2s/sha256 字宽 32，blake2b 64），或把某位 0 改 2，跑 witness 看 ① wtns check 通过 ② 输出与标准向量相同；再对照 hashlib。
- 证据：hash-circuits 案卷 #5（/tmp/hashpoc/blake2poc/）：Blake2s_bytes(1) [0] vs [2^32] 同 digest e34d74db…64bea；Blake2b_bytes(1) [0] vs [2^64] 同 digest 03170a2e…1314；Sha256_hash_bits(8) [0]*8 vs [2,0,…] 同 digest 6e340b9c…（三组 wtns check 均 OK）。
- 机制：下游 `Bits33/34/35/66` 只验 `inp === sum + 高位*2^w` 且 `out_word = 低 w 位`，消息字加 2^w 被布尔高位吸收，后续约束完全一致。
- 判读：纯 preimage 场景 = 输入 malleability（同 digest 两份有效 witness）；若同一输入数组还进了别的公开信号/约束 ⇒ 可升级。同仓 `Sha256_hash_bytes` / `SHA3_*_bytes` 走 ToBits(8) 是正面样本。
- 一步 grep：`grep -nE "inp_bytes|inp_bits" *.circom` → 对每个直接加权/直接运算的输入确认有无 ToBits/Num2Bits。

### P11 · open issue ≠ 未修（查重时先核 HEAD 源码行）
- 长什么样：上游 open issue 指向某文件某行；但仓库可能已改名/重构/修掉，issue 只是没人关。
- 测法：`gh api repos/<repo>/issues?state=open` 取标题+正文 → 按正文给出的旧路径/旧行 `gh api contents/<path>` 拉 HEAD 并 grep 原判断式（或 `git log -- <旧路径>`）。
- 证据：longfellow-zk #145（open，2026-04-09，称 `lib/proto/circuit.h:215/220` 的 `g > max_g` / `hl > nw` 是 off-by-one）——HEAD 无该文件，现为 `lib/proto/circuit_reader.h:198 if (g >= max_g)`、`:203 if (hl >= nw || hr >= nw)`；#224/#215 的修复提案 #225 也已 open。→ 不能当「当前可交的 bug」。
- 判读：open 状态只说明没人关；不核 HEAD 就上报会撞「已修」。

### P12 · README/模板残留与实现不一致（claim-vs-code）
- 长什么样：README 的「guardrails / 权限 / 存储键 / 测试数」仍是 zk-starter 模板措辞，和合约代码、威胁模型互相矛盾。
- 测法：把 README 每个断言（谁能调哪个函数 / key 是什么 / 测试多少条）与 lib.rs 函数签名与存储 enum、package.json scripts、#[test] 计数逐项对照；grep 模板术语（reporter / ConflictingReading / owner）。
- 证据：zk-ballot-stellar @ 450893cc：README:217「Only reporter can cast」vs cast_vote（lib.rs:281）无 require_auth（README:207 自写 anyone, no auth；全仓 grep reporter 仅此一处）；README:214「(poll_id, nullifier) pair」vs DataKey::Nullifier(U256) 单键（lib.rs:75,:299；功能等价因 nullifier 含 pollId）；README:370「61 total」vs package.json test=5+6+25=36（+demo 13=49）。
- 判读：文档级 Low/Info，不影响 soundness；但会误导集成方（以为只有白名单 relayer 能提交）。出现「模板残留」字样时，整段 guardrails 逐条重核。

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

### P13 · 库模板不校验点 → 调用方必须在每个入口 BabyCheck
- 长什么样：circomlib 的 `BabyAdd` / `BabyDbl` / `BabyPbk` 不调用 `BabyCheck`，直接吃任意 (x,y) 跑曲线公式；只有 caller 主动调 `BabyCheck` 才挡得住 off-curve 点。
- 测法：对每个把点喂进 `BabyAdd`/`BabyPbk`/`EscalarMul*` 的 signal 入口 grep 是否有 `BabyCheck`（或 `CheckPublicKey`）；构造 x/y 不满足曲线方程的 witness，看是否被拒。
- 证据：ava-labs/EncryptedERC `112183dd` 的 `circom/components.circom`（ElGamalEncrypt pk/msg、ElGamalDecrypt c1/c2、CheckPCT publicKey/authKey、CheckReceiverValue C1/C2、CheckValue C1/C2 都调了 `BabyCheck()`）；Hexens 2025-04 报告 **ETRP-16 Medium**（「Missing Curve Validation in BabyJubjub Circom Implementation」，路径 `circom/components.circom`, `circom/circomlib/babyjub.circom`）——修法即「在点运算模板开头加 BabyCheck()」。
- 判读：库自身的 input assumption 不写在代码里；审计时把「每个点入口是否 BabyCheck」做成表。

### P14 · 派生尺寸的奇偶/取整条件 vs 模板参数
- 长什么样：为凑 Poseidon 输入上限把两个 chunk 合成一个：`poseidonInputSize = k\2 (+1 if k%2)`，再写 `if (i == poseidonInputSize-1 && poseidonInputSize % 2 == 1)` 去处理尾块。
- 坑：判断用的是**派生后尺寸**的奇偶，不是**原参数 k** 的奇偶；k=17 时碰巧都奇（poseidonInputSize=9 奇），k 为偶时两者不等，尾块走错分支 → 少合并/漏输入。
- 测法：对每个从模板参数派生的 size/parity（`k\2`、`+1`、`log2Ceil(k)`）把 k 换成 16/17/18/32 编译对比输入长度是否覆盖满。
- 证据：anon-aadhaar scope commit `c4ef0180` 的 `signature.circom:71`（`poseidonInputSize % 2 == 1`；修复改 `k % 2 == 1`，PSE 审计 2024-03 M1）；fix commit `bbdfd9d` 已改。
- 类：Medium（k 改变后哈希输入不完整 ⇒ pubkeyHash 与合约存值错位或未绑定）。

### P15 · lookup 表 / 选择器无「成员约束」→ 非法输入静默映射默认值
- 长什么样：用一连串 range 比较 + 乘法把字符映射到 base64 值（`range_AZ + range_az + range_09 + equal_plus + equal_slash`），但从不约束这些分支恰好命中一个；非法输入所有 range 为 0 ⇒ 输出 0（= 'A'）。
- 测法：对每个 lookup/selector 取一个明显非法的输入（base64：'#'=35、'='=61、0），看输出是否仍是合法值；等价检查 `range_AZ + range_az + range_09 + equal_plus + equal_slash === 1`。
- 证据：zk-email-verify @ 1f28986e `circuits/helpers/base64.circom:12-65 Base64Lookup`（yacademy 审计 issue #1「Missing constraint for illegal characters」）；`Base64Decode` 的 in 未做字母表成员约束。
- 类：Low/Medium（与 P10 同类不同层：P10 是位宽折叠，这条是枚举成员缺失）。

## 机械扫描的 MUT-GATE 自检
- 正：semaphore.circom → 命中 R3-CALL（line 61）、R5（line 41）、R4（signal input scope / dummySquare）；zk-kit unpack-element → R2 + R6；poseidon-proof → R4 dummySquare。
- 负：`/tmp/zkneg/safe.circom`（`b <== a*a`）→ 只命中 R8 main，无 R1–R7。
- 命令：见 scripts/zk_gate_scan.py 头部注释。

