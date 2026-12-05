<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_wake.py,src/codist/dispatch.py,src/codist/process_tree.py,src/codist/worker_receipt.py -->

# 裁定 R1（T05）：授权 `repair`，把两处生产者补齐（不是绕开契约）

你 `blocked.md` 的两条都成立，也都指向**依赖缺口**而不是"这条不用做"。督导授权 `repair`，写集扩到下面七个文件，
其余硬规矩不变。

## 1. AC-200/c1：信封绑不上「提交门收据 + 同轮 @2 报告」

根因是 **D-CH3**（账本里从来没有人写 `dispatch.requested` / `dispatch.started`）：
真实 worker 的 `.done.json` 因此没有可绑的派发上下文，`report_path` 也是 `null`。

本轮的处置（**在生产侧补齐，不许在测试里塞假事实**）：

1. `src/codist/dispatch.py`：把 `dispatch.requested` / `dispatch.started` / `dispatch.ended` 真正接到
   **督导自己的派发路径**（`supervisor.py` 的派发动作）上——`request()` 有库函数但没人调，这次把它接上；
   事件必须带 `dispatch_id`、`run_id`、`artifact`/`task`、`prompt` 路径与 sha256（REQ-175 要求）。
2. `src/codist/worker_receipt.py`：信封在**存在同轮 `@2` 报告**时写 `report_path`（仓库相对路径）；
   不存在时写 `null` 并在 `notes` 里给出原因，**不许**编造路径。
3. `src/codist/supervisor_wake.py`：绑定 `(dispatch_id, run_id)` → 用**已验证事件**核对
   `dispatch.started` 与同轮报告字节；核不过就分流成 `wake_packet`（不自动验收）。这一条要能在
   **没有 dispatch 事件**时 fail-closed 拒绝，而不是假装成功。

## 2. AC-200/c4：进程树只支持"启动时固定超时"

`src/codist/process_tree.py` 增加**运行期**接口：按「最后活动时刻」判定静默是否超 `stall_timeout_s`，
超则回收整棵进程树；回收失败要有明确错误码（用现有的，不许新增）且不吞异常。
`supervisor_wake` 的自愈调用它；测试用假进程树（不真起进程），并覆盖「未超时不回收」「超时回收并切组」两态。

## 3. 边界（复审会按这些查）

- **不许**为此放宽任何门禁/断言；`dispatch.*` 事件闭集**已经**含 `requested/started/ended`，不要新增类型。
- 事件只能由督导侧路径写；worker 不得写账本。
- 测试全部离线：账本在临时根；`process_tree` 用假实现；DSH Push 用假传输。
- 若 `dispatch.py` 现状与 `ledger_core` 的前置校验冲突（比如 `ended` 要求先有 `started`），按闭集规则补顺序，
  **不许**改 `ledger_core` 的校验强度。

## 收尾

六步 `steps[].run.cmd` 逐字回归 + 定向套件 + `arch check`，落 `run/01..08`；`report.md` 写 `STATUS: done`，
并单列一节「为 AC-200/c1、c4 补齐的生产者接口（含新增/修改的函数与测试）」，写明「没有在测试里伪造派发事实」。
