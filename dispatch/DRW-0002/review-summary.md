# DRW-0002 rev2 三路评审汇总（2026-10-23）

> 评审对象：`drawings/DRW-0002.md` rev2（seq 44，`ba915afd…`）。
> 通道：codex（完成，`review-codex.md`）、1 路 DSH（完成，`review-dsh.md`）、claude（超过 30 分钟无内容，按操作员规则退两路，不补第二个 DSH）。
> 两路独立结论一致：**不能派**。

## 合并后的 p1（去重，按严重度）

| # | 问题 | 两路重合 | 处置 |
|---|---|---|---|
| 1 | **自举与签署顺序**：在 `@2` 还不存在时用 `@1` 注册，`owners/decisions/checklist` 从未被新校验器验过；`dry-run.md` 在 `confirmation.at` 之后才交付，REQ-44 的顺序被 DEC-08 自免 | 是 | 见 D3；rev3 必须在签署前写 `dispatch/DRW-0002/dry-run.md` |
| 2 | **T07 用了 REQ-58 的穿越规则**（`E_ENTRY_OWNER_CROSS`），EP-01 的链跨 T02–T07，按此规则本图 `drawing check` 自判红；且正文又说"不实现 REQ-58" | 是 | 改回 AC-59 的 `E_STEP_USES_LATER_ENTRYPOINT`；REQ-58 留 M2 |
| 3 | **码表 48→51 与 AC-35/REQ-25 冲突**：图纸无权把"48 个码"改成"每码有 fix"，REQ-52 的规模检查会红 | 是 | 见 D1：复用现有码，或先升 PRD rev10 |
| 4 | **18 个模块 > REQ-27 的 15**；实际是 8 新增/10 既有；`scope_drift.py` 已 465 行 > 400 | 是 | 见 D2：合并到 ≤15 + 先拆 `scope_drift.py`，或升 REQ-27 |
| 5 | **跨图属主对账不全**：实际 4 个符号（`drawing#main`、`scope_drift#check`、`prd#main`、`ledger#main`）、6 个模块、4 条入口命令重叠；DEC-01 只列 3 个，还错把 `dsh_bridge` 算进去（无符号重叠） | 是 | rev3 出"符号/模块/入口"三张全量表，写清 rev24 对 EP-07/EP-08、W-20/W-21 的让出 |
| 6 | **M1 的 41 条 AC 只覆盖 40 条**：REQ-01 的 AC-02 不在任何图的 scope/traces，REQ-56 的 L0 直接红 | 是 | rev24 把 AC-02 加进 0001 scope 与 T01/T03 traces（REQ-01 在 M1，不能 deferred） |
| 7 | **10 条 `intent: red` 的 C-01 进了 `done_when`**，实现后同一命令退 0；AC-72 的 L1 要求逐条复跑且退出码相等，9 个任务必红 | 是 | red 步骤移出 `done_when`，另存"先红"回执；L1 只复跑 green/负例 |
| 8 | **三条 L1 门禁没有交付**：AC-29 的 `milestones propose --prd` 实跑退 2（argparse 不认）；AC-65 的干净环境复跑没有 C（当前 `plan --check` 已退 2）；M1 的 12 条 manual AC 没有 `manual.jsonl` | 是 | 修 `milestones propose --prd` 或改任务；T10 加干净环境 C；补 `dispatch/M1/manual.jsonl` |
| 9 | **M1 的 L2 死锁**：`milestone.closed` 是 REQ-56（M2），DRW-0003 是 M2 首图，却被 `after:[M1]` 与 `E_MILESTONE_NOT_READY` 挡在 M1 收口之前 | 是 | 见 D3（需 operator 裁决） |
| 10 | **声明机制仍不可用**：`modified` 的唯一示例目标在 `forbidden` 的 `drawings/**` 内；OWNERS 只 7 条 vs 33 个测试文件；T02/T05/T06/T08 的新 fixtures 没有 `writes/created/OWNERS` | 是 | rev3 给 `modified` 一个非禁区目标、补全 OWNERS 与夹具属主 |
| 11 | **`.tmp-secret.txt`**：跟踪结论正确（未跟踪），但文件仍在工作树；删文件不等于轮换 | 是 | operator 在仓库外轮换，作为 M1 收口的阻塞条件留痕 |
| 12 | **事实性残留**：T03 写"八条"但机器块 9 条 DEC；T10 正文仍写 AC-75；T10 断言"只有一条 rev1"而账本已 rev1+rev2；"6 新增/12 既有""0/61"与事实相反 | 是 | 逐条改成事实值 |

## 001 仍然不能 close 的具体项（两路共同结论）

1. rev23 的 5 条 p1 里，0002 只提供 `forced`/`created`/`modified` 三条机制；**①自判、C-17/C-18 拆分与 `cf6bf27`/`b097631`、`b786728` 注册后提交**仍是 rev24 的活。
2. 0001 的 scope 还含 REQ-06（M3）且缺 AC-02；rev24 必须去掉越界 REQ、补 AC-02。
3. rev24 必须 `@2` 注册、补 OWNERS、dry-run 写在 `confirmation.at` 之前、用真实签名时刻、去掉 `forced`、`forbidden` 补 `ledger/**` 与 `reqdiscuss/**`。
4. rev24 的 6 条 red C 与 AC-05/AC-07 两条 manual AC 同样过不了 L1。
5. 0002 接管 `drawing#main`/`prd#main`/`scope_drift#check` 后，0001 的 EP-07/EP-08、W-20/W-21 与 `created_by` 怎么改，DEC-01 没写。
6. **`milestone.closed` 仍是 M2 的 DRW-0003，且 M2 `after:[M1]` 形成循环**——这是 M1 正式收口的硬依赖。
7. `plan --check` 在 0002 注册后已红，收口前必须重生成（本轮已 `--write`）。

## 需要 operator 裁的三件（都是需求/计划级）

| 编号 | 问题 | 选项 | 督导建议 |
|---|---|---|---|
| D1 | 码表 48 与新增 3 个码 | ①复用现有码，不新增（AC-35/REQ-25 不动） ②升 PRD rev10 把 48 改成新数 | **①**：先不扩码表，精度损失记账；等真正需要时 rev10 一次扩 |
| D2 | 模块上限 15 vs 实需 18 | ①合并到 ≤15（ownership 并入 scope_drift、declaration 并入 drawing_schema、decision 并入 checklist、portability 并入 doctor），并先拆 `scope_drift.py` 到 400 行内 ②升 REQ-27 的上限 | **①**：按 REQ-27 收缩，不动需求 |
| D3 | M1 与 M2 的收口死锁 | ①DRW-0003 提前（M1 的 L0/L1 绿即可开工，作为收口器 bootstrap，`after:[M1]` 写豁免） ②M1 用派生谓词收口、`milestone.closed` 留到 0003 补记 ③`operator.override` 先关 M1 | **①**：保留"事件是唯一权威"，只给收口器一个引导期例外 |

## 下一步（等 D1–D3）

- rev3：按 D1–D3 与上表 12 条 p1 重画，先写 `dispatch/DRW-0002/dry-run.md`，再以真实 `confirmation.at` 注册。
- rev3 后只补一轮两路复核（codex + 1 DSH；claude 有输出才计入）。
- 之后才谈 0001 rev24 的范围。
