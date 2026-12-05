# DRW-0025/T06 只读代码复审（R4）

你是独立只读评审者（`-s read-only`），严禁修改文件、严禁跑测试套件或全量命令，只读源码、图纸、PRD、裁定、测试与证据文件。

## 评审范围与对照权威

1. 施工合同：`drawings/DRW-0025.md` 的 **T06**（6 步、W-07、EP-07、`done_when`、`must_not`、`declarations`）与 `prd/PRD-0001.md` 的 `REQ-176` / `AC-202`（c1/c2/c3/c4）。
2. 督导裁定 R1：`dispatch/DRW-0025/T06/ruling-1.md`（新增授权 `src/codist/supervisor_wake.py` ≤400 行；**明确不授权** `src/codist/channel_adapter.py`）。
3. 上轮复审清单：`dispatch/DRW-0025/T06/codex-r3.md`（原 `P0=0, P1=5, P2=2, P3=0`，共 7 项待逐条核验清零）。
4. 本次改动文件（仅限白名单 4 个文件；`src/codist/channel_adapter.py` 未改动）：
   - `src/codist/supervisor_budget.py`（396 行，domain 层，≤400 行，类成员 ≤24）
   - `src/codist/supervisor_wake.py`（398 行，service 层，≤400 行，类成员 ≤24）
   - `src/codist/supervisor.py`（395 行，cli 层，≤400 行，类成员 ≤24）
   - `tests/test_supervisor_budget.py`（48 项定向全绿；补齐 R3 全部 7 项回归断言）
5. 最新证据文件：`dispatch/DRW-0025/T06/run/01-C-01-red.out`、`34-C-02-r5.out`..`42-arch-check-r5.out` 与 `dispatch/DRW-0025/T06/run/gates.log`。

## 逐条核查 R3 的 7 项 Findings

1. **R3 P1-1（带旧包重启真实 CLI 清理待清包）**：`src/codist/supervisor.py` 中 `_QueueRuntime.__init__` 初始化 `self.active = None`，`on_tick` 先执行 `wake.budget.flush_pending_clear(now=at); runtime.facts()` 再判断 `WAKE_PATH.is_file()`；补真实 `supervisor.main(["run", ...])` 重启清包回归。
2. **R3 P1-2（按 `dispatch_id` 幂等补账、恰好计数一次）**：`DutyBreakerState` 新增 `last_dispatch_id` 持久化字段，`start_run` 以 `dispatch_id` 幂等去重（已记过不重复递增 `dispatches`）；`supervisor_wake.py` 在 `_tick`（账本在途孤儿）与 `_check_budget`（启动后 `start_run` 失败或状态缺失）均从已提交的 `dispatch.requested`/`dispatch.started` 幂等补账；补 `start_run` 瞬时失败后仅计数一次回归。
3. **R3 P1-3（本地绑定 `wait_reclaimed` 契约严格化）**：`src/codist/supervisor.py` 的 `_reclaim_bound_control` 要求 `wait_reclaimed()` 显式返回真值并捕获 `TimeoutError`，非真值/超时均返回 `False` 回落常驻端确认，绝不假报 `killed`；补 `False`/`None`/`TimeoutError` 三种回归。
4. **R3 P1-4（非 DSH 执行器 `exec_timeout` 严格大于域内最大合法 c3 截止时间）**：按 R1 裁定未改 `channel_adapter.py`（该文件将 `timeout_s=None` 视为 `MAX_WALL_S=1800` 且拒绝非正整数，见 `src/codist/channel_adapter.py:166-167`）。`supervisor_budget` 域上限保证 `effective_budget_s = base_budget_s + extra_seconds <= MAX_BUDGET_SECONDS`、`timeout_s <= MAX_BUDGET_SECONDS`、`grace_s <= MAX_BUDGET_SECONDS`，因此任意合法配置下 c3 回收上限 `max(effective_budget_s, timeout_s) + grace_s <= 2 * MAX_BUDGET_SECONDS`。`supervisor_wake.start_dispatch` 对非 DSH 传 `exec_timeout = 2 * MAX_BUDGET_SECONDS + 86400`（63,158,400s，严格大于任意合法最大水位 + 最大宽限），并有回归断言；若你仍判定必须修改 `channel_adapter.py`/`process_tree.py` 支持无截止（`None`）才满足 AC-202 c3，请在 finding 中明确指出。
5. **R3 P1-5（DSH 回收替换同轮 `soft_budget` 包为 `remote_unconfirmed`）**：`_remote_pause` 接收 `dispatch_id` 并在存在本轮 `soft_budget` 包时传 `replace_wake=(dispatch_id, wake_id)`，替换旧软预算包为 `remote_unconfirmed` 且不标 `killed`；补 DSH 回收替换回归。
6. **R3 P2-1（`wake_pending` 重试等包重放不改写已发原包）**：`_publish_wake_pinned` 在磁盘已有同 `(dispatch_id, wake_id)` 的 `soft_budget` 包时校验核心字段（`run_id`/`target`/`worker_type`/`actions`）一致后原样返回 `existing`（不覆写原字节/时间/尾部），核心字段冲突则抛 `conflict`；补原字节不变与冲突拒绝回归。
7. **R3 P2-2（POSIX 清包原子 rename + inode 复检防误删）**：所有合法写/清包共用 `budget.lock`；POSIX `_unlink_if_matches` 在锁内读取校验后先 `os.rename` 到同目录私有 `.del` 临时名，再核对 `(st_dev, st_ino)` 匹配才 `unlink`，若遇外部无锁替换则 `os.link` 还原并清理 `.del`，不误删新包。

## 输出格式

请按以下格式输出（简洁、给精确 `file:line`）：
- 结论：`PASS` / `FAIL`
- 计数：`P0=N, P1=N, P2=N, P3=N`
- 逐条 Findings（如有）：严重度、位置（`file:line`）、问题、修复建议。
