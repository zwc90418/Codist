# 补 `supervisor status` 子命令：待执行施工单（选项一）

授权：操作员 2026-11-26 18:50 选择「选项一」（在 `DRW-0028` 里补 `status`），
`capability_ref` 用 `operator@2026-11-26:supervisor-status`。

## 为什么是「加任务」而不是「改 ARCH 那一行」

`ARCH-0001` L263 声明 `supervisor` 的子命令为
`queue/logs/wait/intervene/preview/handover/run/status`，代码 `COMMANDS` 目前是
`check-config/run/logs/queue/wait/intervene`。其中 `preview` 归 `DRW-0028` T01/T02、
`handover` 归 `DRW-0030`，**只有 `status` 没有任何图纸认领**。ARCH 是这项能力的权威，
所以补实现比删声明更省事、也不用动 ARCH。

`supervisor status` 的内容（只读一行 JSON）：常驻进程心跳（pid/tick/updated_at）、
队列投影（pending 图与 active 图）、在飞轮（dispatch_id/run_id/target/已跑秒数/软预算）、
停机原因（`run/supervisor/wake_packet.json` 的 trigger/reason/actions，无则 `null`）。
它不写任何文件、不派工、不含凭据与本机绝对路径。

## 为什么不现在改图纸

`DRW-0028/T01` 正在跑（worker 18:21:33 起）。轮内 amend 会把 `drawing.validated` 推到 rev2，
督导的 `dispatch.requested` 绑定的是 rev1，最容易的结果是 T01 这一轮白跑并在验收处报漂移。
收口之后再改也不行：`drawing.closed` 一落，队列立刻推进到 `DRW-0030`，
再 `reopen` 就会同时存在两张 open 图，`closure` 会拒（`active or open drawing exists`）。

**唯一干净的窗口**：`DRW-0028` T04 被受理后，督导会推 `stage=close` 唤醒并停机——
那时没有在飞轮、图纸还没关、队列还没推进。就在那一刻改。

## 执行步骤（到点照做）

1. 迁移草案素材（已存在）：`T03-task.json`、`T04-task.json`、`DRW-0028.rev1.block.json`。
2. 在 `drawings/DRW-0028.md` 追加 `T05` 任务行（文档表格）+ 机器块 `tasks` 追加 T05，
   以 `T03-task.json` 为模板逐字段替换（见下表）。
3. `python -m codist.drawing amend drawings/DRW-0028.md --of 1 ...`（写 `drawing.validated` rev2）。
4. `python -m codist.plan --write`；`python -m codist.impact record`（PRD rev40 × ARCH rev46，
   `--level minor`，沿用 `dispatch/M9/impact46-defenses.json`）。
5. 13 门禁 `--no-suite` 复核（此时无在飞轮，门禁才是有效信号）。
6. 重启督导：先归档 `run/supervisor/{budget,heartbeat,wake_packet}.json`，再 `supervisor run`。
   督导会从 rev2 的任务表里看到 T05 并自动派工。

## T05 字段表（模板 = `T03-task.json`）

| 字段 | 取值 |
|---|---|
| `task_id` | `T05` |
| `title` | `supervisor status：只读一行 JSON 报心跳/队列/在飞/停机原因` |
| `kind` | `build` |
| `depends_on` | `["T04"]` |
| `touches` | `["io","cli"]` |
| `traces.req_refs` / `ac_refs` | `["REQ-177"]` / `["AC-203"]`（复用已在册 AC，不新增 AC 即不动 PRD） |
| `deliverables` | ① `src/codist/supervisor_status.py`（`io` 层，≤400 行，只读）；② `tests/test_supervisor_status.py`（≤200 行）；③ `src/codist/supervisor.py` 只加 `status` 子命令接线（396/400 → 严守 ≤400） |
| `steps`（C-01..C-04） | C-01 红：实现前 `python -m codist.supervisor status` 退出 2（`E_FIELD_OUT_OF_RANGE: /command`）；C-02 绿：运行态报 pid/tick/队列/在飞；C-03 绿：停机态报 trigger/reason/actions；C-04 绿：输出不含凭据与本机绝对路径 |
| `done_when.evidence` | `["C-01","C-02","C-03","C-04"]` |
| `expected` | X-01 运行态四类字段齐全；X-02 停机态复述唤醒包的 trigger/reason；X-03 无凭据、无绝对路径、只读 |
| `must_not` | 不得写账本/运行态/图纸；不得在 `status` 里派工或清唤醒包；不得输出 token/绝对路径；不得改 `ARCH-0001` 那一行 |

## 验收判据

- `python -m codist.supervisor status` 在「运行中 / 已停机 / 未启动」三种状态下都退 0 并输出一行 JSON；
- `dispatch/M9/` 下不出现该子命令写入的任何文件（只读）；
- 全量套件与 13 门禁在 T05 受理后复跑全绿。
