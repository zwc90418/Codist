# 施工 r3：DRW-0054 / T01——收口所有权与版本边界

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。r2 已交（`report-r2.md`），第二轮评审 `dispatch/DRW-0054/T01/astra-r2.md` 仍判 **暂不受理**：原 5 条 P1 里 3 条关闭、1 条关闭但带 P2、**1 条只关了单任务正常路径**，另提 3 条新 P1（A/B/C）与 1 条 P2。本轮只修这四条，**不扩范围**。

## 0 硬约束（同上轮，违反即返工）

1. 只准改：`src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/worker.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`。
2. **`supervisor_wake.py` ≤400（现正好 400，净增必须 ≤0）**、`supervisor_preview.py` ≤400（现 400，净增 ≤0）、`worker.py` ≤477（现 458）、`supervisor_judge.py` ≤706（现 581）。不许改 ARCH、不许写 `grant`/`ratchet.allocated`、不许新模块。
3. 不许改图纸/账本/`.codist/**`/`arch/**`/`prd/**`/`drawings/**`/`reviews/**`；不许 Git；不许新增事件类型或队列 schema；不许动 T02 的三个测试方法。
4. 不许改既有断言去迎合代码；只许加断言、加测试方法。不许跑 `scripts/review.py`。
5. 已披露、不许重复报：K2 的 `tests.test_supervisor_wake` 2 failures + 1 error（reason `review-model … channels=[]`）；`E_CREATED_COVERAGE` 5 条指 T02 未写方法；本轮仍**不升版**（`amend` 被 full check 挡）；测试文件超图纸 110 行声明（已记账）；只验离线接缝；`BLOCK_WORKER_DENYLIST` 不进接线负例码。

## 1 三条 P1 + 一条 P2 的验收判据

### P1-B（真缺陷，必修）「旧 pin 的证据能受理进新版本」

`_advance` 用**派工当时**的 pin 取任务块（`supervisor_wake.py:278`），但没有与**当前**活动 pin 比较；`_task_event` 写的 `task.accepted` 也不带 revision；`_append_at_head` 的 HEAD 复核抓不到 **tick 开始之前**发生的升版。

**要求**：

- 历史 pin 只用于**验旧证据**（读回执、执行闸门），推进任务（写 `task.completed` / `review.requested` / `task.accepted`）前必须另核**当前**活动 pin 与派工时的 `(drawing_id, revision, drawing_hash)` 一致；
- 派工之后若发生 `drawing.closed` 或 `drawing.reopened`，旧请求不得再推进；
- 写入时在锁内再复核一次（不能只靠 tick 开头的快照）。
- **新测试**：rev1 派工并完成、随后只激活图 rev2（不重新激活任务）→ `_advance` 必须**拒绝推进**（不执行旧闸门、不写 `task.completed`/`task.accepted`），并给出可诊断的拒绝（原码或既有码，不要发明新码）；`close → reopen` 同理。

### P1-C（真缺陷，必修）「全图最后一派 ≠ 该收口的一派」

`resident_request` 先取**全图**最后一条 `dispatch.requested`，再看该任务状态。后果：T01 已完成待评审，而 T02 后派又 `blocked`/`skipped` 时，选择器返回 `None`，**T01 被遮住**（`done` 阶段且无清单就再也找不回来）。反向：`plan_model` 把所有 `task.unblocked` 折成 `active`（`plan_model.py:22`），`to=repairing` 也会重新命中旧派工，而 `ledger_view.py:85` 认实际 `to`。

**要求**：

- 选择「尚可收口的请求」按**任务 + 派工 + 激活轮次**筛，再定顺序：同一任务只认其**最新**请求；不同任务之间不得互相遮蔽；
- 任务状态折叠要认 `task.unblocked` 的 `to`（`to=repairing` 不得当成 `active`）。**不许**改 `plan_model.py`（不在写集）——在判定侧按账本事实自行折叠，或复用 `ledger_view` 里认 `to` 的实现；
- **新测试**：(1) T01 completed 待评审 + T02 后派且 blocked → T01 仍被收口；(2) `task.unblocked(to=repairing)` 之后**不重放**旧派工。

### P1-A（**裁定：不按「仅本 actor」实现**，但要消除双判据）

评审要求「消费回执与推进任务前共用同一条所有权判据」，并主张外部 actor 的派工不能被常驻督导收口。**我裁定不采纳「仅 ACTOR 收口」**，理由两条，已记 `status.md`：

1. 仓内没有 REQ/AC 把「派工生命周期只能由发起者收口」写成合同；`dispatch._ACTOR` 是 `codist.dispatch`，而 `codist.worker run` 的派工正是这个 actor——若只有 `codist.supervisor` 能收口，CLI 派工将永远无人推进，与 `_advance` 的既有职责冲突；
2. 「冷启动替其他 actor 收口」在 r2 **之前**就存在（旧 `:162`/`:166` 的 in-flight 路径同样不查 actor），不是本轮引入。

**但必须做的**：把两条路径（`resident_request→_settle` 与 `folded.in_flight` 的孤儿收口）收敛到**同一条判据**上，判据写成一处的纯函数（放 `supervisor_judge`），内容 = 「绑定当前活动 pin + 该任务的最新请求 + 任务状态允许收口 + 未被 close/reopen 隔断」，不再出现「一条查 actor、一条不查」的分叉。**新测试**：同一图里放入另一 actor（`{"role":"operator","id":"codist.flow"}`）发起的 `requested/started/ended`，断言它**走同一条收口判据**（被收口或按同一规则拒绝，取决于其绑定是否成立），并断言不会出现「两条路径结论不同」——即用同一个纯函数对同一事件序列给出同一答案。

### P2（必修，低成本）签名兼容

`supervisor_preview.py:391` 把「参数名叫 `pre_probe`」当成「可用关键字传入」。位置专用参数（`def _p(pre_probe=None, /)`）会被塞关键字并 `TypeError`。**要求**：只认 `POSITIONAL_OR_KEYWORD`、`KEYWORD_ONLY` 或真正的 `VAR_KEYWORD`；补一个位置专用参数的兼容用例（断言不注入、不抛 `TypeError`）。

## 2 现有证据必须继续全绿

`C-01…C-12` 逐条 exit 0；`tests.test_m10_dispatch_wiring`、`tests.test_m10_redispatch`、`tests.test_m10_preflight`、`tests.test_supervisor_preview`、`tests.test_supervisor_converge`、`tests.test_supervisor_judge` 全绿；`tests.test_supervisor_wake` 仍只允许 K2 那 2 failures + 1 error（**不得新增**失败）。

## 3 报告（写 `dispatch/DRW-0054/T01/report-r3.md`）

```
STATUS: done | blocked
## 结论
## B / C / A / P2 逐条处置
| 项 | 改了什么（文件:行） | 证明它的用例 | 删掉哪一行会让它变红 |
## 交付与行数
## 证据退出码（C-01…C-12 与六组套件原样）
## 剩余风险
```

**停住**：不写 `task.accepted`、不写 `drawing.*`、不跑评审、不 Git。
