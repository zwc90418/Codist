# M9A-DRAW：出 M9a 图纸草稿 `drawings/DRW-0025.md`（6 个任务，未注册）

你是本仓施工 worker。这一轮**只写一份图纸草稿**（不注册、不跑 `--stage full`、不干跑、不 Git），
把它写成能过 `codist.drawing check --stage list` 前的自检状态（干跑由督导随后补）。

## 事实与先例

- 里程碑 M9 = `REQ-08/11/169/170/171` + 新增 `REQ-172…REQ-181`（PRD rev39 已注册，`prd_hash=35fdee14…`）。
- ARCH 已 rev33（seq 419）：登记了 `supervisor` 组件与 12 个 **planned** 模块
  （`supervisor` CLI / `supervisor_loop` / `supervisor_reconcile` / `supervisor_queue` / `supervisor_wake` /
  `supervisor_budget` / `supervisor_brief` / `supervisor_lease` / `supervisor_handover` /
  `supervisor_preview` / `supervisor_adhoc` / `supervisor_config`）。
- **照抄结构**：`drawings/DRW-0024.md`（5 任务、`codist/drawing@5`）。机器块键：
  `schema/drawing_id/revision/title/milestone/prd/architecture/scope/entry/tasks/forbidden/confirmation`；
  每个 task 有 `task_id/title/kind/depends_on/order_reason/prerequisite/steps[]/deliverables[]/evidence[]` 之类字段
  ——**逐键照 DRW-0024 的真实形状写**，键名不许自创。
- 本仓硬约束：单文件行数受 `arch/ratchet.json` 管；新文件不登记；**注释/文档中文**；文件 UTF-8；不写机器路径。

## 图纸范围（M9a = 运行时地基 6 任务）

| 任务 | 标题 | 主要落地文件（全部 `src/codist/`） | 承接 REQ |
|---|---|---|---|
| T01 | `supervisor` CLI 骨架 + `agents.json` 的 `supervisor` 段 + 新错误码登记 | `supervisor.py`、`supervisor_config.py`、`codes.py`（或等价码表）、`docs/DRAWING-CODES.md` 对应行 | REQ-176（配置面）、REQ-172（CLI 面） |
| T02 | 单实例守护锁 + 2s tick + 心跳节流 + `ops.jsonl` 轮转 + `logs` 子命令 | `supervisor_loop.py` | REQ-172 |
| T03 | 崩溃在途对账（`dispatch.started` 无 `ended`）：有信封补 `ended`、无终态补 `supervisor_interrupted` 且不扣预算 | `supervisor_reconcile.py` | REQ-172 |
| T04 | 图纸队列 `run/supervisor/queue.json`（`codist/supervisor-queue@1`）原子读写 + 入队校验 + repair 压栈/弹回 | `supervisor_queue.py` | REQ-173 |
| T05 | 终态信箱分流 + `wake_packet.json` + `wait`(Pull) + Push(仅 DSH) + `stall_timeout_s` 自愈 | `supervisor_wake.py` | REQ-174 |
| T06 | 软预算 `task_budget_s` 介入（`kill`/`extend`）+ 值班熔断 `max_duty_dispatches`/`on_breaker` | `supervisor_budget.py` | REQ-176 |

> 余下 6 条能力（简报、preview、代决权/四禁区、阶梯熔断、租约交接、临时任务）进 **M9b（`DRW-0026`）**，
> 本轮**不要**写进这份图。

## 每个任务必须写清（照 DRW-0024 的粒度）

1. `steps[]`：ordered，每步 `n/do/intent/expect/run{id,cmd,expect_exit}` 或 `evidence`；**红探针在前、绿在同一步或后续步**，
   `cmd` 必须是可执行的真实命令（`{python} -m unittest tests.test_supervisor_xxx...` 或 `{python} -m codist.supervisor ...`）。
2. `deliverables[]`：精确文件路径 + 行为变化（新增/改动）。
3. `directory`/写集：明确允许写的文件；**禁写集**至少含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`。
4. `order_reason`：为什么这个顺序（T01 先立码表与配置，T02/T03 依赖 loop，T04/T05/T06 依赖 T01 的配置读取）。
5. 行数预算：新文件目标 ≤ 400 行（`arch/ratchet.json` 不登记新文件）；被改的既有文件（`codes.py` 等）
   必须写清"等量替换或先腾再增"。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md --json
```

- 期望：**唯一的 block 级 finding 是 `E_DRY_RUN_MISSING`**（干跑由督导补），其余最多 warn。
- 若出现别的 block（schema/键名/REQ 引用/AC 绑定/禁写集/任务图），必须修到只剩 `E_DRY_RUN_MISSING`。
- **不要**手工创建 `dispatch/DRW-0025/dry-run.md` 来消警告（那是督导签名绑定的产物）。

## 不许

`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、
`src/`、`tests/`、`.git`。不跑全量套件。不 `codex exec`。**不 `--stage full`**（那会注册）。

## 产物

`drawings/DRW-0025.md` + `dispatch/M9/DRAW-M9A/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
`report.md` 首行 `STATUS: done`（干跑缺失是预期，不写 blocked），含：任务数、每任务 REQ 绑定、
`--stage list` 的 exit code 与 finding 代码清单、`git status --porcelain`。
