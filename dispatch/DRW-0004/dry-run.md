# DRW-0004 干跑记录（rev1，首次注册）

> 干跑人：督导。按 `drawing check --stage list` 的真实报错逐条走，不新增派工。
> 范围：rev1 机器块——2 个入口（`codist.tasks` / `codist.lifecycle`）、5 个任务、20 条接线、7 个模块。

## 缺口

1. 跨图前置在 `@2` 的 `prerequisite` 里表达不了：T03 原写 `task_accepted(DRW-0003/T01/T02/T04)`，报三条 `E_PREREQUISITE_UNKNOWN`；跨图依赖是 REQ-36 的 `@3` 面，本图已把 REQ-36 移出 scope。
2. 集成任务 T05 的 steps 没有覆盖两个入口的 e2e，报两条 `E_INTEGRATION_NOT_LAST`。
3. W-04 的 `from` 写了 `tasks#record`，但 T01 的 `authority_of` 里只有 `task_state#record`，报 `E_WIRING_DANGLING`。
4. T03/D-01 的 `shape` 超过 300 字，报 `E_FIELD_OUT_OF_RANGE`。
5. 首次注册缺干跑记录，报 `E_DRY_RUN_MISSING`。
6. M2 的前置里程碑 M1 在账本里没有 `milestone.closed` 事件，`check_milestone` 报 `E_MILESTONE_NOT_READY`；DEC-10 的引导期豁免只对 DRW-0003 一张。
7. 本图若认领 REQ-36/AC-53，就必须新增 `E_DEPEND_UNKNOWN_DRAWING`，而码表文档 `docs/DRAWING-CODES.md` 的属主是已收口的 `DRW-0002/T01`（G-8），本棒无权同时改码表、文档与收据三处。
8. `plan_model` 只读 `payload.task_id` 的裸任务号（`T01`），本图任务号是跨图唯一的 `DRW-0004/T01`；真账本写下第一条 `task.*` 后，`PROGRESS.md` 不会显示它，等于派生视图暂时看不见任务状态。
9. T01 的入口 e2e `codist.tasks show --task DRW-0004/T01 --json` 依赖 T01 自己被 accepted；在 T01 收口前它退 3 而不是 0。

## 处置

| # | 处置 |
|---|---|
| 1 | 已改：删掉跨图 `prerequisite`，T03 只留 `task_accepted(T02)`；依赖写进正文「与 DRW-0003 的依赖」与 T03 收据的「不得在 DRW-0003 收口前派工」；跨图机器前置归 REQ-36，本图不假装能判 |
| 2 | 已改：T05 的 steps 首两条直接用 EP-01 / EP-02 的 e2e 命令（C-01 / C-02），证据与 `expected[].run` 同步重排 |
| 3 | 已改：W-04 的 `from` 改成 `task_state#record` |
| 4 | 已改：D-01 的 shape 压到 300 字以内，只留判据与事件 payload 的键名，细节放正文 |
| 5 | 已改：本文件即干跑记录；以下每条都是按真实报错走出来的 |
| 6 | **未改，登记为注册前置**：不写假事件、不改 DEC-10、不改 `prd_revision.py`（它属 DRW-0003/T06）。注册只有两条合法路径：① 先施工 DRW-0003，让 M1 有事件级收口；② operator 明确批准把 DEC-10 的引导期豁免扩到本图（需改已收口 DRW-0002 的决策与 `prd_revision.py`）。在选择之前本稿不注册 |
| 7 | 已改：REQ-36 / AC-53 移出 scope，写进 `docs/M2-DRAWING-PLAN.md` 的待办；本图所有拒绝复用既有码，不新增 |
| 8 | **未改，登记 G-12**：`plan_model` 的属主是已收口的 `DRW-0001/T04`，本图无权改。处置：在真实写入第一条 `task.*` 之前，先把 `plan_model` 移交或改成按图号读；本棒只把这条写进缺口表，不动已收口图的模块 |
| 9 | 已接受：e2e 是 T01 收口后的绿路径；T01 收口前不跑它。收据里明写这个顺序，不把退 3 当通过 |

复核：`--stage list` 现在只剩 `E_MILESTONE_NOT_READY` 一条（第 6 条）。它不是一个可以靠改稿消掉的 finding，而是本图注册的硬前置。
