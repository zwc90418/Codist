<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_wake.py,src/codist/dispatch.py,src/codist/process_tree.py,src/codist/worker_receipt.py,src/codist/worker.py,src/codist/worker_notifier.py,src/codist/supervisor_reconcile.py -->

# 裁定 R2（T05）：`run_id` 不进账本事件；扩权到信封发布端；c4 必须做完

你对账本行为的观察正确，但结论要改一处：**`run_id` 根本不是这三个事件的合法 payload 字段**，
所以"给它找个位置"是错问题。以下按事实定死。

## 1. `dispatch.requested/started/ended` 的合法字段（以 `ledger_shapes.py` 为准，别猜）

- `dispatch.requested` 必填：`dispatch_id, kind, target, runner(dict), timeout_s, prompt(dict), fingerprint(str)`；
- `dispatch.started` 必填：`dispatch_id, prompt_sha256`，可选 `group_id / config_digest / runner(dict)`；
- `dispatch.ended` 必填：`dispatch_id, outcome, exit_code, error_class, excerpt(dict), tier, blocked_code`，可选 `review / receipt / task_id`。

**`run_id` 不许作为顶层或 payload 字段出现**（会 `E_FIELD_OUT_OF_RANGE`）。绑定关系这样落：

- 账本侧只认 **`dispatch_id`**；
- `dispatch_id → run_id` 的映射写进 **`dispatch.requested.runner` 这个 dict**
  （例如 `runner = {"kind": …, "run_id": …, "group_id": …}`，键名自定但要在 `report.md` 写明），
  `dispatch.started.runner` 可再证一次；
- **不许**改 `ledger_shapes` / `ledger_core` 的必填集与校验强度。

## 2. 扩权（本轮写集增加三个文件）

`src/codist/worker.py`、`src/codist/worker_notifier.py`、`src/codist/supervisor_reconcile.py`。
要做的事：

- **信封发布端**（`worker_notifier.py` / `worker.py`）：`ready_to_accept` 时 `report_path` 不再写死 `null`——
  有同轮 `@2` 报告就写**仓库相对路径**，没有就写 `null` 并在 `notes` 里给原因（不许编造）。
  同时把 `dispatch_id` 与 `run_id` 都写进信封（信封本身就是 worker_run 合同，不受上面事件字段限制）。
- **派发端**（`dispatch.py` + `supervisor.py`）：真正写 `dispatch.requested` / `dispatch.started`，
  `runner` 里带 `run_id`；`dispatch.ended` 由收尾路径写。
- **对账端**（`supervisor_reconcile.py`）：只按 `dispatch_id` 关联，别依赖不存在的 `run_id` 字段。

## 3. c4 还没做，本轮必须做完

`process_tree.py` 的运行期「按静默判定回收整棵进程树」接口 + `supervisor_wake` 的自愈调用 + 两态测试
（未超时不回收 / 超时回收并按组优先级切下一组），这是 AC-200/c4 的唯一证据，**不许**用启动时固定超时顶替。

## 4. 验收与报告

- 六步 `steps[].run.cmd` 必须**先红后绿**：`C-01` 在没有 `supervisor_wake` 时要真失败（不是 `ImportError`），
  你上一轮"因测试模块缺失而退出"不算红测——先把测试写出来跑出 `AssertionError`，再实现。
- `run/01..09` + `07-targeted.out` + `08-arch-check.out`；`report.md` 写 `STATUS: done`，
  单列一节「生产者接口（文件名/函数/为什么必须改）」，并写清 `runner.run_id` 的键名。
- 不碰 `codes.py` / `DRAWING-CODES.md`（重复码的清理另有单独修补单）；不新增错误码。
