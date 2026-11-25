# DRW-0025 / T03 独立只读复审（r2）

你是独立只读评审者（read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死/抢锁）**，只通过只读查看源码、图纸、PRD 与已落盘收据完成复审。

## r1 Findings（7 条）的逐条处置核验

请对照 `dispatch/DRW-0025/T03/codex-r1.json` 逐条复核以下修复：

1. **`R1-1`（进程存活三态：alive / dead / unknown）**：
   - `supervisor_reconcile.py` 引入 `PROCESS_STATES = frozenset({"alive", "dead", "unknown"})`，只在明确观测到 `"dead"` 时写入 `dispatch.reconciled`；缺少 PID / 观测为 `"unknown"` 时保持在途（`keep_running`、`reason="process_unknown"`），不结清、不重派。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_alive_process_not_settled_or_redispatched` 新增无 inflight/PID 孤儿 `D-0004`，断言未调用 `is_pid_alive` 且账本字节不变。
2. **`R1-2`（派发端与恢复端共享关联契约，支持 `worker.py` 目录布局）**：
   - **重要边界说明**：`src/codist/worker.py` 与 `src/codist/dispatch.py` **不在** `DRW-0025/T03` 及 `dispatch/DRW-0025/T03/prompt.md` 授权写集内（T03 写集仅限 `supervisor_reconcile.py`、`supervisor_loop.py`、`test_supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`；且当前 `worker.py` 不负责写 `dispatch.*` 账本事件，机器督导派发与终态消费接线归下游 T05 `supervisor_wake`）。
   - 在 T03 写集内已补齐共享契约：`supervisor_reconcile.py` 的 `InflightMeta(dispatch_id, run_id, pid, inbox_dir)`、`serialize_inflight_meta`、`parse_inflight_meta`、`inbox_rel_parts` 与 `supervisor_loop.write_inflight_meta` 原子写盘，恢复端读取同一份 `inbox_dir` 与 `run_id`，原生支持 `run/inbox/<run_id>.done.json` 与 `worker.py:195-196` 的 `.codist/runs/<uuid>/inbox/<uuid>.done.json`。
   - `test_orphan_with_envelope` 使用真实 `uuid4().hex` + `worker_notifier.deliver(root / ".codist" / "runs" / rid, ...)` + `supervisor_loop.write_inflight_meta(..., inbox_dir=f".codist/runs/{rid}/inbox")` 验证补记与二次重启幂等。
   - **请按督导裁定 R2 契约范围判**：若要改动白名单外的 `worker.py`/`dispatch.py` 属于 T03 写集外/下游 T05 接线范围，请归类为 `advisory`（而非 T03 的 P1 阻断）；若 T03 写集内的关联读取/校验本身有缺陷，则按 `contract` 严判。
3. **`R1-3`（禁止跨派发借用信封与自证 `run_id`）**：
   - `SupervisorReconcile.plan` 仅按当前 `orphan.dispatch_id` 查 `envelopes`（不再用 `run_id` 回退查字典），并以孤儿独立派生的 `expected_ids = candidate_run_ids(orphan.dispatch_id, meta)` 校验 `snap.run_id` 与信封正文 `run_id`。
   - `test_corrupt_envelope_rejected` 新增交叉标识用例（`D-0001` 期待 `run_id="D-0002"` 缺信封、`D-0002` 有 `run_id="c"` 完整信封）及错挂快照测试。
4. **`R1-4`（默认只读工作树差异覆盖暂存/未暂存/未跟踪与二进制，区分失败与干净）**：
   - `supervisor_loop._default_worktree_diff` 使用只读 `_git_ro`：`HEAD` 存在用 `git diff --binary HEAD`，未诞生 `HEAD` 用 `--cached` + 工作树 `diff --binary`，加 `git ls-files --others --exclude-standard -z`（排除 `run`/`ledger`/`.codist`）逐文件 `git diff --no-index --binary -- <devnull> <rel>`；Git 失败或超时显式抛 `E_INTERNAL`，不再静默返回空字节跳过封存。
   - `test_orphan_dead_process_reconciled_without_ended_or_backoff` 使用真实临时 `git init` 仓库（含未跟踪文本文件与二进制文件、走默认 `_default_worktree_diff`）验证补丁内容与原文件无损保留，并覆盖 Git 采集失败时不写 `dispatch.reconciled`。
5. **`R1-5`（无损恢复 `dispatch.ended.at` 与耗时语义）**：
   - `SupervisorReconcile.plan` 对 `record_ended` 产出 `event_at = (started_dt + timedelta(seconds=duration_s)).isoformat(timespec="milliseconds")`（若溢出或晚于 `reconcile_at` 则 fail-closed 报 `E_TYPE_MISMATCH`）；`supervisor_loop` 落账使用 `a.event_at`，`ops.jsonl` 审计日志仍记重启观测时刻 `start_at`。
   - `test_orphan_with_envelope` 模拟延迟 10 分钟重启并通过真实 `worker_runtime.round_budget(started, ended, worker_type="code")` 验证 `duration_s == 12.5` 且 `timed_out is False`。
6. **`R1-6`（规范 UTF-8 编码与 payload 上限预检，防孤立代理码位破坏整批原子性）**：
   - `supervisor_reconcile._check_canonical_payload` 在 `parse_done_envelope`、`ended_payload_from_envelope` 与 `reconciled_payload` 中预检 `canonical_bytes` 与 `MAX_PAYLOAD_BYTES`，孤立代理码位（`\ud800`）在 `plan()` 阶段即报 `E_TYPE_MISMATCH`。
   - `test_corrupt_envelope_rejected` 新增第 1 笔合法 + 第 2 笔含 `"\ud800"` 用例，断言 `current.jsonl` 与 `HEAD.json` 前后逐字节不变。
7. **`R1-7`（域层纯数据判定，移除 `is_pid_alive` 回调）**：
   - `SupervisorReconcile.plan` 已移除 `is_pid_alive` 参数，改由 `supervisor_loop` 在持锁状态下执行探测后以纯数据 `process_states` 传入。
   - `test_domain_purity_lifecycle_guards_and_lock_before_reconcile` 断言 `inspect.signature(SupervisorReconcile.plan)` 不含 `is_pid_alive`。

## 审查对象与最新收据

- 文件行数（终态）：`supervisor_reconcile.py` 366 行、`supervisor_loop.py` 398 行、`ledger_core.py` 976 行、`ledger_shapes.py` 439 行、`tests/test_supervisor_loop.py` 1057 行。
- 收据：`dispatch/DRW-0025/T03/run/gates.log`（`01` 为真红，`02b..10b` 为本轮修复后完整重跑收据，全部 `exit=0`）。

## 硬判据与输出格式（同 r1，按督导裁定 R2 严格区分 contract / advisory）

直接输出一个合法的 UTF-8 JSON 对象（不要用 Markdown 代码围栏包裹）：

```json
{
  "verdict": "pass" | "fail",
  "findings": [
    {
      "id": "R2-1",
      "severity": "P0" | "P1" | "P2" | "P3",
      "scope": "contract" | "advisory",
      "contract_ref": "DRW-0025/T03 ... 或 AC-198/cX",
      "locus": "path:line",
      "message": "具体问题与可核证据",
      "fix": "最小修复方案"
    }
  ],
  "summary": "简明结论（逐条确认 R1-1..R1-7 处置、文件行数、收据哈希核对与 P0/P1/P2/P3 计数）"
}
```
