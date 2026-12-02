# T01 r5 施工合同（DRW-0054 / T01 / revision 1）

r4 被拒收：**3 条 P1 + 2 条 P2**（`dispatch/DRW-0054/T01/astra-r4.md`）。r5 只修其中**三项 P1 + 一条 P2**；另一条 P2 我裁定**不做**（理由见 §4）。三条 P1 都是"修好第一例、漏掉同类第二例"，所以 r5 的判据是**把这一类关掉**，不是再补一个例子。

## 1. 现状（我实测）

| 文件 | 行数 |
|---|---|
| `src/codist/supervisor_wake.py` | 390 |
| `src/codist/supervisor_judge.py` | 656 |
| `src/codist/submit.py` | 712 |
| `tests/test_m10_dispatch_wiring.py` | 581 |

## 2. 必修三项 P1

### F1′ 完成序必须用「本 activation 的最后一次完成」

`supervisor_judge.py:351` 用 `completions.setdefault(key, seq)` 留下**首次**完成，而 `:364` 与 `:368` 都拿它当"该请求之后是否完成过"。反例（astra 内存复现）：A 请求 seq 4、完成 7；`blocked→current` 后 B 请求 10、完成 13。于是 B 在 `:368` 被**误拒评审**；再补一次 `blocked→current`，B 又**不再被拒**，真实 `_advance` 返回 `complete`，追加端收到第二条 `task.completed`。

**要做**：完成记录保留"本 activation 内足以判断该请求之后有无完成"的序号（用最新一次完成，不要用首次）。`task.activated` 时清空的行为保持不变。

**断言（三条都要，且删对应行会红）**：
- a. 多请求：A 完成后再有 B 完成，B 仍能正常走 `reviewing → accept`（不得在 `:368` 误拒）；
- b. B 已完成后再来 `blocked→current`：零新增 `task.completed`、零证据读取、零 `_launch`；
- c. 晚于完成才出现的请求不得冒领那次评审（`seq > 完成` 且 `state=completed` 仍拒）。

### F2′ 被拒项的信号检查只对「仍在飞或能绑定当前生命周期」的派工

`supervisor_wake.py:122` 现在是 `attempt.refusal or did in in_flight`——**只要 refusal 就查信号**，而 `supervisor_judge.py:413` 的 `open_dispatch_signal` 只按图号+任务号+未决 ID 匹配，不看 revision / activation。反例：rev1/T01 早已受理并结束，其后出现一条 T01 的历史提案；rev2/T02 正在飞且无信封——`_tick` 返回的是 **rev1/T01 的 `propose_pending`**，整条流水线被一个退役任务按住。题面上一轮要的是"被拒的**在飞孤儿**仍要报信号"，不是"所有历史拒绝项都能叫停当前图"。

**要做**：refused 且**不在** `in_flight` 的项不参与信号检查（`_stray` 保持自己的独立语义，不要顺手改它的全局判定）。

**断言**：
- a. 退役 T01 的未决提案 + rev2/T02 在飞无信封：`_tick` 不返回 T01 的 `propose_pending`（该 tick 的返回应体现 T02 的在飞/接管，不是被 T01 按住）；
- b. 仍在飞且 blocked 的 T01 有未决提案：仍然唤醒，且 `_consume == 0`、`task.completed/accepted` 零条（上一轮的性质不许回退）。

### F3′ 「占槽」= 记录仍在跑，不是「记录存在」

`supervisor_wake.py:119` 判 `self.budget.read().active is not None`；但 `supervisor_budget.py:379` 收口后**保留**记录（状态 `completed`），永不回 `None`。反例：B 持槽、B 先完成、A 仍在飞且无信封——连续两 tick 都 `in_flight`，所有者仍是 `B/completed`，计数 1，`_tick` 在 `:133` 就返回，`A` 永远拿不到槽也永远收不了口。

**要做**：占槽判定改成"活动记录且仍在跑"（`RunBudgetState.is_active` 这类既有判据），`completed`/`killed` 不算占槽；仍然**每 tick 至多接管一个**孤儿。

**断言**：
- a. B 先 `complete_run`、A 在飞无信封：下一 tick 对 A 接管**一次**；再一 tick 不重复计费（计数不变）；
- b. 上一轮的双孤儿稳定用例继续绿（两 tick 计数不涨、不误触熔断）。

## 3. 必修一条 P2

### P2-2 非所有者收口不许宣告全局排空

`supervisor_wake.py:99` 只为匹配的所有者调用 `complete_run`，但 `:100` 对任意 `did` 都调用 `on_inflight_settled`。内存实测：上限 1、B 持槽且 `draining_to_pause`，只执行 `_finish_budget(A)` → B 仍 `running`，duty 已 `paused`，简报 `in_flight_draining=False`。

**要做**：是否结束 draining 由**剩余在飞事实**决定，不能把任一次收口成功当成全局排空。

**断言**：A 先收口、B 仍在飞 → duty 不得变 `paused`、简报不得报已排空；B 收口后才允许。

## 4. 我裁定的不做项（不要顺手改）

- **P2-1（`plan_model.py:22/236` 不按 FLOW 校验 `task.unblocked.to`，`supervisor_adhoc:212` 又优先选 plan 判为 active 的任务）**：这是**既有读侧缺口**，不在 T01 写集内，也不是 r4 引入。已记入 `docs/M10-BACKLOG.md`，归 PRD 轮之后的修图。**r5 不许动 `plan_model.py`、`supervisor_adhoc.py`、`ledger_view.py`、`supervisor_converge.py`。**

## 5. 边界与预算

| 文件 | 现 | 上限 | 要求 |
|---|---|---|---|
| `src/codist/supervisor_wake.py` | 390 | **400（硬）** | 本轮改动尽量净 ≤ 0；超了就把旧分支整理掉，别删语义 |
| `src/codist/supervisor_judge.py` | 656 | 706 | F1′ 只改完成序记录与判据 |
| `tests/test_m10_dispatch_wiring.py` | 581 | 不设新上限 | 新断言写这里 |

写集：上面三个文件。**不动** `submit.py`（F4 已关闭）、`supervisor_budget.py`（DRW-0025 所属）、ARCH、图纸、账本、`dispatch/**`。

## 6. 门禁的已知红（不要试图修）

`py -X utf8 -m codist.arch check arch/ARCH-0001.md` 现在会且**只**会报两条：

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: 506 增到 656，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: 457 增到 458，无足额增长审批
```

这两条是**额度机制**的问题（08:18 授权存在，但追加校验要求 `from == 实测`、回放要求 `from ≤ 锚点`，已增长文件无法补记），由我按 R1 例外顺延到 PRD 轮之后的 ARCH rev 一并结算。**你不许写 ARCH、不许写 `ratchet.allocated`、不许升 ARCH 版**；把这两条原文贴进报告即可。

## 7. 必须自跑的证据

- `py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring`（必须全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_wake`（只允许**两条**既有失败：`test_legacy_channel_records_effective_timeout`、`test_cold_start_does_not_use_local_pid_as_remote_termination`）
- `py -B -X utf8 -m unittest tests.test_supervisor_judge`（全绿）
- 三个文件的行数、`arch check` 的两条原文
- 报告里贴**实际命令原文**与退出码。

## 8. `report-r5.md` 要什么

**路径必须是 `dispatch/DRW-0054/T01/report-r5.md`**（上一轮落到了仓库根目录，不要再犯）。内容：结论先行（r5 是否把 F1′/F2′/F3′/P2-2 关掉、还剩什么）→ 逐条"改哪行 / 断言 / 删掉哪行会让哪条断言变红" → 行数表 → 套件输出 → 未做项与理由 → 存疑点。禁止在评审落盘前写"已通过验收"。
