Input hashes all match the report. Reading the wake/supervisor modules next.
Core picture is forming. Now checking the HEAD baseline for the resident signal path, the judge signal/attempt helpers, and the test fixture's clock.
Now running the dynamic reproductions. First, a baseline run of the focused suite out-of-repo (TEMP redirected, no bytecode writes) plus timing of the F-04 test.
While the repro runs, I'm staging the prototype copy (src, tests, config only) in scratch.
Applying candidate fixes to the prototype copy (outside the repo) while the baseline repro finishes.
Now the prototype test changes: fix the 1019 contract, rewrite the F-04 test with frozen clocks, and add the new positive/negative regressions.
Now a mutation runner to prove the rewritten F-04 test still catches the r2 F-02 regression (no assertion weakening).
While that runs, scanning the test file for other wall-clock-elapsed assertions (seam 3).
A timer is already waiting on that run. I'll pick up when it finishes.
# DRW-0059/T05 r3 定向独立调查报告

**结论：四项都属实，都已在仓外复现，严重度维持 P1/P2/P2/P2。按现有累计包：no-go。按 §3 的最小改动修复后：go，残余风险见 §6。**

| 发现 | 真伪 | 严重度 | 复现结果 | 原型修复后 |
|---|---|---|---|---|
| F-01 | 真 | P1，维持 | 批准落在 t0，完整重放结果仍是 `paused` | 被拒，0 次追加 |
| F-02 | 真 | P2，维持 | 批准被推迟 3.79 秒，冷启动再次暂停 | 延迟 0 秒，冷启动派工 |
| F-03 | 真 | P2，维持 | 常驻路径报 `propose_pending`，冷启动报 `risk_note` | 两条路径的唤醒包一致 |
| F-04 | 真 | P2，维持 | worker 慢 4.2 秒时，测试在调用裁决前就失败 | 慢机通过；重新引入 r2 的 F-02 缺陷时仍会失败 |

**范围与环境**
- 全程只读：报告和五个文件的 SHA-256 与输入一致；`git status` 前后相同。仓库内没有写过任何文件，所有原型都放在仓外 scratch 目录。
- 测试在沙箱外运行：沙箱里临时目录的 `os.replace` 会报 WinError 5（r2 遇到过同一问题）。运行时设了 `TEMP` 指向 scratch、`PYTHONDONTWRITEBYTECODE=1`。

---

## 1. 逐项事实链

### F-01（P1）：同图同版切到 T02 后，督导仍能为 T01 写入一条完整账本无法兑现的批准

**事实链：**
- **重放规则：** `supervisor_resume.py:116-119` 规定，请求之后只要出现同图同版的任意 `task.activated`，就直接返回 `paused`，不再读后面的批准。`:122` 要求请求时被选中的任务等于 T01。T01 自己被重新激活时也走这条（`tests:574` 的 `"reactivated task"`）。
- **落账时点的规则：** `:253-257` 的因果集合只收录与 T01 匹配的 `task.*`（`_task_match`，`:186-190`）。T02 的激活不在集合里。
- **落账：** `:259-267` 的 `terminal_commit_time` 因此不会把时点推到 T02 激活之后。`supervisor_authority.py:384` 用这个时点做 `_ordered_events(at≤moment)` 过滤，看不到 T02 激活，于是 fold 判为可裁决。`supervisor.py:252/254` 在锁内重新取时、复核信封，用的还是同一个时点，所以没有拦住。

**两条规则互相冲突：** `tests:1029-1030` 把同图 T02 的未来激活列为无关事件，断言时点仍是 t0；但同一条事件进入 fold 后会在 `:119` 判为 `paused`。也就是说，这个测试把错误的契约锁进了回归。

**正确契约（单一事实来源，R3/R17）：** 终态批准的落账时点，必须不早于所有能改变 `fold_terminal_disposition` 结果的事实。因果集合必须收录 `:116-117` 同一个判断命中的事件：请求之后、同图同版的任意 `task.activated`。范围按 `task_registration` 同时比对图号和版本。

**定级理由：** 守住了 fail-closed。`resumed_ledger_head`（`supervisor_wake.py:293-296`）按完整账本做 fold，结果不是 `dispatch`，于是 `_launch`（`:180`）报 WAKE_INVALID，没有发生误派。但违反的是 T05 的核心交付（终态因果链的时间投影）：账本里会永久留下一条批准，按时点 t0 看是 `granted`，按完整账本看是 `paused`。按跨门槛取高，维持 P1。

### F-02（P2）：旧图版或旧轮次的同名派工会推迟本轮批准

**事实链：**
- `:244-245` 按目标字符串收集全部历史 worker 请求的 `dispatch_id`，没有下界；`:256` 把这些派工的所有 `dispatch.*` 事件都算作因果。
- 同样的问题也出现在 `task.*`：`:255` 的 `_task_match` 不检查版本，也没有下界，旧时期 T01 的 `task.accepted` 一样会推迟批准。

**为什么应截断：** fold 只消费三类派工事实：本轮 `dispatch_id` 的开始与结束（`:132-137`），以及请求之后对同一目标的新请求（`:127`）。`resident_attempts` 也只绑定每个目标的最新请求（`judge:367`、`:397`）；任务状态在每次激活时重置（`judge:388-391`）。所以本轮请求之前的派工、T01 当前激活之前的任务事实，都不是因果。

**定级理由：** 失败是安全侧的，但获准之后的冷启动会继续暂停，需要人工介入。维持 P2。

### F-03（P2）：常驻路径漏报当前 `risk_note`

**事实链：**
- `supervisor_wake.py:128` 在 `future.done()` 时跳过信号检查。HEAD 版本是无条件先检查，已用 git diff 核实；T05 改成跳过，是为了让唤醒包带上终态的 `proposal_id`。
- 之后流程走 `:249` → `_finish_terminal` → `:257` → `_terminal`。`:272` 对 `propose_pending` 直接暂停，只有 `ready_to_accept` 才会走到 `:273` 的信号检查。
- 冷启动在 `:134` 先用可见事件和 disposition 调 `_dispatch_signal`。`judge:457-464` 返回请求之后的**第一个**开放信号。

**两条路径的优先级应统一为：** 常驻路径对任何终态都先用本 tick 的可见视图、带上 disposition 和 ended，执行与 `:134` 相同的 `_dispatch_signal`，没有信号时再按终态暂停。

**定级理由：** 两条路径都会停机，没有不可逆迁移；但交给操作员的原因、证据和 `reason` 文案都不同，而且相对 HEAD 是回退。维持 P2。

### F-04（P2）：测试断言依赖四秒墙钟

**事实链：** `tests:1069-1070` 用真实时钟取 `now+4s`。`:1078` 调用 `start_paused()`，里面是两次真实 CLI 冷启动。`:1081` 断言链上最大时间早于这个值；时钟直到 `:1082` 才注入。

**修法：** 在 `start_paused` 期间同时冻结 `supervisor.clock` 和 `ledger_store.clock`（`:862` 和 `:1670` 已经这样用过）。这样就能断言 `at == base`，同时保留 `at < later` 的严格断言，不削弱测试。

---

## 2. 仓外动态复现

| 场景 | 当前字节的结果 | 原型的结果 |
|---|---|---|
| **F-01**：T01 暂停后，追加同图同版 T02 激活（时间 t0+4，seq 11），在 t0 为 T01 提交批准 | T02 激活不在因果集合，时点偏移 0；批准写入 seq 12。完整重放 `paused`，按 t0 看 `granted`。t0 时冷启动报 `E_SUPERVISOR_WAKE_INVALID`（task or terminal approval changed）；t0+5 时冷启动报 `propose_pending`，唤醒包没有 `proposal_id`；再次裁决报 `E_FIELD_OUT_OF_RANGE` | T02 激活进入因果集合，时点偏移 4 秒；裁决被拒（`proposal_id does not match an undecided paused terminal`），`proposal.decided` 为 0 |
| **F-02 端到端**：先放一轮同名旧派工（请求、开始、结束，时间均为 +4 秒），再走本轮暂停、裁决、冷启动 | 旧结束事件在因果集合，批准偏移 3.79 秒；时点 t 冷启动报 `propose_pending` | 不在因果集合，偏移 0，冷启动 `dispatch` |
| **F-02 函数级**：在当前图纸激活之前插入旧派工 / 旧 `task.accepted`（时间 +4 秒） | 两者均偏移 4.0 秒 | 均为 0 |
| **F-03 先风险**：worker 先记 `risk_note` 再以 `propose_pending` 结束 | 常驻 `propose_pending`（带 `proposal_id`、信封证据）；冷启动 `risk_note`（无 `proposal_id`） | 两条都是 `risk_note`，唤醒包逐项一致 |
| **F-03 先提案**：对照组 | 触发器一致，但 `reason` 文案不同 | 完全一致 |
| **F-04**：worker 注入 4.2 秒延迟 | 在 `assertLess` 失败，裁决未执行 | 改写后的测试通过 |
| **F-04 变异检查**：重新引入 r2 的 F-02 缺陷（请求前的提案计为因果） | — | 改写后的测试失败，说明断言没有被削弱 |

---

## 3. 最小修复方案（仅 T05 五文件写集）

| 文件 | 改前 → 改后 | 改动 |
|---|---|---|
| `supervisor_resume.py` | 397 → 398（≤400） | 增 6 删 5 |
| `supervisor_wake.py` | 400 → 400（净增 0） | 2 行替换 |
| `supervisor.py` | 400，不改 | 修复经 `terminal_commit_time` 自动传导到 `:248`、`:252` |
| `supervisor_authority.py` | 400，不改 | 修复经 `terminal_commit_time` 自动传导到 `:384` |

不涉及 `worker.py`、`supervisor_judge.py` 等禁写模块。

**`supervisor_resume.py`（F-01 + F-02）**
```diff
-def _causal_drawing_seqs(events, drawing_id, req_seq) -> set[int]:
+def _causal_drawing_seqs(events, drawing_id, req_seq, revision=None) -> set[int]:
@@ 在 closed/reopened 分支之后、return 之前
+        elif kind == "task.activated" and seq > req_seq and (scope := ctx.task_registration(row.get("object") or {}, body)) and (scope.registration["drawing_id"], scope.registration["revision"]) == (drawing_id, revision): causal.add(seq)
@@ terminal_causal_seqs
-    task_reqs = [row for row in events if _worker_request(row, clean_target)]
-    task_dids = {row["payload"]["dispatch_id"] for row in task_reqs}
-    causal_drw = _causal_drawing_seqs(events, drawing_id, task_reqs[-1]["seq"] if task_reqs else None)
+    task_reqs = [row for row in events if _worker_request(row, clean_target) and row["seq"] >= req_seq]
+    task_dids, act_seq = {row["payload"]["dispatch_id"] for row in task_reqs}, max((row["seq"] for row in events if row["type"] == "task.activated" and row["seq"] < req_seq and _task_match(row, clean_target, drawing_id, task_id)), default=-1)
+    causal_drw = _causal_drawing_seqs(events, drawing_id, task_reqs[-1]["seq"] if task_reqs else None, att.pin.revision if att is not None else None)
-        if ((kind := row.get("type", "")).startswith("task.") and _task_match(...))
+        if ((kind := row.get("type", "")).startswith("task.") and row["seq"] >= act_seq and _task_match(...))
```
- 截断点：派工从本轮请求开始；`task.*` 从 T01 当前激活开始。
- 本轮请求之后的新请求（后继派工）仍计为因果。
- 没有可结算终态时 `req_seq=-1`，行为与改前一致。

**`supervisor_wake.py:272-273`（F-03）**
```diff
-        if trigger != "ready_to_accept": return self.pause(trigger, ..., **({...} if disposition else {}))
-        return self._dispatch_signal(at, events if signal_events is None else signal_events, requested) or self._advance(...)
+        if (signal_events is not None or trigger == "ready_to_accept") and (pause := self._dispatch_signal(at, events if signal_events is None else signal_events, requested, disposition, ended)): return pause
+        return self.pause(trigger, ..., **({...} if disposition else {})) if trigger != "ready_to_accept" else self._advance(at, events, requested, ended)
```
- 冷启动 `_settle` 传入的 `signal_events` 是 None，所以非 `ready_to_accept` 终态仍不重复检查。
- `ready_to_accept` 的 disposition 恒为 None，唤醒包与改前一致。

**`tests/test_supervisor_resume.py`：必须新增或修改的正反回归（原型已全部写好并跑通）**

| 测试 | 类型 | 修复前（新测试 + 当前 src） | 修复后 |
|---|---|---|---|
| 修改 `:1019`：同图 T02 激活移入 `causal_variants["task_switch"]`，期望 t_plus；新增 `successor_request` 变体；原无关组的 T02 行改为未注册版本，作为精度对照；DRW-0900/T01 保留在无关组 | 正反 | FAIL | PASS |
| 新增 `test_same_drawing_task_switch_rejects_stale_terminal_approval`：断言在因果集合、时点 t0+4、裁决报 `E_FIELD_OUT_OF_RANGE`、账本字节不变、无裁决事件 | 反 | FAIL | PASS |
| 新增 `test_prior_same_name_round_does_not_delay_terminal_approval`：冻结时钟、端到端；批准时点等于 base，冷启动派工 | 反 | FAIL | PASS |
| 新增 `test_pre_activation_same_name_history_is_outside_terminal_chain`：dispatch / task 两个子用例 | 反 | FAIL | PASS |
| 新增 `test_resident_and_cold_paths_report_the_same_first_open_signal`：先风险（反例）与先提案（正例），常驻包必须等于冷启动包，且无 `task.completed` | 反 + 正 | FAIL | PASS |
| 改写 `:1068`：冻结时钟，断言 `at == base` 且 `at < later` | 修稳 | 慢机 FAIL | 慢机 PASS，变异仍 FAIL |

建议再补一条（原型未单独动态验证）：pending 恢复期间出现同图 T02 激活。期望 `:248` 触发重新规划后，`plan` 在 `:385` 抛错，pending 原样不变，0 追加。这对应 r2 裁决的硬约束。

---

## 4. 有界同根排查：没有第四处必须本轮修的缺陷

| 接缝 | 检查点 | 结论 |
|---|---|---|
| 任务切换 / 图版截断 | fold `:116-119` 对比因果集合 | F-01 |
| | 派工、`task.*` 无下界 | F-02（含同根的 `task.*` 变体，在同一处修掉） |
| | `_causal_drawing_seqs` 收录本图历史 closed/reopened | 图纸状态本身是累积折叠的，属于设计内；`:1552` 已覆盖 |
| | `is_terminal_successor` `:298-304`、`resumed_ledger_head` | 正确，是 fail-closed 的兜底 |
| | T01 暂停时被人工切到 T02，之后 T01 一直报无 `proposal_id` 的 `propose_pending`，且无法裁决 | 这是 fold 的既有语义，不是 T05 引入的；督导自身不会这样激活任务；结果是停机而非误派。建议记 P3 待办，本轮不扩 |
| 常驻 / 冷启动信号优先级 | `:128` 加 `:272` | F-03 |
| | 常驻路径 `:269` 用物理账本折叠 disposition | 刚结束的派工不可能已有批准，无害 |
| | r2 已登记的 `T05-R2-P3-ADVANCE-PHYSICAL-VIEW` | 保持不变 |
| 测试时钟 | 全文件检索 `datetime.now`、`assertLess` | 只有 `:1081` 拿墙钟耗时比固定偏移。其余都是先取 t0 再注入；`timeout=5`、`wait(5)` 是有界等待，不是顺序断言 |

---

## 5. 对既有保护的影响（实测）

- **聚焦测试**（resume / authority / converge / p2_042）：当前 90 项 OK；原型 94 项 OK（90 项加 4 个新测试，`:1019` 和 `:1068` 原地修改）。
- **`test_supervisor_wake`**：当前与原型都是 30 项里 27 项失败，失败用例名逐个一致。原因是 inbox 文件缺失和 `E_REVIEW_RECORD_STALE`（host admission），属于既有或环境问题。`test_three_triggers` 两边都通过。
- **完整物理头并发保护**：不受影响。`resumed_ledger_head`、`start_dispatch` 的头哈希比较和 `_advance` 都没改。
- **终态批准可见性**：F-02 修复后批准在 t 即可见；`clock_lagged`、`unrelated_future`、`post_approval_*`、历史图纸等用例全部通过。
- **journal 幂等重放**：提交态重放、已落账的 pending、重新规划、拒绝时零追加等用例全部通过。`supervisor.py` 没改，因果集合变小也让 `:248` 少触发不必要的重新规划。
- **历史图纸回归**：`:1552` 全部子用例通过。

## 6. 建议

**go / no-go：** 当前累计包 no-go。按 §3 的两处源码改动加上测试改动修复后，建议 go。修复后须重建五文件累计包、重新走正式 @2，且 P0/P1 为 0。以上只是调查建议，最终由督导裁决。

**残余风险**
1. F-03 修复后，常驻路径的 `reason` 文案统一为 "current dispatch needs operator input"。目前没有测试断言旧文案。
2. 人工切换任务导致旧终态无法裁决的停机属于既有语义，建议记 P3 待办，owner=supervisor。
3. F-01、F-02 的触发窗口受「未来事件 5 秒容忍」限制，比较窄，但修复本身不依赖这个限制。
4. pending 恢复加任务切换这条路径，按代码路径推断会被拒且零写入，没有单独做动态验证，建议补测。

**推荐最小改动清单**
1. `supervisor_resume.py`：增 6 删 5，`task.activated` 进入因果集合，派工和 `task.*` 加下界。
2. `supervisor_wake.py:272-273`：2 行替换，常驻终态先用可见视图检查信号。
3. `tests/test_supervisor_resume.py`：修改 `:1019`、`:1068`，新增 4 项回归，可选再补 pending 加任务切换。
4. `supervisor.py`、`supervisor_authority.py`：不改。

仓外材料都在 `brain/14b7d6c3-…/scratch/`：`repro.py`、`mut.py`、`runall.ps1`、`proto/`（已修复）、`cross/`（新测试配当前 src）、`out-*.txt`（原始输出）。
