# DRW-0014 rev2 独立评审（r1，精简）

只读评审。**不要运行任何命令、不要跑测试套件、不要读中间文件**。只读这 6 个文件：

1. `drawings/DRW-0014.md`（rev2 @7；`drawing_hash=fa9746bd…`，sha256 `55e29785…`，124242 字节）
2. `reviews/DRW-0014.rev1.review.json`（rev1 的 F1 P1 / F2 P1 / F3 P2 / F4 P2）
3. `dispatch/DRW-0014/dry-run.md`（`## rev2 干跑`：44 步、41 负例、G-1…G-6）
4. `dispatch/A1-DRW-0014/run/probe-final.json`（只剩 `E_PLACEHOLDER_MISSING`；评审记录是本次评审的产物，尚不存在，属 G-1，不记 finding）
5. `dispatch/A1-DRW-0014/run/dryrun/summary.json`（44 步）
6. `dispatch/A1-DRW-0014/run/negatives/summary.json`（41 条负例）

## 只判这 6 点

1. **F1**：T01/X-02 是否已不再声称 arch 注册链会拒绝“回滚缺影响面记录”，而是把该判据明确交给 T05 影响面门（`E_IMPACT_MISSING`/major），并保留“缺签字即拒”？这是如实收窄还是删断言？
2. **F2**：T05/X-03、T07/X-02、D-05 是否都改成“三档×四通道×两个被 hold 阻塞的制品”，并说明 PRD/ARCH 注册入口由 `POINTS` 闭集与两个注册测试复跑？图纸里是否还有“四类制品矩阵”的相反声称？
3. **F3**：W-25 是否 `dispatch#impact_gate → arch_impact#check_hold`，W-26 是否 `closure#_impact_hold_findings → arch_impact#check_hold`；EP-14/EP-15 与 W-38…W-41 是否走真实 `flow dispatch → dispatch.once → impact_gate`、`closure check → _impact_hold_findings`，且没有新增 `flow` 模块属主？
4. **F4**：T01/C-05、T02/C-04、T08/C-02 是否都读不可变快照 `arch/ARCH-0001.rev19.md`；`arch rebuild` 是否 `--dry-run`；T08/C-15 是否只声称当前 pin 的 PRD rev33？
5. **ledger#main**：T08 的声明是否已移除、T07 是否接手；T08 是否只做集成/复跑？
6. **形状与证据**：44 步是否都有 `do/intent/expect`；48 交付物是否都有 `infrastructure{owner,reason}`；41 条 wiring 的 `negative.error_code` 是否都在 `KNOWN_REJECT_CODES`，且负例 summary 的 exit 与预期一致；`prd` rev33/hash、`architecture.arch` rev19/hash、`confirmation.drawing_hash` 是否自洽；layers 六层是否等于 ARCH rev19。

不要接受“下游 hold 可以替代 AC-115 回滚影响面判据”的空口解释；如果文本仍让读者以为 arch 注册链会拒绝，记 P1。

## 输出（≤ 20 行）

第一行：`conclusion: pass|pass-with-notes|fail`；第二行：`P0=x P1=x P2=x P3=x`。
然后每条 finding 一行：`- [P级别] 位置 — 问题 — 证据`。没有就写 `findings: 0`。
