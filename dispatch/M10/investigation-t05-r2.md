我先按 reviewer 只读口径做前置检查，并读取报告与必读文件。
All material hashes match. Running `codist.next` with `python -X utf8` and reading the core files.
I'll wait for the debug run to finish.
Waiting for the prototype copy to finish before applying the candidate fixes outside the repo.
The copy is still running. I'll pick up once it finishes.
Waiting for the prototype regression run.
Waiting for the comparison and fix-verification run.
# DRW-0059/T05 r2 定向独立调查报告

**结论：三项都属实，而且都已在仓外复现。建议 r2 改动：no-go；按下面三处修好后：go（附条件）。**

| 发现 | 真伪 | 严重度 | 仓外复现 | 修复后 |
|---|---|---|---|---|
| F-01 | 真 | P1，维持 | 已复现：常驻路径放行；同一时点非常驻路径判 `risk_note` | 已消除 |
| F-02 | 真 | P2，维持 | 已复现：批准被推迟约 2.8 秒，冷启动再次暂停 | 已消除 |
| F-03 | 真 | P2，维持 | 已复现：裁决落在 t0，但它依赖的事实在 t1 | 已消除 |

调查全程只读：没有写仓库文件、Git、账本、注册表、图纸或评审报告。所有复现和原型都放在 `%TEMP%\drw0059-t05-r2\`。报告和五个文件的 SHA-256 已核对，与输入一致。

关于运行环境：在沙箱里跑测试时，临时目录的重命名会报 WinError 5，导致 45 项全部失败，这是环境问题。所以测试是在沙箱外跑的，并设了 `PYTHONDONTWRITEBYTECODE=1`、`TEMP` 指向仓外。

---

## 1. 逐项核实：事实链

### F-01：常驻 worker 完成时，未来的 `note.closed` 能提前解除当前风险

- **tick 拿到的是按时间过滤的视图。** `supervisor.py:127` 用 `aware_events_up_to(raw, at)` 生成 `runtime.events`，`:383` 把它传进 `wake.tick`。
- **future 已完成时跳过了风险检查。** `supervisor_wake.py:128` 写的是 `(None if self.active.future.done() else self._dispatch_signal(...))`，所以对可见事件的风险检查不做。变更前（HEAD）这里无条件先检查，git diff 已核实。
- **随后改用物理账本判断。** `:249` 进入 `_finish_terminal`；`:251` 的 `events = self.store.verified_events()` 是全量账本，没按 at 过滤；`:257` 把它交给 `_terminal`。
- **风险判断吃进了未来的关闭事件。** `:273` 的 `self._dispatch_signal(at, events, requested)` 用的是全量账本。`supervisor_judge.py:455` 把传入集合里所有 `note.closed` 都算作已关闭，于是 `:461` 不再返回 `risk_note`，流程进入 `_advance`，会写入 `task.completed` 或 `task.accepted`，这是不可逆的落账。
- **对照：** 非常驻路径（`:134`、`:173`）全程用可见视图，同一时点会暂停。

同一根因还有一个变体：未来的 `proposal.decided` 也能提前消掉 `propose_pending`。下面的修复一并覆盖。

**严重度 P1 维持。** 它是相对 HEAD 的回退，后果是不可逆的状态迁移，常驻和冷启动对同一时点给出不同结论（R17/R22）。触发窗口受「未来事件 5 秒容忍」限制，比较窄，但不改变定级。

### F-02：本轮请求之前、已结清的旧提案能推迟本轮批准

- **筛选缺下界。** `supervisor_resume.py:258` 收集 `pids` 和 `:265` 纳入 `proposal.raised` 时，都只有 `row["seq"] <= end_seq` 这个上界，没有本轮 `requested.seq` 下界。
- **旧裁决也被带进来。** `:266` 只要 `proposal_id ∈ pids` 就纳入对应的 `proposal.decided`，旧提案的裁决因此也会抬高时间。
- **对照：** 判定本身只看本轮区间。`:322` 的 `_terminal_proposals` 用 `requested.seq < seq < ended.seq`；`:350`、`judge:458` 跳过 `seq <= requested.seq` 的行。所以旧提案对裁决结果没有影响，却影响了落账时间。
- **后果：** `supervisor.py:255` 首次提交用这个偏大的时间作为 `at`，`authority:386` 落账 `at=at_iso`。之后时点 t 的冷启动看不到这次批准，于是重发 `propose_pending` 唤醒并停机，需要人工重启。

**严重度 P2 维持。** 失败方式是安全侧的，会自愈，但每次都要人工介入。

### F-03：pending 恢复锁内重验通过，提交仍沿用旧时点和旧快照

- **恢复用的都是旧值。** `supervisor.py:240` 的 `verify_journal_entry` 返回 `pld`（planned 的 at 是 t0）、`od`（旧快照）和 `rec_at = t0`。
- **重验结果只用了一部分。** `:248` 用全量账本和 `terminal_commit_time(events, read_time())` 生成 `rechecked`，但只消费了 `allowed` 和 `target`。
- **提交仍用旧值。** `:249` 和 `:251` 用 `at=pl["at"]`（t0）追加，ops 记录在 `rec_at`，`od` 的 `snapshot.ledger_seq` 仍是旧值。
- **为什么不能直接改时间戳：** `authority:393` 把 planned 的 at 锁进了 journal 哈希，提交态重放（`:242` `_match_planned`）要求逐字节一致。所以修复只能「重新规划并改写 pending」，不能只改 at。

**严重度 P2 维持。** 没有找到错派工：t0 时原裁决本身成立，实时 tick 在 t2 之后能看到全部事实。问题在于：裁决的 at 早于它所依赖的事实，按 t0 回放时能看到裁决、看不到依据，审计快照也说错了位置（R17/R22）。

---

## 2. 仓外复现

复现脚本是 `repro.py`，跑的是仓库原字节（`PYTHONPATH=F:\codist;F:\codist\src`）：

| 场景 | 实际结果 |
|---|---|
| F-01：常驻 worker 完成，风险可见，`note.closed` 时间为 tick 时点 +4 秒；按 at 过滤后 tick | `{'result':'ADVANCED','advance_called':True,'visible_has_close':False}` |
| F-01 对照：同一时点、同一账本，走非常驻路径 | `{'action':'wake','trigger':'risk_note'}` |
| F-01 对照：没有关闭事件 → `risk_note`；关闭事件可见（时点 −0.5 秒）→ 放行 | 符合预期 |
| F-02：本轮请求前放旧 `proposal.raised` 和 `proposal.decided`，时间为 t0+4 秒，在 t1 裁决 | `committed_at` 比 t1 晚 2.77 秒；时点 t1 冷启动 `trigger: propose_pending` |
| F-02 对照：没有旧提案 | 延迟 0 秒，冷启动 `dispatch` |
| F-03：t0 留下 pending；t1 单独裁决本轮的 worker continue 提案；t2 恢复 | `appended_at = t0`，`causal_chain_time = t1`，`ops_snapshot_seq = 10`，而 t1 事实在 seq 11；按 t0 回放 `{'approval_visible':True,'t1_causal_fact_visible':False,'fold_state':'granted'}` |

另外一个限制：未来事件超过 5 秒时，派工 tick 会直接报 `E_SUPERVISOR_WAKE_INVALID future-event`（实测 30 秒偏移被拦下）。所以 F-01、F-02 的实际触发窗口不超过 5 秒左右。

---

## 3. 最小修复方案

只动 T05 五文件写集，不碰禁写模块。原型改动是 13 处增、13 处删，行数不变：

| 文件 | 改前 | 改后 |
|---|---|---|
| `supervisor_resume.py` | 397 | 397 |
| `supervisor_wake.py` | 400 | 400 |
| `supervisor.py` | 400 | 400 |
| `supervisor_authority.py` | 400 | 400（不改） |

### F-01：`supervisor_wake.py`，3 行替换

只有风险和提案信号改用 tick 可见视图；`_advance` 仍用物理账本，保持 HEAD 语义和物理头并发保护。`dispatch.ended` 的 at 等于 started 加时长，不晚于 tick 时点（`supervisor_reconcile.py:387-391`），所以过滤后仍在视图里。

```diff
-        return self._terminal(at, events, requested, ended)
+        return self._terminal(at, events, requested, ended, visible=supervisor_resume.aware_events_up_to(events, at))
-    def _terminal(self, at, events, requested, ended, *, disposition=None):
+    def _terminal(self, at, events, requested, ended, *, disposition=None, visible=None):
-        return self._dispatch_signal(at, events, requested) or self._advance(at, events, requested, ended)
+        return self._dispatch_signal(at, events if visible is None else visible, requested) or self._advance(at, events, requested, ended)
```

### F-02：`supervisor_resume.py`，3 行替换

```diff
-    end_seq = end_ev["seq"] if end_ev is not None else -1
+    end_seq, req_seq = (end_ev["seq"], att.request["seq"]) if end_ev is not None else (-1, -1)
 ...  row.get("type") == "proposal.raised" and req_seq < row["seq"] <= end_seq   # :258
 ...  kind == "proposal.raised" and req_seq < row["seq"] <= end_seq and          # :265
```

`proposal.decided` 这一侧有意不加下界。`judge:456` 的 `decided` 集合不看 seq，同一 id 的旧裁决确实会影响信号，属于真实因果。

### F-03：`supervisor.py:248-254`，原 7 行改为 7 行

做法：terminal 的 pending 还没落账，而且自 `rec_at` 之后出现了新的因果事实时，跳过旧恢复，回落到 `:255` 的首次提交路径。那条路径会在同一把锁里重新取时、重新规划、改写 pending、追加并提交，journal 哈希自然一致。没有新因果事实时，仍按原样以 t0 恢复。原 `:252` 的截断检查并入上一行，用文件里已有的 throw 写法，腾出一行给新的 `if` 头。

```python
if not (terminal and rb["allowed"] and any(ev is None for _, ev, _ in plan_hits) and _checked_time(supervisor_resume.terminal_commit_time, events, rec_at, eff_req.target, err_cls=sa.AuthorityError, path="/events") > rec_at):
    <原 248>  # 无新因果时：锁内重验，不再授权则冲突拒绝
    <原 249> <原 250>
    <原 251>; (None if not ops_entry.get("truncated") else (_ for _ in ()).throw(sa.AuthorityError(sa.FIELD_RANGE, "/ops", "ops entry truncated", "input_error")))
    <原 253> <原 254>  # return
# 否则落到 :255 首次提交路径（重新规划）
```

### 必须新增的回归测试

都放在 `tests/test_supervisor_resume.py`。建议直接加到 `Resume` 类里，并加一个按 at 过滤的 tick 辅助函数。原型里我用了子类，会把 45 项继承用例重复跑一遍，正式落地不要这么做。

| 测试 | 类型 | 修复前 | 修复后 |
|---|---|---|---|
| `test_resident_completion_ignores_future_note_close`：风险可见、关闭事件在 +4 秒 → `risk_note`，不调用 `_advance`，没有 `task.completed` | 反例 | FAIL | PASS |
| `test_resident_completion_honours_visible_note_close`：关闭事件可见 → 放行 | 正例 | PASS | PASS |
| `test_settled_pre_request_proposal_does_not_delay_terminal_approval`：旧提案和旧裁决在 +4 秒 → commit 时间等于 t1，冷启动 `dispatch` | 反例 | FAIL | PASS |
| `test_pending_terminal_ruling_replans_after_newer_causal_fact`：t1 有新因果事实 → 落账 at ≥ t1，按 t0 回放看不到裁决，同 key 重放返回同一事件 | 反例 | FAIL | PASS |
| `test_pending_terminal_ruling_without_new_causal_fact_keeps_planned_time`：只有无关事件 → 仍按 planned at 恢复，`replayed=True` | 正例 | PASS | PASS |

F-02 的正例沿用现有 `:943` 的 `interval_proposal` 和 `matched_decision` 两个变体，修复后仍是 `t_plus`。断言 ops 时间时注意：`_format_iso` 截到毫秒，只能断言 `>= t1`，不能要求与事件 at 相等（原型里第一版就踩了这个坑）。

---

## 4. 同根边界排查（有界）

结论：**没有必须本轮修的第四处缺陷。**

| 接缝 | 检查点 | 结论 |
|---|---|---|
| 时间过滤视图 vs 物理账本 | `_finish_terminal` → `_terminal` 信号判断 | F-01 |
| | `:164` `resumed_ledger_head`、`_verify_no_drift_check` 的非连续子序列 | 设计内保护，已有测试 |
| | `:269` 常驻路径对全量账本折叠 disposition | 刚结束的 dispatch 不可能已有批准（proposal id 含 ended seq），走不到 |
| | 常驻 `_advance` 读物理账本（`_classify_findings` 可能看到未来的 `finding.adjudicated`） | HEAD 就是这样，不是 T05 引入的；建议记 TODO，本轮不扩 |
| 请求区间 | `terminal_commit_time` 的 raised 筛选 | F-02 |
| | `_terminal_proposals`、`dispatch_wake_signal`、fold、`is_terminal_successor` | 区间都对 |
| | `task_dids`、`task.*` 也没有下界 | 这些由督导时钟写入，基本单调，而且 `task.activated` 有意计为因果，不修 |
| | 结束之后才提出的提案不计入 commit 时间 | 有物理头复核（`resumed_ledger_head` 返回 None）兜底，会以 WAKE_INVALID 停下，不会误派 |
| pending 重验与提交 | `:248` 到 `:251` | F-03 |
| | 已落账的重放、已有 ops 复用、blocked 唤醒恢复 | 正确；非 terminal 的 pending 不受影响 |

---

## 5. 修复对既有保护的影响（原型实测）

- **82 项聚焦测试**（resume、authority、converge、p2_042）：修复后全部通过。原型那次运行共 132 项，唯一失败是我自己新增测试的毫秒精度断言，修正后 5 项新增重跑通过。
- **`test_supervisor_wake`**：基线和原型失败的用例名都是同样的 15 个（`E_REVIEW_RECORD_STALE` 和 inbox 文件缺失，属于既有或环境问题），修复没有引入新失败。基线上 `test_three_triggers` 通过。
- **完整物理头并发保护**：不受影响。`_advance` 仍读物理账本，`resumed_ledger_head` 和 `start_dispatch` 的头哈希比较都没改。
- **终态批准可见性**：F-02 修复后，批准在 t1 即可见，冷启动直接派工；`clock_lagged`、`unrelated_future`、`post_approval_*`、历史图纸等用例全部通过。
- **journal 幂等重放**：提交态重放和「已落账的 pending 重放同一事件」都通过。F-03 走重新规划时会改写 pending 再提交，同 key 第二次调用 `replayed=True`，返回同一事件。并发拒绝、旧拒绝、后到拒绝、naive 时间戳、信封删除、I/O 故障分类这些用例都通过。

---

## 6. 建议与残余风险

**建议：** 现状 no-go。按 §3 的三处改动加 5 项回归后，建议 go。这只是调查建议，最终由督导裁决。

**残余风险：**
1. F-03 走重新规划时，这次调用返回 `replayed=False`，与「pending 恢复」的旧语义不同。如果策略层在新事实下拒绝（而不是 fold 层抛错），会落一条 `capability.denied`，不再是冲突拒绝。现有用例都是 fold 层抛错，零写入。
2. 常驻 `_advance` 读物理账本是 HEAD 既有问题（见 §4），建议记入 `docs/TODO.md`，本轮不扩。
3. 未来事件 5 秒容忍是另一处闸门，限制了 F-01、F-02 的实际影响面，但没有消除根因。

**推荐最小改动清单：**
1. `supervisor_wake.py`：3 行替换，信号判断改用可见视图。
2. `supervisor_resume.py`：3 行替换，加本轮 `requested.seq` 下界。
3. `supervisor.py`：248-254 行重排，新因果事实出现时回落到首次提交路径重新规划。
4. `tests/test_supervisor_resume.py`：在 `Resume` 类里加 5 项回归（3 反 2 正）和一个按 at 过滤的 tick 辅助函数。

原型和复现材料都在 `%TEMP%\drw0059-t05-r2\`：`repro.py`、`apply_fix.py`、`new_tests.py`，原型副本在 `proto2`（已修复）和 `proto3`（未修复对照）。
