STATUS: blocked

# DRW-0030/T03 施工阻断报告：`propose(repair)`（Dispatch `D-1a28bfa3351b46f59b5d2355d80d5c41` / Run `08ed79ca02154110a86cf96c8bf52a50`）

## 1. 结论（先说处置）

- **提案类型**：`propose(repair)`（已写 `run/workers/08ed79ca02154110a86cf96c8bf52a50/terminal.json`，`terminal_state = "propose_pending"`）。
- **本轮改动**：**零改动**任何源码、测试、基线或禁写文件；未改账本、未改图纸、未发评审。
- **核心阻塞**：操作员在账本 seq 626 插队直接激活 `DRW-0030/T03` 并顺延 `T01`/`T02`，但当前图纸契约（`DRW-0030` rev2）与工作树状态存在 **3 处硬阻断**，worker 不能擅自跳过契约硬约束或越界代写未声明模块。

---

## 2. 阻塞明细（卡在哪个对象的哪条规则）

| # | 对象 | 卡住的规则 | 现场可复核事实 |
|---|---|---|---|
| 1 | `DRW-0030/T03` ↔ `DRW-0030/T01` | `prerequisite: ["task_accepted(T01)"]`、`depends_on: ["T01", "DRW-0025/T05"]`、`D-01/D-02/EP-05 consumes: supervisor_lease#LeaseStore, supervisor#SupervisorLeaseGuard`、`steps[1]/[2]` 租约校验、`declarations.created` 写集边界 | `T01` 未执行/未受理；`src/codist/supervisor_lease.py` **不存在**；`src/codist/supervisor.py` 内无 `SupervisorLeaseGuard`。worker 既不能违反 `steps[1]/[2]` 与 `components[supervisor].rejects` 跳过租约校验，也不能越界新建未在 `T03.declarations.created` 声明的 `src/codist/supervisor_lease.py` 或私造 `T01` 符号。 |
| 2 | 当前工作树（`src/codist/supervisor.py`、`docs/capability-baseline.json` 等 44 文件） | 任务写集隔离、`code_bundle` 未声明文件检查、`supervisor.py ≤ 400 行` | `git diff --stat` 显示工作树仍留有未受理/未提交的 `DRW-0028/T01` 改动（含 `src/codist/supervisor.py` 已 395/400 行、`docs/capability-baseline.json`、`src/codist/supervisor_preview.py` 等 44 个文件；seq 625 评审结论为 `fail` / 4 条 P2）。在脏工作树上直接改 `supervisor.py` 与 `capability-baseline.json` 会把 `DRW-0028/T01` 的未声明改动混入 `T03` 的 `task.diff` 与受审束。 |
| 3 | `drawings/DRW-0030.md`（rev2） | `codist.next --preflight` 上游 pin 一致性检查（`upstream_pin`） | `DRW-0030` rev2 钉定 `ARCH-0001 rev 42`（`5c93037d…`），而账本已注册最新架构为 `ARCH-0001 rev 46`（`a49d52ac…`）；实测 `py -X utf8 -m codist.next --preflight --json` 报 `pins: {"prd": false, "arch": false, "milestones": true}` 与两条 `upstream_pin` 阻断。 |

---

## 3. 可执行的下一步（请督导/操作员裁定二选一）

1. **方案 A（推荐，保契约闭环且顺应插队意图）**：
   - 先收口或暂存隔离 `DRW-0028/T01` 的工作树脏改动，恢复干净工作树；
   - 将 `DRW-0030` 升版至 `rev3`（`drawing amend` + 搬正本 + 补图级与任务级激活）：
     - 更新 `architecture.arch` pin 对齐现行 `ARCH-0001 rev 46`；
     - 明确插队解耦口径：**二选一**——
       - **A1**：先执行 `DRW-0030/T01`（落 `supervisor_lease` 与 `SupervisorLeaseGuard`），再推进 `T03`；或
       - **A2**：在 `DRW-0030` rev3 中正式解除 `T03` 对 `T01` 的前置依赖（去掉 `prerequisite` / `depends_on` / `consumes` / `steps[1]/[2]` 中的 `supervisor_lease` 与 `SupervisorLeaseGuard` 硬依赖，改留可注入的租约守卫协议或后置到 `T01`/`T04` 接线），使 `T03` 可在无 `T01` 状态下独立通过 `AC-207/c1,c2,c4` 与 `@2` 代码评审。
2. **方案 B（仅解耦但不升图，不推荐）**：
   - 仅靠 `task_guidance.md` 无法消除 `next --preflight` 的 `upstream_pin`（`ARCH rev42 vs rev46`）与工作树中 44 个未提交文件冲突，仍需先清理工作树并升版 `DRW-0030` 对齐 `ARCH rev46`。
