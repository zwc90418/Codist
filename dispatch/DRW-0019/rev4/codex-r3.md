VERDICT: fail  
P0: 0 / P1: 0 / P2: 1 / P3: 0

r2 的四条原问题均已修正；但 W-08 转交业务证明后，留下 **SKILL_DRIFT 未落实到 green 步骤断言**的缺口。

## P0

0。

## P1

0。八条负例未发现其他“近似码”错配；这是静态合同判断，不代表 CLI 已实测返回这些码。

## P2

1. **C-11 尚未完整承接 W-08 移出的命令漂移拒绝证明。**

   位置：[DRW-0019.md](/F:/codist/drawings/DRW-0019.md:1501) §4.2、§7；`tasks[task_id=T03].steps[run.id=C-11]`、`expected[id=X-07]`、`deliverables[id=D-05]`。

   正文和 W-08 都称 SKILL_DRIFT 由 C-11 证明，但 C-11 只执行 `tests.test_skills_inventory.SkillInventory`，`action/do/expect` 与 X-07 只要求五片、路由、行数、无契约正文及单片加载，即 AC-47 的机器半。D-05 另列的 `SkillDriftProbe` 没有被任何步骤命令执行。C-10 的 red 探针及 C-12 的正常 CLI 退出 0，也不能替代“引用不支持的命令 → SKILL_DRIFT 且阻塞”的 green 回归证明。

   **修正要求：**将漂移反例明确纳入执行目标，并在 green 步骤和对应 `expected` 中写明 AC-48 的拒绝断言，覆盖 REQ-31 所含的模块、子命令及 flag 支持性。可扩充 `SkillInventory` 的明确合同，或执行独立漂移测试；不能只在正文声称 C-11 已承接。

   此项可在本图测试合同内修正，**不必等待领域码登记**。新增全局码仍由 `propose(repair)` 承接；该提议不能替代业务断言。

## P3

0。

## 四项修复与处置判断

| r2 项 | 本轮判断 |
|---|---|
| P1.1 W-08 | 行数越界 → `E_FIELD_OUT_OF_RANGE` 字面成立，原错配已修；业务证明承接见本轮 P2。 |
| P1.2 W-02 | 缺 owner/due 或非法 status → `E_REVIEW_DEBT_SHAPE` 成立；T01/C-06 原样执行 PRD verify，并明确覆盖 p1/p2/p3，处置可接受。 |
| P2.1 W-04 | 已点名字段实际类型与预期类型；合法配置复用由 T02/C-04 承接，原问题已修。 |
| P2.2 D-06 | 已删除；§4.1 和 T02/D-01 明确 T07 保有 CLI 权威、T02 提供通道行为，以及消费前置不满足时由 DRW-0016 repair，原重叠已修。 |

“窄码证明字面拒绝、业务面交给测试”**可以接受**，前提是业务拒绝确实进入可执行步骤及断言。W-02 满足；W-08 尚缺上述一处。

`created_by=T02` 未发现新增违规：现有 [drawing_selfproof.py](/F:/codist/src/codist/drawing_selfproof.py:876) 允许 wiring 落点作为承载模块；`E_ENTRY_RELABELED` 明确排除有本图 wiring 的承载入口；`E_ENTRY_CREATOR_*` 所核的真实任务和落点 authority 均由 T02 满足。这不授予 T02 修改 `review.py` 的权利，也不证明 T07 的消费前置已经实现。

## 已核对项

1. **真实产品面：静态通过。**7 条入口及 e2e 均为产品 CLI，无 unittest；T07 参数与路径语义已明确列为消费前置。
2. **负例码：通过。**8 条不同 CLI 命令，均声明退出 2，使用 5 个已登记码；未发现语义近似替代。W-07 的 BOM 专码仍属待实现合同。
3. **covers：通过。**EP-01→W-01、EP-02→W-02、EP-03→W-03/W-04、EP-04→W-05、EP-05→W-06、EP-06→W-07、EP-07→W-08；覆盖 8/8，`from`、invoke 与 e2e 命令一致。
4. **manual/file 隔离：通过。**AC-22 与 AC-40/43/46/47 未被硬挂 CLI；人工判定未被机器检查替代。
5. **不可变项：通过。**与 rev3 机器块内存比较，scope、milestone、任务 id、完整 traces、forbidden、handover、PRD/ARCH pin 均相同；DRW-0016 相对 HEAD 无差异。
6. **步骤与残留：部分通过。**27 步＝8 red＋19 green；red 均保留 unittest、退出 1、`AssertionError` 和具体方法名。无失效 EP 引用；AC-27/28 的八个 case 均由 T02 点名；AC-73 未虚构 case。业务测试承接缺口见 P2。

本轮仅只读检查及内存 JSON 比较；未改文件、未跑测试套件，未运行 `drawing check/amend`。