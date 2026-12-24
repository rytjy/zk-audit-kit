# ZK 案卷 #1 · zk-kit.circom（2026-12-24）

## 范围声明（S-GATE 四字段）
- **对象**：zk-kit/zk-kit.circom（README 指向 privacy-scaling-explorations/zk-kit.circom）main @ c322e17468dd601729a2c6544807c742939553ab（2026-11-16T19:13:24Z）；依赖 circomlib 2.0.5（package.json ^2.0.5）。
- **覆盖**：11 个 .circom 全部读过（ecdh / unpack-element / poseidon-proof / lean-imt-plus / lean-imt-plus-sha256 / poseidon-cipher / float / safe-comparators / binary-merkle-root / binary-merkle-root-sha256 / lazytower-hash-chain）。
- **方法**：逐行读 + 本地 circom2 0.2.23（compiler 2.2.3，wasm）+ snarkjs wtns calculate / wtns check 实跑（bn128，PoC 在 cases/poc/）。
- **未做**：形式化证明、circomspect、其他域（secq256r1 只读测试未跑）、完整 test suite、协议层（密钥复用/经济/前端）分析；结论仅到「约束是否允许该 witness」层。

## 结论
首轮**未见可提交的 high/medium 新问题**；1 条可复现输入问题（Ecdh），1 条别名（UnpackElement），1 条设计边界（PoseidonProof）。3 个昨日未读电路：无新 soundness 问题；1 个怀疑点被证伪。

### O1 · Ecdh：小阶点 (0, -1) 被当零点，sharedKey 恒为 (0,1)（Low）——有 PoC
- 位置：packages/ecdh/src/ecdh.circom（无 publicKey 校验）+ circomlib 2.0.5 escalarmulany.circom 的 zeropoint = IsZero()(p[0])：x=0 即把点替换为 BASE8，输出强制为单位元 O=(0,1)。
- Baby Jubjub 上 x=0 的点有两个：(0,1)=O 与 **(0,-1)=p-1**（2 阶点）。后者不是零点。
- PoC（实跑通过）：privateKey=56（8×7，已 prune 低位），publicKey=[0, p-1] → witness 通过 wtns check，输出 sharedKey=(0,1)。
  - snarkjs wtns calculate ecdh_poc_js/ecdh_poc.wasm in_t4.json w_t4.wtns
  - snarkjs wtns check ecdh_poc.r1cs w_t4.wtns → WITNESS IS CORRECT
  - witness[1..2] = ["0","1"]
- 对照：privateKey=1, publicKey=G → sharedKey=G；privateKey=8 → 8G（均通过）。
- 其余小阶点：4 阶（y=0）与 8 阶点 witness 生成失败（MontgomeryDouble line 138 assert），即被（偶然）拒绝。
- 影响：调用方若接受不可信 publicKey，攻击者可把共享密钥钉死为单位元（公开常量）⇒ 无保密性。是否算问题取决于调用方是否保证公钥可信；zk-kit 文档未写此假设。上游无同题 issue（搜 ecdh: 仅 #10 closed docs）。
- 可报对象：zk-kit.circom（ecdh）或 circomlib EscalarMulAny。

### O2 · UnpackElement(n)：低 50n 位以外被静默截断（doc/合同级）——有 PoC
- 位置：packages/utils/src/unpack-element.circom：Num2Bits_strict() 给 254 位，但只输出 [(n-i-1)*50 .. +49]；n=5 丢掉 bits[250..253]，n<5 丢更多（n=3 丢 bits[150..253]）。
- PoC（实跑）：UnpackElement(5)，in=0 与 in=2^250 均通过 wtns check，输出同为 [0,0,0,0,0]（2^250 < p）。
- 判读：若调用方只放 <2^(50n) 的值，这是预期截断；但注释说 convert a single field element into multiple 50-bit elements，未写「丢高位/非单射」。上游无 unpack issue。建议：文档写明，或加高位约束/断言。

### O3 · PoseidonProof：scope 只进 dummySquare，不绑定 digest（设计边界，非缺陷）——有 PoC
- 位置：packages/poseidon-proof/src/poseidon-proof.circom：digest <== Poseidon(N)(preimages)，dummySquare <== scope*scope；无其他 scope 约束。
- PoC（实跑）：PoseidonProof(2)，preimages=[1,2]，scope=1 与 scope=999999999 均 wtns check 通过，digest 同为 7853200120776062878684798364095072458815029376092732009249414926327459813530。
- 判读：如注释所说，nullifier 由外部用 scope 计算；电路本身不防重放。调用方必须把 scope 放进公开信号并校验 nullifier（或用 main public 列表），否则同一 proof 可跨 scope 重放。是否写 issue：建议只作 doc 提示，不单开。

### 昨日未读 3 个电路（O4-O6）
- **binary-merkle-root**：已含 #25 的 Num2Bits(MAX_DEPTH)(index) 修复；depth > MAX_DEPTH 时 out=0 为注释明示未强制（调用方必须约束 depth ≤ MAX_DEPTH）。小观察：index 只编码 MAX_DEPTH 位，depth < MAX_DEPTH 时高位不影响 root（index < 2^depth 未约束）——标准 Merkle 路径性质，但如果外部协议把 index 当唯一序号/派生 nullifier 需自行约束。
- **binary-merkle-root-sha256**：depthMatches + isMaxDepth === 1 正确强制 depth ≤ MAX_DEPTH；assert(MAX_DEPTH < 128)；512-bit Sha256(512) 在 circomlib 2.0.5 是 nBits 口径；无新问题。同 O4 的 index 高位注记适用。
- **lazytower-hash-chain**：疑点 PickOne(N) 依赖 Multiplexer 保证 sel<N —— 核对 circomlib 2.0.5：Multiplexer 用 Decoder(nIn) + dec.success === 1，sel≥nIn 时 witness 失败，疑点**证伪**。LeadingOnes / ComputeDataHeightAndLevelLengthArray / CheckMerkleProofAndComputeRoot 首轮约束读下来无新 soundness 问题；未做形式化与全测试。

## 上游 issue 对照（zk-kit.circom，共 36 条，open 7 条）
- open：#36 safe-comparators 范围绕过、#35 float 约束、#32/#29 poseidon-cipher padding、#28 CI、#21 float、#13 noop assert、#12 circomspect。**与 O1-O3 不重复**。
- 已确认不在册：ecdh subgroup、unpack 别名、poseidon-proof scope（搜索 ecdh/subgroup/unpack/scope 无对题）。

## 下一步
- 待她点头：是否把 O1 提给 zk-kit.circom（附本 PoC 输入与命令）——未发任何 issue/评论。
- 重复跑：命令与输入在 cases/poc/（in_t4.json / ecdh_poc.* / unpack5.* / pp2.*）。
