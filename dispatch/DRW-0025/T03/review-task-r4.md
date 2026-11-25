# DRW-0025 / T03 独立只读复审（r4）

你是独立只读评审者（read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死/抢锁）**，只通过只读查看源码、图纸、PRD 与已落盘收据完成复审。

## r3 Findings（5 条 contract + 2 条 advisory）的逐条处置核验

请对照 `dispatch/DRW-0025/T03/codex-r3.json` 逐条复核以下修复：

1. **`R3-1`（P1，信封复查后重取注入时钟作为 `plan` 时间上界）**：
   - `supervisor_loop._reconcile_startup` 改为接收 `now_fn` 并在完成全部孤儿扫描与死进程复查之后调用 `obs_at = now_fn()`，以 `obs_at.isoformat()` 传给 `SupervisorReconcile().plan(..., reconcile_at=obs_at.isoformat())`（保留真正的未来时间拒绝判据，同时不再因探测期间时钟前进而误拒新到信封）。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_with_envelope` 中 `D-RACE` 将初始时钟设为 `10:21:03`（早于 `ended_at=10:21:05`），在 `publish_then_die` 探测回调中推进 `fake4.sleep(3.0)` 至 `10:21:06` 并注入失败 `diff_provider`，断言仅补 1 条 `dispatch.ended`（`at == "2026-11-25T10:21:05+08:00"`）、0 条 `dispatch.reconciled` 且 `diff_provider` 未被调用。
2. **`R3-2`（P1，IO 句柄级文件身份 `file_id` 物理去重 + 取消无条件 casefold）**：
   - `supervisor_loop._read_safe_bytes` 在打开同一文件句柄读取字节的同时取 `os.fstat(fh.fileno())` 得到 `(st_dev, st_ino)`，经 `EnvelopeSnapshot.file_id` 作为纯数据传给 `plan()`。
   - `supervisor_reconcile.SupervisorReconcile.plan` 按 `("path", snap.path.replace("\\", "/"))`（精确大小写）与 `("fid", snap.file_id)` 双键去重；不同路径指向同一物理文件（硬链接或 Windows 大小写别名）因 `fid` 相同而整批拒收，两个不同文件仅目录大小写不同（不同 `fid`、不同精确路径）不误拒。
   - `tests/test_supervisor_loop.py` 的 `test_corrupt_envelope_rejected` 新增：① 跨目录 `os.link` 硬链接 `run/inbox_a/dup-link.done.json` 与 `run/inbox_b/dup-link.done.json` 走完整 `SupervisorLoop.run(max_ticks=1)` 整批 `E_TYPE_MISMATCH` 拒收且账本与 `HEAD.json` 字节不变；② 纯域 `plan()` 仅目录大小写不同的两份独立文件（`file_id=(1, 101)` vs `(1, 102)`）不误拒，返回 2 条 `record_ended`。
3. **`R3-3`（P1，跨冷启动从已验证账本历史恢复既往信封归属）**：
   - `supervisor_reconcile.ended_payload_from_envelope` 在 `excerpt` 中追加 `envelope_file_id`（当 `file_id` 非空时），同时保留原有 `envelope_path`、`envelope_sha256`、`run_id`。
   - `supervisor_reconcile._prior_envelope_claims` 从已验证 `dispatch.ended` 历史中恢复既有 `("path", ...)` 与 `("fid", ...)` 归属并注入 `plan()` 的 `claimed` 初始表；若后续冷启动另一派发企图认领已被既有 `dispatch.ended` 占用的信封，整批以 `E_TYPE_MISMATCH` 拒收。
   - `tests/test_supervisor_loop.py` 的 `test_corrupt_envelope_rejected` 新增跨两次冷启动用例：第一次 `D-0001` 用 `shared-run` 结清（`D-0002` 保持在途），第二次 `D-0002` 指向同一 `shared-run` 断言 `E_TYPE_MISMATCH` 拒收且 `current.jsonl` 与 `HEAD.json` 字节不变。
4. **`R3-4`（P1，严格区分“确实不在任何 Git 仓库中”与“损坏的 `.git`/gitdir”）**：
   - `supervisor_loop._default_worktree_diff` 仅当 `git rev-parse --is-inside-work-tree` 退出码 128、stderr 含 `not a git repository (or any `、未设置 `GIT_DIR` 且 `root.resolve()` 及全部祖先目录均不存在 `.git` 项（`os.path.lexists`）时才返回 `b""`；断链 `.git` 文件或损坏 gitdir 显式报 `E_INTERNAL`。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_dead_process_reconciled_without_ended_or_backoff` 新增断链 `.git` 文件（`gitdir: /nonexistent/codist-missing-gitdir`）用例，断言 `E_INTERNAL` 且 `current.jsonl` 字节不变（不写 `dispatch.reconciled`）。
5. **`R3-5`（P2，跨平台 PID 表示范围预检与 `OverflowError` 兜底）**：
   - `supervisor_loop._default_is_pid_alive` 在 Windows 校验 `1 <= pid <= 0xFFFFFFFF`、POSIX 校验 `1 <= pid <= 0x7FFFFFFF` 并捕获 `(OSError, OverflowError)`，超范围一律返回 `"unknown"`；`_probe_pid` 同步捕获 `(OSError, OverflowError)`。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_alive_process_not_settled_or_redispatched` 新增直接断言 `_default_is_pid_alive((1 << 32) + 999999) == "unknown"`、`_default_is_pid_alive(1 << 64) == "unknown"`，并在独立临时根 `big_pid_root` 用默认探测器（`is_pid_alive=None`）跑 `D-BIGPID`（`pid=(1 << 32) + 999999`）断言保持在途、不调用 `diff_provider`、账本字节不变。
6. **`R3-6`（P3 advisory，一并顺手闭环）**：
   - `supervisor_reconcile.validate_safe_token` 显式增加 `or value.endswith(".")`，并在 `test_corrupt_envelope_rejected` 新增直接调用 `validate_safe_token("trailing.", "/run_id")` 的 `E_TYPE_MISMATCH` 负例。
7. **`R3-7`（P3 advisory，维持 T05 交接）**：`worker.py` / `dispatch.py` 不在 T03 授权写集内，由下游 T05 接入 `write_inflight_meta`。

## 审查对象与最新收据

- 五文件终态行数：`src/codist/supervisor_reconcile.py` 381 行（≤400）、`src/codist/supervisor_loop.py` 399 行（≤400）、`src/codist/ledger_core.py` 976 行（≤978 基线）、`src/codist/ledger_shapes.py` 439 行（≤443 基线）、`tests/test_supervisor_loop.py` 1291 行。
- 收据：`dispatch/DRW-0025/T03/run/gates.log`（共 37 条：`01` 为真红，`02d..10d` 为本轮修复后完整重跑收据，全部 `exit=0`，其中 `09d` 15/15 OK、`10d` `arch check` 0 errors）。

## 硬判据与输出格式（按督导裁定 R2 严格区分 contract / advisory）

每条 finding 必须引用 `DRW-0025/T03` 的 `expect`/`must_not` 或 PRD `AC-198` 具体子条款；引用不上或超出 T03 授权写集（`supervisor_reconcile.py`、`supervisor_loop.py`、`test_supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`）的只能标 `advisory`（不进 `verdict` 的 P0/P1/P2）。

直接输出一个合法的 UTF-8 JSON 对象（不要用 Markdown 代码围栏包裹）：

```json
{
  "verdict": "pass" | "fail",
  "findings": [
    {
      "id": "R4-1",
      "severity": "P0" | "P1" | "P2" | "P3",
      "scope": "contract" | "advisory",
      "contract_ref": "DRW-0025/T03 ... 或 AC-198/cX",
      "locus": "path:line",
      "message": "具体问题与可核证据",
      "fix": "最小修复方案"
    }
  ],
  "summary": "简明结论（逐条确认 R3-1..R3-6 处置、文件行数、收据哈希核对与 P0/P1/P2/P3 计数）"
}
```
