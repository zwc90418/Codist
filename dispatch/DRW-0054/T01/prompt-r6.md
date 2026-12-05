# T01 r6 施工合同（DRW-0054 / T01 / revision 1）

r5 被拒收：**5 条 P1 + 2 条 P2**（`dispatch/DRW-0054/T01/astra-r5.md`）。这五条都不是新方向，是 r4/r5 两次修复各自的另一半：**归属**（完成属于哪个派工、解封来自哪个阻塞）与**生命周期**（在飞 / 已结束未结算 / 已退役）两件事没有分开建模。

r6 的判据是：**把这两件事建成显式分类，让 wake 只消费分类结果**，而不是继续在 `_tick` 里加 `or`。

## 1. 现状（我实测）

| 文件 | 行数 |
|---|---|
| `src/codist/supervisor_wake.py` | 393（**硬顶 400，只剩 7 行**） |
| `src/codist/supervisor_judge.py` | 656（上限 706，**有 50 行空间**） |
| `tests/test_m10_dispatch_wiring.py` | 698 |

**因此：分类逻辑放 `resident_attempts`（judge），wake 只读结果。** 若你判断某条必须在 wake 里写而会破 400，**停下报告**，不要越线、不要删既有分支凑数。

## 2. 必修五条 P1

### A｜完成必须能归属到派工，不能只比序号

`supervisor_judge.py:351` 只记任务最新完成序，`:368` 只比请求序。反例（astra 内存复现）：同一 activation 内已有 A、B 完成，再排 **C 请求 16 → `task.completed` 17 → C 启动 18 → C 结束**；真实 `_bound_attempt` 返回 `refusal=None`，C 在完成发生时**还没启动**却能把任务再完成一次并登记 `code:C`。

**要做**：完成与派工的绑定取可核证据——`task.completed` 的 payload 里若带 `dispatch_id`（`supervisor_wake._task_event` 写的那条就带），必须与请求的 dispatch_id 相等；无 `dispatch_id` 的历史事件才退回"该派工已 `dispatch.ended` 且结束早于完成"这一类判据。多个候选无法唯一归属时**拒绝**，不要取最后一个。

**断言**：C 那条在**读证据之前**被拒，`code:C` 不登记；一份派工正常 `ended → completed` 仍能 `reviewing → accept`。

### B｜没有匹配的阻塞，就不许靠解封改状态

`judge:344` 校验的是"假如源状态是 blocked，`to` 是否合法"，但**没检查实际源状态确实是 blocked**。反例：`repairing / skipped / skipped→resumed / accepted` 之后直接来 `task.unblocked{to=reviewing}`，四组真实折叠都从拒绝变成 `reviewing`；最后一组跑真实 `_advance`，追加端收到同一个 `review_id` 的**第二条** `task.accepted`。

**要做**：只有在当前折叠状态下**确有一条未解除的 `task.blocked`** 时，`to` 才生效；否则整条事件不改变状态（与 `ledger_view` 的"非法就不参与折叠"一致）。

**断言**：四组反例都不改变状态；已接受的 `code:A` 永远只有一条 `task.accepted`；真正的"reviewing 中被阻塞 → 解封回 reviewing"路径仍然通。

### C｜「当前生命周期尚未处置」≠「进程在飞」

`wake:124` 现在只在 `did in in_flight` 时查信号；`supervisor_reconcile.py:293` 在 `dispatch.ended` 时就把该派工移出在飞集，于是"已 ended、任务 blocked、提案未决"的派工既不在飞、又被 `:126` 的 refusal 跳过 `_settle` → **未决提案永远不报**。而退役项（已 accepted / 上次 activation / 图已关）**不该**唤醒——两者必须分开判。

**要做**：在 `resident_attempts` 里给每个 attempt 一个显式分类（例如 `retired` 与 `awaiting` 两类，或一个枚举），wake 只按分类决定"查不查信号 / 能不能消费 / 要不要结清预算"。**不要**把条件改回宽泛的 `refusal or in_flight`。

**断言**：① 已 ended、仍属本 activation、blocked 且提案未决的 B + A 在飞 → 唤醒一次且零消费；② 同一构造把 B 换成已 accepted 的退役项 → 不唤醒。

### D｜排空只能拦新派工，不能拦既有派工收口

上限 1、B 持槽、A 已在飞。B 先结束 → 正确的 duty 是 `draining_to_pause`。但即使 A 的信封已就绪，下一次公开 `tick` 也返回 `E_SUPERVISOR_WAKE_INVALID`，**A 的 `_consume` 调用数 0**：`wake:129` 在消费前把接管当成新派工计费，`supervisor_budget.py:245` 拒绝非 running 的 duty。

**要做**：排空期间允许**既有派工**的信封被消费与结算，只禁止**新派工**；接管已有在飞派工不得走"新派工计费"那条门禁。

**断言**：B 先收口 → A 仍能 `_consume` 并推进终态，累计计费保持 1，最后才 `paused`；排空期间新派工仍被拒。

### E｜持久化的 ended 也要能结清预算

模拟"B 的 `dispatch.ended` 已存在（启动对账先写 ended，`supervisor_loop.py:348` 是真实先后序）、预算仍是 `B/running`"，A 无信封。真实 `_settle` 进终态分支后，追加端把 B 推到 accepted；连续两次真实 `_tick` 都返回 `in_flight`，预算仍 `B/running`、计数 1——A 永远拿不到槽。根因：`_settle`/`_terminal` 路径没有 `_finish_budget`，只有本进程亲自 `_consume` 成功才结清。

**要做**：以**已验证的派工终态**对齐预算——当被结算的派工正是当前预算所有者时，走 `_finish_budget`（幂等）；保留 killed 与"远端未确认"的区别，不要凭超时宣告远端已终止。

**断言**：从持久 ended 恢复的两 tick 后，A 接管一次、计数不变；重复 tick 幂等。

## 3. 必修一条 P2

`tests/test_m10_dispatch_wiring.py:654` 的断言在删掉生产接线 `wake:132` 的 `_finish_budget(did, at)` 后**仍然全绿**（A 非所有者，且 B 的结清是测试手调的）。r6 要补两例：**所有者先结束**与**ended 已存在**，末态只能由 `tick` 走到，测试不得直接调用 `_finish_budget`。补完后"删掉生产接线"必须变红。

## 4. 单列不修的一条 P2（我裁定）

`_stray` 的暂停目标取"当前遍历到的 target"，告警归属错误（A 在飞、较新的 B 已 accepted，放一个陌生信封会把锅扣在 B 上）。**全局暂停本身合理**，只改归属标签属于既有行为、不影响正确性，本轮不做；已记 backlog。**不要顺手改 `_stray`。**

## 5. 边界与预算

写集：`src/codist/supervisor_wake.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`。
**不动**：`submit.py`、`supervisor_budget.py`、`supervisor_reconcile.py`、`supervisor_loop.py`、`plan_model.py`、`supervisor_adhoc.py`、`ledger_view.py`、`supervisor_converge.py`、ARCH、图纸、账本、`dispatch/**`。

| 文件 | 现 | 上限 | 要求 |
|---|---|---|---|
| `supervisor_wake.py` | 393 | **400（硬）** | 净增 ≤ +3；放不下就停下报告"差几行 + 三种落法" |
| `supervisor_judge.py` | 656 | 706 | 分类与归属都放这里 |
| `tests/test_m10_dispatch_wiring.py` | 698 | 不设新上限 | 新断言写这里 |

## 6. 门禁的已知红（不要碰）

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: 506 增到 656，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: 457 增到 458，无足额增长审批
```

这两条由我按 R1 例外顺延到 PRD 轮之后的 ARCH rev 结算。**不许写 ARCH、不许发 `ratchet.allocated`、不许升版。**

## 7. 必须自跑的证据

- `py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_judge`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_wake`（只允许那两条既有失败）
- 三个文件行数、`arch check` 两条原文、实际命令与退出码

## 8. `report-r6.md`

**路径 `dispatch/DRW-0054/T01/report-r6.md`**。结论先行 → A–E 逐条"改哪行 / 断言 / 删掉哪行会让哪条断言变红" → 分类枚举定义（哪几种、谁判、wake 怎么用）→ 行数表 → 套件输出 → 未做与存疑。禁止在评审落盘前写"已通过验收"。
