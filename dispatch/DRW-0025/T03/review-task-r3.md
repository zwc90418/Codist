# DRW-0025 / T03 独立只读复审（r3）

你是独立只读评审者（read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死/抢锁）**，只通过只读查看源码、图纸、PRD 与已落盘收据完成复审。

## r2 Findings（8 条 contract + 1 条 advisory）的逐条处置核验

请对照 `dispatch/DRW-0025/T03/codex-r2.json` 逐条复核以下修复：

1. **`R2-1`（默认 PID 探测器与调用端三态化，OS 查询异常退化为 `unknown` 而非 `dead`）**：
   - `supervisor_loop._default_is_pid_alive` 在 Windows 上改为返回三态 `"alive"|"dead"|"unknown"`：`OpenProcess` 失败仅当 `err == 87`（`ERROR_INVALID_PARAMETER`）返回 `"dead"`、`err == 5`（`ERROR_ACCESS_DENIED`）返回 `"alive"`，其余错误返回 `"unknown"`；`GetExitCodeProcess` 返回 0 时同样返回 `"unknown"`。POSIX 上 `ProcessLookupError` → `"dead"`、`PermissionError` → `"alive"`、其他 `OSError` → `"unknown"`。
   - `supervisor_loop._probe_pid` 捕获探测器抛出的 `OSError` 退化为 `"unknown"`，再经 `supervisor_reconcile.normalize_process_state` 严格校验闭集。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_alive_process_not_settled_or_redispatched` 新增 `D-0006`（注入抛出 `OSError` 的探测器 → `process_unknown`、不采集 diff、账本不变）及直接单测 `_default_is_pid_alive`（invalid PID、OS 错误码 8、`GetExitCodeProcess` 返回 0 / POSIX `EINVAL` 均返回 `"unknown"`）。
2. **`R2-2`（探测进程消亡后复查信封，消除退出竞态误判）**：
   - `supervisor_loop._reconcile_startup` 抽离 `_find_envelope`，在 `state == "dead"` 后再次调用 `_find_envelope`；若此时信封已到达，归入 `envelopes[did]` 走无损补记 `dispatch.ended` 而非误写 `dispatch.reconciled`。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_dead_process_reconciled_without_ended_or_backoff` 新增 `D-RACE` 用例：首次查收件箱为空，探测器返回 `"dead"` 前落盘 `race-run.done.json`，断言仅补记 1 条 `dispatch.ended`、0 条 `dispatch.reconciled` 且不触发 diff 封存。
3. **`R2-3`（禁止多个孤儿共享同一物理信封文件）**：
   - `supervisor_reconcile.SupervisorReconcile.plan` 增加 `claimed_envelopes`（按规范化小写相对路径 `snap.path.replace("\\", "/").casefold()` 去重），若两笔孤儿指向同一物理信封，在 `plan()` 阶段即以 `E_TYPE_MISMATCH` fail-closed 整批拒收。
   - `tests/test_supervisor_loop.py` 的 `test_corrupt_envelope_rejected` 新增 `D-0001` 与 `D-0002` 同指 `shared-run` 的整批原子拒收用例，断言 `current.jsonl` 与 `HEAD.json` 逐字节不变。
4. **`R2-4`（Windows 驱动器前缀、保留设备名、尾随点/空格与根外解析防御）**：
   - `supervisor_reconcile.validate_rel_posix_dir` 与 `validate_safe_token` 逐段拒绝 `:`、Windows 保留名（`CON`/`PRN`/`AUX`/`NUL`/`COM1..9`/`LPT1..9` 及其带后缀变体）、尾随空格或句点，并用 `PurePosixPath`/`PureWindowsPath` 校验 `not is_absolute() and not drive and not root`。
   - `supervisor_loop._read_safe_bytes` 每一步增检 `cur.resolve().is_relative_to(base)` 纵深防御。
   - `tests/test_supervisor_loop.py` 的 `test_corrupt_envelope_rejected` 新增 `"run/C:/escape"`、`f"run/{self.home.as_posix()}"`、`"run/D:rel"`、`"run/CON/inbox"`、`"run/dot./inbox"` 负例，并确认根外 `self.home/outside.done.json` 不被读取且账本零写入。
5. **`R2-5`（Git 仓库/worktree 探测改用只读 `git rev-parse --is-inside-work-tree`，支持子目录与 `.git` 文件）**：
   - `supervisor_loop._default_worktree_diff` 移除 `(root / ".git").exists()` 判断，改用 `_git_ro(root, ["rev-parse", "--is-inside-work-tree"], ok_codes=(0, 128))`：仅当退出码 128 且 stderr 含 `not a git repository` 视为非 Git 根目录返回 `b""`，其他非 0 或非 `true` 显式抛 `E_INTERNAL`。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_dead_process_reconciled_without_ended_or_backoff` 新增父仓库内子目录 `subproj/`（目录自身无 `.git`）的未跟踪文件对账封存验证。
6. **`R2-6`（工作树补丁分别保存暂存区、工作区、未跟踪三段，防止相互抵消丢失变更）**：
   - `supervisor_reconcile.assemble_worktree_patch(staged, unstaged, untracked)` 以显式 `# codist-reconcile-section: staged|unstaged|untracked` 分节拼装非空段落；
   - `supervisor_loop._default_worktree_diff` 分别采集 `git diff --binary --cached [HEAD] -- .`、`git diff --binary -- .` 与 `untracked_diff` 后调用 `assemble_worktree_patch`。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_dead_process_reconciled_without_ended_or_backoff` 新增 `HEAD=VERSION_A` / staged=`VERSION_B` / worktree=`VERSION_A` 抵消场景，断言 `D-CANCEL.patch` 同时保留 `# codist-reconcile-section: staged`（`+VERSION_B`）与 `# codist-reconcile-section: unstaged`（`-VERSION_B`）。
7. **`R2-7`（微秒级 `ended_at` 精度与时钟回拨比较对齐，防 `round_budget` 精度漂移或误拒）**：
   - `supervisor_reconcile.SupervisorReconcile.plan` 与 `supervisor_loop._reconcile_startup` 统一保留完整 `datetime.isoformat()` 精度（不再截断到毫秒），`ended_dt = started_dt + timedelta(seconds=duration_s)` 直接按 `ended_dt > at_dt` 精确比较，避免 `120.0005` 秒被截断成 `120.000` 导致 `worker_runtime.round_budget` 漏判超时或亚毫秒合法信封被误拒。
   - `tests/test_supervisor_loop.py` 的 `test_orphan_with_envelope` 新增 `duration_s=120.0005` 验证 `ended["at"] == "2026-11-25T10:15:01.000500+08:00"` 且 `worker_runtime.round_budget` 返回 `(120.0005, True)`。
8. **`R2-8`（超大整数 `duration_s` 转 `float` 的 `OverflowError` 捕获为 `E_TYPE_MISMATCH`）**：
   - `supervisor_reconcile.parse_done_envelope` 用 `try: duration_f = float(duration_s) except OverflowError:` 转译为 `ReconcileError("E_TYPE_MISMATCH", ...)`。
   - `tests/test_supervisor_loop.py` 的 `test_corrupt_envelope_rejected` 新增 310 位整数 `duration_s` 坏信封用例，断言整批以 `E_TYPE_MISMATCH` 拒收且 `current.jsonl` / `HEAD.json` 逐字节不变。
9. **`R2-9`（advisory，非 T03 写集）**：`worker.py` / `dispatch.py` 派发端接入 `write_inflight_meta` 属下游 T05 写集范围，保持 `advisory` 交接。

## 审查对象与最新收据

- 文件行数（终态）：`src/codist/supervisor_reconcile.py` 393 行（≤400）、`src/codist/supervisor_loop.py` 399 行（≤400）、`src/codist/ledger_core.py` 976 行（≤978 基线）、`src/codist/ledger_shapes.py` 439 行（≤443 基线）、`tests/test_supervisor_loop.py` 1180 行。
- 收据：`dispatch/DRW-0025/T03/run/gates.log`（`01` 为真红，`02c..10c` 为本轮修复后完整重跑收据，全部 `exit=0`，其中 `09c` 15/15 OK、`10c` `arch check` 0 errors；另有 5 个账本/能力表回归套件 67/67 OK）。

## 硬判据与输出格式（按督导裁定 R2 严格区分 contract / advisory）

每条 finding 必须引用 `DRW-0025/T03` 的 `expect`/`must_not` 或 PRD `AC-198` 具体子条款；引用不上或超出 T03 授权写集（`supervisor_reconcile.py`、`supervisor_loop.py`、`test_supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`）的只能标 `advisory`（不进 `verdict` 的 P0/P1/P2）。

直接输出一个合法的 UTF-8 JSON 对象（不要用 Markdown 代码围栏包裹）：

```json
{
  "verdict": "pass" | "fail",
  "findings": [
    {
      "id": "R3-1",
      "severity": "P0" | "P1" | "P2" | "P3",
      "scope": "contract" | "advisory",
      "contract_ref": "DRW-0025/T03 ... 或 AC-198/cX",
      "locus": "path:line",
      "message": "具体问题与可核证据",
      "fix": "最小修复方案"
    }
  ],
  "summary": "简明结论（逐条确认 R2-1..R2-8 处置、文件行数、收据哈希核对与 P0/P1/P2/P3 计数）"
}
```
