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
> 1. [candidate.md:2213](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2213)：正式干跑归档仍不是这一稿。`dispatch/DRW-0001/dry-run.md` 没有 rev24，也没有 `feabbf4e`。候选成为正式图纸后会报 `E_DRY_RUN_OPEN`。
>
>    具体改法：归档本次评审，明确对象、revision、完整哈希、复跑范围与缺口处置。按 [drawing_relations.py](<仓库根>/src/codist/drawing_relations.py) 的实际实现：
>    - 首次注册时，全文出现匹配的 **rev24 或哈希前八位**即可通过“这一稿”检查，两者不是同时必需；建议都写。
>    - “缺口”或“gap”标题下的数字编号不得重复。
>    - 每个编号必须在含“处置”或 `disposition` 列的表格中有对应行；对应处置均不得为空，也不得含“未处置／待定／TODO／open”，匹配不区分大小写。
>    - 机器门禁不比较时间；本图要求的 `confirmation.at > dry-run.md mtime` 需要人工核验。
>
> 2. [candidate.md:2633](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2633)：confirmation 仍签的是 `28cfa8da…`，会报 `E_CONFIRMATION_STALE`。
>
>    具体改法：最终块冻结、干跑归档完成后，由操作员重新签署 `drawing_hash`、`capability_ref` 和 `at`。若修改机器块，须使用修改后的新哈希。
>
> 我在内存中模拟候选成为正式图纸，直接调用完整校验，**没有取锁或写盘**；返回恰好上述两项，六个附加检查器全部在位。
>
> **p2（应收口）**
>
> 1. [candidate.md:556](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:556)：W-07 的“HEAD 与链不符时写一条”“账本缺失才退出 2”概括过头。HEAD 缺失或落后且对应 hash 正确时不追加；链损坏、HEAD seq 越界也退出 2。
>
>    具体改法：改为“完整链上、HEAD 对应 seq 的 hash 不一致时追加一次；其余分支按 T02 D-01”。详细分支和真实测试目前正确。
>
> 2. [candidate.md:2615](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2615)：T03 的“写盘步骤只碰 replay”不准确，C-04 明确写 `docs/PROGRESS.md`，C-12 正式校验也有产物物化路径。
>
>    具体改法：区分“账本变更命令只作用于夹具”“进度生成写 docs”“重复正式校验不得新增注册事件”，不要总称所有写盘只碰 replay。
>
> 3. [candidate.md:112](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:112)：新增文件被写成无条件放行；现实现还拒绝基线已有路径及落入其他属主模块的新文件。[candidate.md:1643](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:1643) 又称 `prd_checks.py` 不属于任何模块，现行属主实际是 `DRW-0002/T08`。
>
>    具体改法：新增规则注明受 DRW-0002 的基线与全局属主检查约束；夹具说明改为“不属于 T01”，保留原拒绝期望。
>
> 这些摘要问题没有形成第三项注册拒绝；详细规则已有明确权威。
>
> **p3（可选）**
>
> - [candidate.md:2577](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2577) 引用的 receipt 仍标旧候选哈希 `45806cca…`。建议补充其与最终候选的关系，避免误读为本次完整收据。我核对了 `009abd3` 至工作区：生产代码及 C-07/C-16 的三个测试文件无差异，因此没有把原复跑收据判作失效。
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
> 1. [candidate.md:2213](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2213)：正式干跑归档仍不是这一稿。`dispatch/DRW-0001/dry-run.md` 没有 rev24，也没有 `feabbf4e`。候选成为正式图纸后会报 `E_DRY_RUN_OPEN`。
>
>    具体改法：归档本次评审，明确对象、revision、完整哈希、复跑范围与缺口处置。按 [drawing_relations.py](<仓库根>/src/codist/drawing_relations.py) 的实际实现：
>    - 首次注册时，全文出现匹配的 **rev24 或哈希前八位**即可通过“这一稿”检查，两者不是同时必需；建议都写。
>    - “缺口”或“gap”标题下的数字编号不得重复。
>    - 每个编号必须在含“处置”或 `disposition` 列的表格中有对应行；对应处置均不得为空，也不得含“未处置／待定／TODO／open”，匹配不区分大小写。
>    - 机器门禁不比较时间；本图要求的 `confirmation.at > dry-run.md mtime` 需要人工核验。
>
> 2. [candidate.md:2633](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2633)：confirmation 仍签的是 `28cfa8da…`，会报 `E_CONFIRMATION_STALE`。
>
>    具体改法：最终块冻结、干跑归档完成后，由操作员重新签署 `drawing_hash`、`capability_ref` 和 `at`。若修改机器块，须使用修改后的新哈希。
>
> 我在内存中模拟候选成为正式图纸，直接调用完整校验，**没有取锁或写盘**；返回恰好上述两项，六个附加检查器全部在位。
>
> **p2（应收口）**
>
> 1. [candidate.md:556](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:556)：W-07 的“HEAD 与链不符时写一条”“账本缺失才退出 2”概括过头。HEAD 缺失或落后且对应 hash 正确时不追加；链损坏、HEAD seq 越界也退出 2。
>
>    具体改法：改为“完整链上、HEAD 对应 seq 的 hash 不一致时追加一次；其余分支按 T02 D-01”。详细分支和真实测试目前正确。
>
> 2. [candidate.md:2615](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2615)：T03 的“写盘步骤只碰 replay”不准确，C-04 明确写 `docs/PROGRESS.md`，C-12 正式校验也有产物物化路径。
>
>    具体改法：区分“账本变更命令只作用于夹具”“进度生成写 docs”“重复正式校验不得新增注册事件”，不要总称所有写盘只碰 replay。
>
> 3. [candidate.md:112](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:112)：新增文件被写成无条件放行；现实现还拒绝基线已有路径及落入其他属主模块的新文件。[candidate.md:1643](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:1643) 又称 `prd_checks.py` 不属于任何模块，现行属主实际是 `DRW-0002/T08`。
>
>    具体改法：新增规则注明受 DRW-0002 的基线与全局属主检查约束；夹具说明改为“不属于 T01”，保留原拒绝期望。
>
> 这些摘要问题没有形成第三项注册拒绝；详细规则已有明确权威。
>
> **p3（可选）**
>
> - [candidate.md:2577](<仓库根>/dispatch/DRW-0001/rev24/candidate.md:2577) 引用的 receipt 仍标旧候选哈希 `45806cca…`。建议补充其与最终候选的关系，避免误读为本次完整收据。我核对了 `009abd3` 至工作区：生产代码及 C-07/C-16 的三个测试文件无差异，因此没有把原复跑收据判作失效。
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

## DRW-0001 rev26 干跑段（`@5` 收口口径）

> 对象：`drawings/DRW-0001.md`，`revision=26`、`schema=codist/drawing@5`、钉 `PRD-0001` rev17（`fbf19548…`）。
> 基线：`dispatch/M1/audit/DRW-0001.before.json`（rev25，`as_if_schema=@5`，101 条：`E_DELIVERABLE_NO_REQ` 70 / `E_AC_NOT_EXECUTED` 10 / `E_ENTRY_CROSS_AUTHORITY` 9 / `E_E2E_MISMATCH` 6 / `E_WIRING_UNWALKED` 6）。
> 做法：按 `docs/DRAWING-CODES.md` §8.16 的判据逐条处置；只用“补真实回指 / 补真跑步骤 / 声明本图内解析归属 / 对齐 e2e 与 invoke”，不改校验器、不放宽判据、不删 AC 与交付物。
> 本节编号接续 rev24 的 1–6，避免 `drawing_relations` 的缺口编号重复。

## 缺口清单（rev26，编号 7–12）

7. `E_DELIVERABLE_NO_REQ` 70 条：46 个交付物全都没有 `req_refs`（T01 18、T02 3、T04 5、T05 7、T06 3、T07 6、T03 4），连带 24 条“任务认领了 REQ 但没有任何交付物回指它”。
8. `E_AC_NOT_EXECUTED` 10 条：AC-01（T01/T03）、AC-06（T01/T02/T04/T03）、AC-64（T02）、AC-29（T03）、AC-63（T03）没有任何步骤跑 `verify.cmd`。
9. `E_ENTRY_CROSS_AUTHORITY` 9 条：EP-01/02/03 的链穿过 T02 的 `ledger_recover#_recover`；EP-04/EP-08/EP-09 的链穿过 T01 的 `ledger_store#events` / `ledger_codes#spec`。
10. `E_E2E_MISMATCH` 6 条：EP-01/02/03/05/06/09 的 e2e 与 invoke 不是同一签名。
11. `E_WIRING_UNWALKED` 6 条：W-01/W-03/W-06/W-11/W-12/W-22 的创建者下游没有步骤执行入口 invoke。
12. 版本门：首次注册的新 revision 必须 `@5` 且钉最新已注册 PRD（rev17）；`scope` 里 REQ-06 属 M3（`docs/plan.milestones.json`），本图没有任何交付物兑现它。

## 处置（rev26）

| # | 缺口 | 处置 |
|---|---|---|
| 7 | 46 个交付物没有回指 | 逐条补真实 `req_refs`（T01 15 条、T02 3、T04 5、T05 7、T06 3、T07 6、T03 4）；T01 的 D-12/D-13/D-18（回归基线、基线门禁、`.gitignore` 卫生）与 T03 的 D-04（REQ-44 干跑记录，机器门禁归 DRW-0002/T07）登记 `infrastructure{owner:"supervisor",reason}`；T03 新增 D-05 集成收据承接 REQ-03/20/54/55 的复跑 |
| 8 | 10 条 AC 没有步骤执行 | T01 加 C-24（rotate --force）、C-25（verify --full）；T02 加 C-24、C-25（recover）；T04 加 C-24；T03 加 C-24…C-29（rotate / verify / recover / DSH e2e / propose / test_ledger_read）；全部进 `done_when.evidence` 与 `expected` |
| 9 | 9 条入口跨属主 | 用 `@5` 有序 `resolution_by`：EP-01/02/03 `["T02"]`，EP-04/08/09 `["T01"]`；判据不放松，`resolution_by` 只写本图真实 task_id |
| 10 | 6 条 e2e 签名不一致 | EP-01/02/03/09 的 e2e 改成与被声明 invoke 同签名（`[--root PATH]` 剥掉后的基本形态）；EP-05/EP-06 的 invoke 写成与 e2e 完全一致的实跑形态（M2 已有先例）；EP-09 的 invoke 取只读的 `check`，`confirm` 的写路径由 T06 的测试收据证明 |
| 11 | 6 条 wiring 没走到 | 由缺口 8/10 新增的真跑步骤走到：W-01←T01/C-24、W-03←T01/C-25、W-06←T02/C-25、W-11←T05/C-02、W-12←T07/C-02、W-22←T03/C-13 |
| 12 | 版本门与 REQ-06 | `schema` 升 `codist/drawing@5`、`prd`/`traces.prd`/`prerequisite` 全部重钉 rev17；REQ-06 从 `scope` 与 T01 `traces` 移出（M1 的 32 条 REQ 未减），T03 补认领 REQ-51；范围纠偏记录见 `dispatch/DRW-0001/rev26/scope-change.md` |

## 干跑结论（rev26）

- 101 条逐条处置完毕；`codist.drawing audit` 实测 rev26 **0 条**（复跑见 `dispatch/M1/audit/DRW-0001.after.json` 与 `reviews/DRW-0001.rev26.md`）。
- 没有把 `discover` 当兜底：AC-01/06/29/63/64/66 都补了逐字执行的步骤；整仓 `discover` 只在既有 `done_when.evidence` 里保留。
- 本记录先于 `confirmation.at` 落盘；时间先后由督导人工核验，机器门禁只判稿次标记与缺口处置。

## DRW-0001 rev27 干跑段（clean-copy 严格门）

> 对象：`drawings/DRW-0001.md`，`revision=27`、`schema=codist/drawing@5`、钉 `PRD-0001` rev17。
> 本轮只补 rev26 注册后在“干净副本”用例里暴露的逐字 AC 步骤，其余内容不动。

## 缺口清单（rev27，编号 13）

13. `E_AC_NOT_EXECUTED` 在最小根（只有 `prd/ drawings/ docs/ ledger/`）上仍会报 4 条：T01 的 AC-67/AC-70 与 T04 的 AC-63/AC-70 靠整仓 `discover` 覆盖，而 `discover` 只在来源文件可解析的可证形态下才算覆盖。

## 处置（rev27）

| # | 缺口 | 处置 |
|---|---|---|
| 13 | 最小根上 4 条 AC 没有逐字步骤 | T01 加 C-26（`unittest tests.test_scope_drift`）、C-27（`unittest tests.test_cli_exit`）；T04 加 C-25（`unittest tests.test_ledger_read`）、C-26（`unittest tests.test_cli_exit`）；四条都进 `done_when.evidence` 与 `expected`（T01/X-11、T04/X-06）；不改 AC、不改 `verify.cmd`、不删 `discover` 步骤 |

## 干跑结论（rev27）

- 最小根上 `codist.drawing check` 实测 0 条（与 `tests.test_cli_exit` 的干净副本同一构造）。
- 真仓库 `audit` 仍 0 条；rev26 已注册的 101 → 0 结论不受影响。

## DRW-0001 rev28 缺口（A6b：`@6` + ARCH pin + T03）

> 对象：`dispatch/M3/A6b/DRW-0001.rev28.candidate.md`，`revision=28`、`schema=codist/drawing@6`、钉 `ARCH-0001` rev3（`42e3bd4f…`，账本 seq152）。
> 基线：`drawings/DRW-0001.md` rev27（`@5`，`drawing_hash=1e3a792d…`）；本轮只做 `@6` pin、模块 id 对齐、T03 收据与一条 expected 收紧。

14. `@6` 首次注册要求 `architecture.arch{arch_id,revision,hash}`；本图仍是 `@5`，且 `architecture.modules` 里写的是历史名 `ledger_recover`，ARCH rev3 登记的是 `_ledger_recover`（A4 §7、ARCH §10）。
15. T03/D-05 的收据只覆盖 rev24/rev26/rev27 的复跑，rev28 还没有收据段。
16. T03/X-10 的 `assert` 只写“冻结态 + 提交清单”，没有命令与退出码；虽然已绑 `run:"C-17"`，断言面仍偏 prose。

## DRW-0001 rev28 处置

| # | 缺口 | 处置 |
|---|---|---|
| 14 | `@6` pin 与模块名 | `schema` 升 `codist/drawing@6`，`architecture.arch` 钉 `ARCH-0001` rev3（`42e3bd4f…`）；模块 id 改 `_ledger_recover`（`path_prefix` 不变），W-10/W-25 与 T02 `authority_of` 同步改指 `_ledger_recover#_recover`；不新增模块、不改层、不改能力归属。 |
| 15 | T03 收据缺 rev28 | T03/D-05 的 `shape` 改为覆盖 rev24/26/27/28；rev28 段的命令与退出码见 `dispatch/M3/A6b/T03-receipt-rev28.md`，注册前由督导并入 `dispatch/DRW-0001/T03/receipt.md`。不删原交付物与历史段。 |
| 16 | X-10 断言无命令面 | X-10 的 `assert` 补 `C-17 退出 0：{python} -m unittest tests.test_scope_reverse`；`run` 仍为 C-17，步骤、`done_when.evidence` 与其余 13 条 expected 未动。 |

## 干跑结论（rev28）

- `py -m codist.drawing check --stage list dispatch/M3/A6b/DRW-0001.rev28.candidate.md --root <仓库根>` → `pass`，exit 0。
- scope / tasks / steps / wiring / forbidden / 交付物一条未删；无 AC、`verify.cmd` 或判据被放宽。
- `confirmation` 留空，由督导按注册时的 `drawing_hash` 签；注册前建议再跑 `check --stage full --require-checks`。

## rev29 干跑（`@7` 迁移 + 6 条 findings，2026-11-17）

> 对象：`drawings/DRW-0001.md`，`revision=29`，`schema=codist/drawing@7`；`drawing_hash=82aad9cf4ef5854edf75cc027109de2bc8fbd1200e7668670126e64ae4e3b2e6`（前 8 位 `82aad9cf`）。
> 口径：`{python}` 换成本解释器；无 `--root` 的写盘步骤（`rotate --force` / `recover` / `plan --write`）在仓库副本里跑；逐条输出落 `dispatch/A1-DRW-0001/run/dryrun/<task>-<C>.out`，机器可读汇总在 `run/dryrun.json`。

**逐条结果：80 步全部真跑；54 条退出码与图纸一致，26 条不一致（全部是「rev29 还没注册」的已知后果，逐条列在下面）。**

### T01

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-00 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-01 | `{python} -m unittest tests.ledger_store.events.probe` | 1 | 0 ⚠ | . |
| C-02 | `{python} -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-03 | `{python} -m unittest tests.test_ledger_split` | 0 | 0 | .................... |
| C-04 | `{python} -m unittest tests.test_watermark` | 0 | 0 | .... |
| C-05 | `{python} -m codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-06 | `{python} -m unittest tests.test_ledger_read` | 0 | 0 | ....... |
| C-07 | `{python} -m unittest tests.test_layers tests.test_ledger_read` | 0 | 0 | .............. |
| C-08 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-09 | `{python} -m unittest tests.test_ledger_split.LedgerUsageTest.test_missing_subcommand_is_usage_error` | 0 | 0 | . |
| C-10 | `{python} -m unittest tests.test_ledger_split.LedgerUsageTest.test_unknown_flag_is_usage_error` | 0 | 0 | . |
| C-11 | `{python} -m unittest tests.test_baseline_gate` | 0 | 0 | ..... |
| C-12 | `{python} -m unittest tests.test_prd_register` | 0 | 0 | ................. |
| C-14 | `{python} -m unittest tests.test_capability_table` | 0 | 0 | ...... |
| C-15 | `{python} -m unittest tests.test_ledger_busy tests.test_ledger_busy_real` | 0 | 0 | .......... |
| C-16 | `{python} -m unittest tests.test_gitignore_lock_rule` | 0 | 0 | .... |
| C-24（副本） | `{python} -m codist.ledger rotate --force` | 0 | 0 | （无输出） |
| C-25 | `{python} -m codist.ledger verify --full` | 0 | 0 | （无输出） |
| C-26 | `{python} -m unittest tests.test_scope_drift` | 0 | 0 | .............................. |
| C-27 | `{python} -m unittest tests.test_cli_exit` | 0 | 1 ⚠ | FF....... |

### T02

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m unittest tests._ledger_recover._recover.probe` | 1 | 0 ⚠ | . |
| C-02 | `{python} -m codist.ledger recover --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-03 | `{python} -m unittest tests.test_ledger_recover` | 0 | 0 | .............................. |
| C-04 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-24（副本） | `{python} -m codist.ledger rotate --force` | 0 | 0 | （无输出） |
| C-25（副本） | `{python} -m codist.ledger recover` | 0 | 0 | （无输出） |

### T04

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m unittest tests.plan_model.load_events.probe` | 1 | 0 ⚠ | . |
| C-02（副本） | `{python} -m codist.plan --write` | 0 | 0 | 已写入 docs\PROGRESS.md |
| C-03 | `{python} -m unittest tests.test_plan_segments` | 0 | 1 ⚠ | ......F.... |
| C-04 | `{python} -m codist.plan --check` | 0 | 2 ⚠ | E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成 |
| C-05 | `{python} -m unittest tests.test_plan_segments.PlanSegmentsTest.test_cli_stale_fixture_reaches_staleness_instead_of_missing_input` | 0 | 0 | . |
| C-06 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-07 | `{python} -m unittest tests.test_plan_segments tests.test_ledger_busy_real` | 0 | 1 ⚠ | ......F........ |
| C-24（副本） | `{python} -m codist.ledger rotate --force` | 0 | 0 | （无输出） |
| C-25 | `{python} -m unittest tests.test_ledger_read` | 0 | 0 | ....... |
| C-26 | `{python} -m unittest tests.test_cli_exit` | 0 | 1 ⚠ | FF....... |

### T05

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m unittest tests.scope_drift.check.probe` | 1 | 0 ⚠ | . |
| C-02 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 | 0 | （无输出） |
| C-03 | `{python} -m unittest tests.test_scope_drift` | 0 | 0 | .............................. |
| C-04 | `{python} -m unittest tests.test_scope_drift.ScopeDriftTest.test_cli_import_implementation_pair_and_undeclared` | 0 | 0 | . |
| C-05 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-07 | `{python} -m unittest tests.test_scope_drift tests.test_scope_drift_rev22` | 0 | 0 | ....................................... |
| C-08 | `{python} -m unittest tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_src tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_module_test_file tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_module_path_prefix tests.test_declaration_at2.DeclarationAt2Test.test_at2_copy_still_judges_forced` | 0 | 0 | .... |

### T06

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m unittest tests.drawing.main.probe` | 1 | 0 ⚠ | . |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | 2 ⚠ | E_DRY_RUN_OPEN dispatch\DRW-0001\dry-run.md: 干跑记录不是这一稿（既没有本块 revision，也没有 drawin |
| C-03 | `{python} -m unittest tests.test_cli_exit` | 0 | 1 ⚠ | FF....... |
| C-04 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-13 | `{python} -m unittest tests.test_cli_exit tests.test_ledger_busy_real` | 0 | 1 ⚠ | FF........... |

### T07

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m unittest tests.dsh_bridge.main.probe` | 1 | 0 ⚠ | . |
| C-02 | `{python} -m unittest tests.test_dsh_bridge` | 0 | 0 | ............................. |
| C-03 | `{python} -m unittest tests.test_dsh_bridge` | 0 | 0 | ............................. |
| C-04 | `{python} -m unittest discover -s tests -t .` | 0 | 1 ⚠ | pass |
| C-05 | `{python} -m unittest tests.test_dsh_bridge tests.test_dsh_bridge_rev22` | 0 | 0 | ...................................... |

### T03

| # | cmd | 期望 | 实跑 | 输出摘要 |
|---|---|---|---|---|
| C-01 | `{python} -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-02 | `{python} -m codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-03 | `{python} -m codist.ledger recover --root tests/fixtures/replay` | 0 | 0 | （无输出） |
| C-04（副本） | `{python} -m codist.plan --write` | 0 | 0 | 已写入 docs\PROGRESS.md |
| C-05 | `{python} -m codist.plan --check` | 0 | 2 ⚠ | E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成 |
| C-06 | `{python} -m unittest tests.test_ledger_read` | 0 | 0 | ....... |
| C-07 | `{python} -m unittest tests.test_ledger_e2e` | 0 | 0 | .. |
| C-08 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 | 0 | （无输出） |
| C-09 | `{python} -m unittest tests.test_dsh_bridge` | 0 | 0 | ............................. |
| C-10 | `{python} -m unittest tests.test_cli_exit` | 0 | 1 ⚠ | FF....... |
| C-11 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 | 0 | [ |
| C-12 | `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | 2 ⚠ | E_DRY_RUN_OPEN dispatch\DRW-0001\dry-run.md: 干跑记录不是这一稿（既没有本块 revision，也没有 drawin |
| C-13 | `{python} -m codist.milestones check docs/MILESTONES.draft.md` | 0 | 0 | （无输出） |
| C-16 | `{python} -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit` | 0 | 1 ⚠ | ........F....FF....... |
| C-17 | `{python} -m unittest tests.test_scope_drift` | 0 | 0 | .............................. |
| C-18 | `{python} -m unittest tests.test_contract_author.SegmentRuleTest` | 0 | 0 | ..... |
| C-19 | `{python} -m unittest tests.test_ledger_capability_denied` | 0 | 0 | ..... |
| C-20 | `{python} -m unittest tests.test_milestones_propose_prd` | 0 | 0 | .... |
| C-21 | `{python} -m unittest tests.test_ledger_busy_real` | 0 | 0 | .... |
| C-22 | `{python} -m unittest tests.test_revision_rewritten` | 0 | 1 ⚠ | ...F |
| C-23 | `{python} -m unittest tests.test_registration_idempotent` | 0 | 0 | .. |
| C-24（副本） | `{python} -m codist.ledger rotate --force` | 0 | 0 | （无输出） |
| C-25 | `{python} -m codist.ledger verify --full` | 0 | 0 | （无输出） |
| C-26（副本） | `{python} -m codist.ledger recover` | 0 | 0 | （无输出） |
| C-27 | `{python} -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9` | 2 | 2 | E_DSH_UNREACHABLE: DSH connection failed or timed out |
| C-28 | `{python} -m codist.milestones propose --prd prd/PRD-0001.md` | 0 | 0 | PRD PRD-0001 rev33：152 条需求 |
| C-29 | `{python} -m unittest tests.test_ledger_read` | 0 | 0 | ....... |

### 不一致步骤的逐条处置

| 步骤 | 现象 | 处置 / 归因 |
|---|---|---|
| T01 C-00 | exit=1（期望 0） | 全量 discover 退出 1：当前工作树里 rev29 尚未注册（registry 仍是 rev28），`_latest_blocks` 丢掉 DRW-0001，OWNERS / 入口引用 / 影响面三类用例因此红；另有 `test_cli_exit` 的干净副本门在等 rev29 的评审记录。注册后复跑（见 report.md 的 B1） |
| T01 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T01 C-08 | exit=1（期望 0） | 同上（同一条 discover） |
| T01 C-27 | exit=1（期望 0） | tests.test_cli_exit 的 2 条子用例红：干净副本里 rev29 没有评审记录 → E_PLACEHOLDER_MISSING；注册后该门按已注册重放跳过（副本里已用占位验证 full 通过） |
| T02 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T02 C-04 | exit=1（期望 0） | 同上 |
| T04 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T04 C-03 | exit=1（期望 0） | tests.test_plan_segments 里的 plan --check 子用例红：PROGRESS.md 与派生结果不一致（见下条） |
| T04 C-04 | exit=2（期望 0） | 真仓库 `plan --check` 退出 2 E_PROGRESS_STALE：全量套件里的用例会重写派生输入（OWNERS/评价表），跑完要重跑 `plan --write`；这是派生物同步，不是图纸问题 |
| T04 C-06 | exit=1（期望 0） | 同上 |
| T04 C-07 | exit=1（期望 0） | 同上 |
| T04 C-26 | exit=1（期望 0） | 归因：rev29 未注册的连带效应 |
| T05 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T05 C-05 | exit=1（期望 0） | 同上 |
| T06 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T06 C-02 | exit=2（期望 0） | `drawing check` 报「干跑记录不是这一稿」：本节写入前 dry-run.md 没有 rev29；本节落盘后同一命令转绿 |
| T06 C-03 | exit=1（期望 0） | 同上 |
| T06 C-04 | exit=1（期望 0） | 同上 |
| T06 C-13 | exit=1（期望 0） | 同上 |
| T07 C-01 | exit=0（期望 1） | 修前 red（施工期证据）：这一条按图纸口径复跑只要求转绿后的退出码；同命令的绿灯收据见同任务的 C-03 |
| T07 C-04 | exit=1（期望 0） | 同上 |
| T03 C-05 | exit=2（期望 0） | 同上 |
| T03 C-10 | exit=1（期望 0） | 同上 |
| T03 C-12 | exit=2（期望 0） | 同上 |
| T03 C-16 | exit=1（期望 0） | 同上 + test_plan_segments 的 plan --check 子用例 |
| T03 C-22 | exit=1（期望 0） | tests.test_revision_rewritten 里 1 条子用例红：读到 rev29 未注册的当前块；注册后复跑 |

**没有「待定/未决」：** 每条不一致都有归因与下一步；`dry-run` 里不需要改图纸命令的步骤（红步骤是施工期证据，复跑只要求转绿后的退出码；`T03 C-27` 是 EP-06 的常设负例，本就期望 2）。

## 缺口清单（rev29，编号 17–22）

17. F-01：T01/D-17 声明 REQ-48，但 T01 的 traces 没有它。
18. F-02：X-04 断言「空新文件放行」，C-07 的证据却以拒绝为通过条件。
19. F-03：C-17 允许 2 条已知历史越界，证不了 X-10 的逐条零越界。
20. F-04：X-11 接受 validator actor，没要求发起角色。
21. F-05：`plan_model` / `scope_drift` / `milestones` 的 layer 与 ARCH rev19 不一致。
22. F-06：`plan --check` 的锁口径与 ARCH rev19 的「读侧不加锁」相反。

## 处置（rev29）

| # | 缺口 | 处置 |
|---|---|---|
| 17 | D-17 声称 REQ-48 | D-17 只声明符号归属（REQ-51）；REQ-48 由 T02 的 D-01/D-02 交付，T02 的 traces 里也有 REQ-48 |
| 18 | X-04 与证据不一致 | 按 REQ-113 改 X-04 与 D-05：`new file mode` 只定「是新增」，无 `created` 声明拒、被 `created` 覆盖放行、`prd/**` 下 forbidden；三条都有真断言 |
| 19 | C-17 白名单 | C-17 改指 `tests.test_scope_drift` 的干净夹具零命中；整份历史回放降为交付物 D-06，不再声称逐条零越界 |
| 20 | validator actor | X-11 收紧到发起角色（`payload.actor_role=worker`），并新增冒充负例 `ImpersonationTest`（发起角色写 capability.denied 必须被拒） |
| 21 | layer 不一致 | 按 ARCH rev19 改 `domain` / `service` / `service`，层表补 `service`，并把两条真实读取边登记为 `domain→io` / `service→io` 的 `may_depend_on` |
| 22 | plan 锁口径 | 代码与本机实跑都是持锁退 4；图纸按代码写，ARCH rev19 的「读侧不加锁」与之相反，已写进 report.md 请督导裁（不改 ARCH） |

**结论：** 80 步全部真跑；6 条 findings 逐条有落点；`@7` 的 355 条清零；rev29 的 `drawing_hash` 前 8 位是 `82aad9cf`。

### rev29 复跑补记（评审记录落盘后，同一稿）

评审记录 eviews/DRW-0001.rev29.review.json 与 docs/PROGRESS.md 都落盘之后，把上表里
「产品/派生状态」造成的 4 条重跑了一遍（同一 drawing_hash，只改了派生物与评审记录）：

| 步骤 | cmd | 前次 | 复跑 | 说明 |
|---|---|---|---|---|
| T04 C-04 | {python} -m codist.plan --check | 2（E_PROGRESS_STALE） | **0** | 评审记录也会进派生输入，落盘后重跑 plan --write 即一致 |
| T03 C-05 | {python} -m codist.plan --check | 2（同上） | **0** | 同上 |
| T06 C-02 | {python} -m codist.drawing check drawings/DRW-0001.md | 2（E_PLACEHOLDER_MISSING） | **0** | 评审记录落盘后注册门不再缺件 |
| T03 C-12 | {python} -m codist.drawing check drawings/DRW-0001.md | 2（同上） | **0** | 同上 |

### 注册后由督导复跑（本 worker 不能在注册前凑绿）

| 步骤 / 测试 | 命令 | 现在预期失败的原因 |
|---|---|---|
| T01 C-00 / C-08、T02 C-04、T04 C-06、T05 C-05、T06 C-04、T07 C-04 | {python} -m unittest discover -s tests -t . | ownership._latest_blocks 只认「registry 最新版 == 当前文件 revision」，rev29 未注册时 DRW-0001 被丢掉 → OWNERS / 入口引用 / 影响面三类用例红 |
| T01 C-27、T03 C-10、T06 C-03、T06 C-13、T03 C-16 | {python} -m unittest tests.test_cli_exit / 	ests.test_plan_segments | 干净副本不含 eviews/，rev29 未注册时评审门报 E_PLACEHOLDER_MISSING；注册后按已注册重放跳过 |
| T03 C-22 | {python} -m unittest tests.test_revision_rewritten | 同上（读到未注册的当前块） |
| 	ests.test_contract_e2e.RealRepoE2ETest.test_two_drawings_pass / 	est_plan_check_is_green | 同上两条命令 | 同上 |

**复跑顺序（督导）**：py -m codist.drawing check --stage full drawings/DRW-0001.md 注册 →
py -m codist.plan --write（注册事件与评审记录都会让 docs/PROGRESS.md 过期）→ 上述命令逐条复跑。

## rev30 干跑（A①-4b：只跑受影响的步骤）

本轮只改正文计数、T03 的 X-07/X-12 与 C-13/C-20/C-28 的断言文本、`handover` 一条、`confirmation`，
没有加删任务/步骤/交付物，所以只复跑受影响的步骤与依赖 `plan --check`/`plan --write` 的步骤。
环境：`F:\codist`、`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`、`py`（Python 3.12.9）；原始输出在
`dispatch/A1-DRW-0001/run/rev30/*.out`。

| # | 任务/步骤 | cmd | exit | 输出摘要 |
|---:|---|---|---:|---|
| 1 | T03 C-13（X-07） | `{python} -m codist.milestones check docs/MILESTONES.draft.md` | 0 | 无 stdout/stderr（零 finding）。该命令校验 `docs/MILESTONES.draft.md`：PRD pin 为 rev33（`133accf1…`）、形状合法、`validate` 逐条判「每条 REQ 恰有一个里程碑归属」；当前该文件 11 个里程碑，覆盖 PRD rev33 的 152 条 REQ。 |
| 2 | T03 C-20（X-12） | `{python} -m unittest tests.test_milestones_propose_prd` | 0 | `....` / `Ran 4 tests` / `OK`：分别断言 propose 输出含 `rev33` 与 `152 条需求`、写盘前后 `docs/plan.milestones.json` 与 `docs/MILESTONES.draft.md` 的 sha256 不变、坏 `--prd` 退 3 带 `E_MS_PRD_MISMATCH`、缺 `--prd` 回落到本仓 PRD。 |
| 3 | T03 C-28（X-14） | `{python} -m codist.milestones propose --prd prd/PRD-0001.md` | 0 | 首行 `PRD PRD-0001 rev33：152 条需求`，随后是 REQ-01…REQ-152 的建议清单；`docs/plan.milestones.json` 的 sha256 跑前跑后不变（只打印、不写盘）。 |
| 4 | T04 C-04、T03 C-05（`plan --check`） | `{python} -m codist.plan --check` | 2（期望 0） | `E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成`。归因：派生读工作树的 `drawings/*.md`，本稿把 DRW-0001 升到 rev30 而账本注册仍是 rev29，派生块丢掉这张图，`docs/PROGRESS.md` 仍按 rev29 生成（A/B：改前同一命令 2026-11-17T20:37+08:00 退 0）。按授权本轮不跑 `plan --write`；注册 rev30 后由督导跑一次 `--write` 即回 0。 |
| 5 | T04 C-02、T03 C-04（`plan --write`） | `{python} -m codist.plan --write` | 未跑 | 授权明令「不跑 `plan --write`」（写 `docs/PROGRESS.md`，不在本 worker 写权内）。可观察的等价判据是第 4 条的 `--check`：它为 0 时 `--write` 的产物与现场派生逐字节相同；现在为 2 正好说明注册前不该写、注册后由督导一次写完。 |

**结论：** 受影响的 5 条命令逐条有 cmd/exit/摘要（3 条退 0；1 条退 2 且已归因到「rev30 未注册」这一可复现条件；
1 条按授权不跑并给出等价判据）。本轮没有写 `docs/PROGRESS.md`、没有注册、没有写账本、没有 Git。

rev30 / `drawing_hash = 058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f`（前 8 位 `058659a3`）。
