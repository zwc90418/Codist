# DRW-0001 rev24 独立干跑（只读）

> 干跑对象：`dispatch/DRW-0001/rev24/candidate.md`；`revision=24`；`drawing_hash = feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3`（`confirmation` 之前）。
> 评审通道：`codex exec --sandbox read-only --skip-git-repo-check`（独立只读，评审时未修改文件、未提交）。
> 评审时间：2026-10-26T23:5x+08:00。本文件写入后，督导按最终块重签；`confirmation.at` 晚于本文件 mtime，由人工核验（机器门禁不比较时间）。
> 本记录只讨论 rev24；更早的 rev22/rev23 干跑原文在 `dispatch/DRW-0001/rev24/` 与 git 历史里。

## 干跑原文（第五遍，codex 最终答复）

> 结论：**不可签（当前状态）；除签前准备外无阻断。**
>
> 对象确认：revision=24，去掉 confirmation 后哈希为 `feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3`。只读测试选跑 **100 条，全部通过**；未执行需要创建临时目录或写盘的测试，不能据此宣称全量通过。
>
> **p1（阻断签署）**
>
> 1. [candidate.md:2213](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2213)：正式干跑归档仍不是这一稿。`dispatch/DRW-0001/dry-run.md` 没有 rev24，也没有 `feabbf4e`。候选成为正式图纸后会报 `E_DRY_RUN_OPEN`。
>
>    具体改法：归档本次评审，明确对象、revision、完整哈希、复跑范围与缺口处置。按 [drawing_relations.py](/F:/codist/src/codist/drawing_relations.py) 的实际实现：
>    - 首次注册时，全文出现匹配的 **rev24 或哈希前八位**即可通过“这一稿”检查，两者不是同时必需；建议都写。
>    - “缺口”或“gap”标题下的数字编号不得重复。
>    - 每个编号必须在含“处置”或 `disposition` 列的表格中有对应行；对应处置均不得为空，也不得含“未处置／待定／TODO／open”，匹配不区分大小写。
>    - 机器门禁不比较时间；本图要求的 `confirmation.at > dry-run.md mtime` 需要人工核验。
>
> 2. [candidate.md:2633](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2633)：confirmation 仍签的是 `28cfa8da…`，会报 `E_CONFIRMATION_STALE`。
>
>    具体改法：最终块冻结、干跑归档完成后，由操作员重新签署 `drawing_hash`、`capability_ref` 和 `at`。若修改机器块，须使用修改后的新哈希。
>
> 我在内存中模拟候选成为正式图纸，直接调用完整校验，**没有取锁或写盘**；返回恰好上述两项，六个附加检查器全部在位。
>
> **p2（应收口）**
>
> 1. [candidate.md:556](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:556)：W-07 的“HEAD 与链不符时写一条”“账本缺失才退出 2”概括过头。HEAD 缺失或落后且对应 hash 正确时不追加；链损坏、HEAD seq 越界也退出 2。
>
>    具体改法：改为“完整链上、HEAD 对应 seq 的 hash 不一致时追加一次；其余分支按 T02 D-01”。详细分支和真实测试目前正确。
>
> 2. [candidate.md:2615](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2615)：T03 的“写盘步骤只碰 replay”不准确，C-04 明确写 `docs/PROGRESS.md`，C-12 正式校验也有产物物化路径。
>
>    具体改法：区分“账本变更命令只作用于夹具”“进度生成写 docs”“重复正式校验不得新增注册事件”，不要总称所有写盘只碰 replay。
>
> 3. [candidate.md:112](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:112)：新增文件被写成无条件放行；现实现还拒绝基线已有路径及落入其他属主模块的新文件。[candidate.md:1643](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1643) 又称 `prd_checks.py` 不属于任何模块，现行属主实际是 `DRW-0002/T08`。
>
>    具体改法：新增规则注明受 DRW-0002 的基线与全局属主检查约束；夹具说明改为“不属于 T01”，保留原拒绝期望。
>
> 这些摘要问题没有形成第三项注册拒绝；详细规则已有明确权威。
>
> **p3（可选）**
>
> - [candidate.md:2577](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2577) 引用的 receipt 仍标旧候选哈希 `45806cca…`。建议补充其与最终候选的关系，避免误读为本次完整收据。我核对了 `009abd3` 至工作区：生产代码及 C-07/C-16 的三个测试文件无差异，因此没有把原复跑收据判作失效。
>
> 其余逐项核对结果：
>
> - 机器块可解析；12 模块、25 条 wiring、9 入口、7 任务及依赖闭包自洽；scope/traces 钉 PRD rev11，61 REQ／80 AC 数量正确。未发现把 rev8 当当前要求的残留，wiring 已明确不授予写权。
> - T01/T02 的 authority 无重复属主；T07 已删除文档 writes；T05 的 created/modified 独立验收已撤出，C-08 精确限定三条 writes 和一条 forced 回归。29 个引用测试文件均存在且可派生唯一属主。
> - `scope_drift` 的文件判定顺序与候选一致；此外，**声明非法检查会先于文件 forbidden 判定短路**。
> - 冻结快照测试使用 `e7c3fc4…` 和固定 `78e5f8fe…`；里程碑测试确为两次包含断言；revision 两路径已合并，隔离限于 list，未冒称 full 无 stale 混报；busy mock 已隔离 `Ledger.locked()`，真锁测试已断言 stderr 首行。
> - DEC-23…DEC-28 与当前实现及所引收据基本一致。G-43 明确只交规则面；G-45 明确承认与 DRW-0002 旧移交描述的差异，没有伪称已全部对齐。
>
> **实际复跑命令与结果**
>
> 均使用 Python 3.12.9、`-B`、`PYTHONPATH=src`：
>
> - `-m codist.drawing check dispatch/DRW-0001/rev24/candidate.md --stage list --json`：**0，`[]`**。当前候选与正式图纸 hash 不同，因此此命令跳过干跑归档门禁。
> - `-m codist.ledger`、`verify --full --bogus`：均 **3**；后者 stderr 首行为 `E_USAGE: unrecognized arguments: --bogus`。
> - `ledger verify --full`：真账本、replay 均 **0**；tampered **2**，首行 `E_SEGMENT_TAMPERED`。
> - `scope_drift check` 三份 diff：import-only **0**，impl-line **2**，undeclared **2**。
> - `prd check prd/PRD-0001.md`：**0，有未来能力的 warning**；`milestones check docs/MILESTONES.draft.md`：**0**。
> - no-ledger 上 `ledger rotate`／`recover`／`plan --check`：分别 **2／2／3**。
> - unittest：`test_scope_reverse`、`test_milestones_propose_prd`、`test_ledger_busy`、`SegmentRuleTest`：**19 条通过**。
> - T05 C-08 的四个精确测试目标：**4 条通过**。
> - `test_dsh_bridge`、`test_scope_drift_rev22`、`CapabilityTableTest`、`ServerMessageTest`：**44 条通过**。
> - `test_scope_drift` 中无需临时目录的 28 条，加分层静态检查 5 条：**33 条通过**。
> - 所有 C 命令中的显式 unittest 目标均成功加载，无缺失目标。
>
> 真实持锁、合并后的 revision 测试、注册幂等、账本切段／恢复／整轮 E2E、全量 discover，以及 `plan --check` 等会开锁文件的命令，均因只读约束**未复跑**。对它们做的是代码与真实断言核对。全程未修改文件、创建临时目录或提交 Git。
> tokens used
> 168,784
> 结论：**不可签（当前状态）；除签前准备外无阻断。**
>
> 对象确认：revision=24，去掉 confirmation 后哈希为 `feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3`。只读测试选跑 **100 条，全部通过**；未执行需要创建临时目录或写盘的测试，不能据此宣称全量通过。
>
> **p1（阻断签署）**
>
> 1. [candidate.md:2213](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2213)：正式干跑归档仍不是这一稿。`dispatch/DRW-0001/dry-run.md` 没有 rev24，也没有 `feabbf4e`。候选成为正式图纸后会报 `E_DRY_RUN_OPEN`。
>
>    具体改法：归档本次评审，明确对象、revision、完整哈希、复跑范围与缺口处置。按 [drawing_relations.py](/F:/codist/src/codist/drawing_relations.py) 的实际实现：
>    - 首次注册时，全文出现匹配的 **rev24 或哈希前八位**即可通过“这一稿”检查，两者不是同时必需；建议都写。
>    - “缺口”或“gap”标题下的数字编号不得重复。
>    - 每个编号必须在含“处置”或 `disposition` 列的表格中有对应行；对应处置均不得为空，也不得含“未处置／待定／TODO／open”，匹配不区分大小写。
>    - 机器门禁不比较时间；本图要求的 `confirmation.at > dry-run.md mtime` 需要人工核验。
>
> 2. [candidate.md:2633](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2633)：confirmation 仍签的是 `28cfa8da…`，会报 `E_CONFIRMATION_STALE`。
>
>    具体改法：最终块冻结、干跑归档完成后，由操作员重新签署 `drawing_hash`、`capability_ref` 和 `at`。若修改机器块，须使用修改后的新哈希。
>
> 我在内存中模拟候选成为正式图纸，直接调用完整校验，**没有取锁或写盘**；返回恰好上述两项，六个附加检查器全部在位。
>
> **p2（应收口）**
>
> 1. [candidate.md:556](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:556)：W-07 的“HEAD 与链不符时写一条”“账本缺失才退出 2”概括过头。HEAD 缺失或落后且对应 hash 正确时不追加；链损坏、HEAD seq 越界也退出 2。
>
>    具体改法：改为“完整链上、HEAD 对应 seq 的 hash 不一致时追加一次；其余分支按 T02 D-01”。详细分支和真实测试目前正确。
>
> 2. [candidate.md:2615](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2615)：T03 的“写盘步骤只碰 replay”不准确，C-04 明确写 `docs/PROGRESS.md`，C-12 正式校验也有产物物化路径。
>
>    具体改法：区分“账本变更命令只作用于夹具”“进度生成写 docs”“重复正式校验不得新增注册事件”，不要总称所有写盘只碰 replay。
>
> 3. [candidate.md:112](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:112)：新增文件被写成无条件放行；现实现还拒绝基线已有路径及落入其他属主模块的新文件。[candidate.md:1643](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1643) 又称 `prd_checks.py` 不属于任何模块，现行属主实际是 `DRW-0002/T08`。
>
>    具体改法：新增规则注明受 DRW-0002 的基线与全局属主检查约束；夹具说明改为“不属于 T01”，保留原拒绝期望。
>
> 这些摘要问题没有形成第三项注册拒绝；详细规则已有明确权威。
>
> **p3（可选）**
>
> - [candidate.md:2577](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2577) 引用的 receipt 仍标旧候选哈希 `45806cca…`。建议补充其与最终候选的关系，避免误读为本次完整收据。我核对了 `009abd3` 至工作区：生产代码及 C-07/C-16 的三个测试文件无差异，因此没有把原复跑收据判作失效。
>
> 其余逐项核对结果：
>
> - 机器块可解析；12 模块、25 条 wiring、9 入口、7 任务及依赖闭包自洽；scope/traces 钉 PRD rev11，61 REQ／80 AC 数量正确。未发现把 rev8 当当前要求的残留，wiring 已明确不授予写权。
> - T01/T02 的 authority 无重复属主；T07 已删除文档 writes；T05 的 created/modified 独立验收已撤出，C-08 精确限定三条 writes 和一条 forced 回归。29 个引用测试文件均存在且可派生唯一属主。
> - `scope_drift` 的文件判定顺序与候选一致；此外，**声明非法检查会先于文件 forbidden 判定短路**。
> - 冻结快照测试使用 `e7c3fc4…` 和固定 `78e5f8fe…`；里程碑测试确为两次包含断言；revision 两路径已合并，隔离限于 list，未冒称 full 无 stale 混报；busy mock 已隔离 `Ledger.locked()`，真锁测试已断言 stderr 首行。
> - DEC-23…DEC-28 与当前实现及所引收据基本一致。G-43 明确只交规则面；G-45 明确承认与 DRW-0002 旧移交描述的差异，没有伪称已全部对齐。
>
> **实际复跑命令与结果**
>
> 均使用 Python 3.12.9、`-B`、`PYTHONPATH=src`：
>
> - `-m codist.drawing check dispatch/DRW-0001/rev24/candidate.md --stage list --json`：**0，`[]`**。当前候选与正式图纸 hash 不同，因此此命令跳过干跑归档门禁。
> - `-m codist.ledger`、`verify --full --bogus`：均 **3**；后者 stderr 首行为 `E_USAGE: unrecognized arguments: --bogus`。
> - `ledger verify --full`：真账本、replay 均 **0**；tampered **2**，首行 `E_SEGMENT_TAMPERED`。
> - `scope_drift check` 三份 diff：import-only **0**，impl-line **2**，undeclared **2**。
> - `prd check prd/PRD-0001.md`：**0，有未来能力的 warning**；`milestones check docs/MILESTONES.draft.md`：**0**。
> - no-ledger 上 `ledger rotate`／`recover`／`plan --check`：分别 **2／2／3**。
> - unittest：`test_scope_reverse`、`test_milestones_propose_prd`、`test_ledger_busy`、`SegmentRuleTest`：**19 条通过**。
> - T05 C-08 的四个精确测试目标：**4 条通过**。
> - `test_dsh_bridge`、`test_scope_drift_rev22`、`CapabilityTableTest`、`ServerMessageTest`：**44 条通过**。
> - `test_scope_drift` 中无需临时目录的 28 条，加分层静态检查 5 条：**33 条通过**。
> - 所有 C 命令中的显式 unittest 目标均成功加载，无缺失目标。
>
> 真实持锁、合并后的 revision 测试、注册幂等、账本切段／恢复／整轮 E2E、全量 discover，以及 `plan --check` 等会开锁文件的命令，均因只读约束**未复跑**。对它们做的是代码与真实断言核对。全程未修改文件、创建临时目录或提交 Git。

## 缺口清单

1. 图级干跑归档不是这一稿：`dispatch/DRW-0001/dry-run.md` 没有 rev24 / feabbf4e，首次注册会报 E_DRY_RUN_OPEN。
2. confirmation 仍签旧块 `28cfa8da…`，full 校验报 E_CONFIRMATION_STALE。
3. p2：W-07 的“HEAD 与链不符时写一条 / 账本缺失才退 2”概括过头，与 T02 D-01 的完整分支不一致。
4. p2：T03 的 transaction 总称“写盘只碰 replay”，与 C-04 写 `docs/PROGRESS.md`、C-12 物化产物不符。
5. p2：正文新增文件规则写成无条件放行，未注明受 DRW-0002 基线与全局属主约束；`prd_checks.py` 的属主已是 DRW-0002/T08。
6. p3：T03 收据里的候选哈希仍是旧的 `45806cca…`。

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 图级干跑归档不是这一稿 | 本文件已写入对象、revision=24、完整哈希与逐条处置；门禁路径为 `dispatch/DRW-0001/dry-run.md` |
| 2 | confirmation 仍签旧块 | 本文件写完后按最终块重算 `drawing_hash` / `capability_ref` 并写入实际 `at`，见 `drawings/DRW-0001.md` |
| 3 | W-07 的概括过头 | 登记 G-46（owner=supervisor，到期 rev16）；详细分支以 T02 D-01 与 `tests.test_ledger_recover` 为准 |
| 4 | T03 的 transaction 总称过宽 | 登记 G-47（owner=supervisor，到期 rev16）；账本变更只碰夹具、进度写 docs、重复校验不得新增事件，三者分开表述 |
| 5 | 新增文件规则写成无条件放行 | 登记 G-48（owner=supervisor，到期 rev16）；现行判定以 DRW-0002 的基线与全局属主为准，`prd_checks.py` 归 DRW-0002/T08 |
| 6 | T03 收据的候选哈希过期 | 已更新为 `feabbf4e…`，并注明复跑基线 `009abd3` 与最终候选只有合同文本差异 |

## 人工核验

- 本文件写入时间：2026-10-26T23:5x+08:00；签署时间见 `drawings/DRW-0001.md` 的 `confirmation.at`，晚于本文件 mtime。
- 机器门禁只检查稿次标记、缺口编号与处置表，不比较 mtime；时间先后是本记录的人工核验项。
- 干跑未执行需要临时目录/写盘的测试（真实持锁、重放、E2E 等）；这些已在督导的可写环境复跑，结果见 `dispatch/DRW-0001/T03/receipt.md` 与收据表。


## DRW-0001 rev25（handover-only）

rev25 只加 handover[]（plan_model/milestones/plan → DRW-0004，ledger_store → DRW-0010），不改需求、范围、任务与模块；无新增编号缺口。
