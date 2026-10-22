# T04 实现记录（DRW-0001 rev21）

> 结论：**T04 已实现并通过独立复审判定“能收”**。334 条测试全绿；T02 基线 323 条保持；无 p0/p1，3 条 p3 债务记录在案。
> 本轮直接改主路径，没有另起 dry-run 副本。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T04`「派生视图迁移到跨段读取面」，`plan_model#load_events` / `plan#main`，6 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径 `workspace-write` |
| 评审 | DSH 新会话 `deepseek-flash` / `high`，判“能收” |
| 测试 | 323（T02）→ **334**（T04 新增 11 条） |

## 2. 实现内容

- `src/codist/plan_model.py`：`load_events` 改为 `return ledger_store.events(root)`；删除旧的 `current.jsonl` 直读循环；不再 import `codist.ledger`；`derive`/`load_drawings`/`load_editorial` 未改。
- `src/codist/plan.py`：只加两段出口——合法输入但账本没有事件 → 3；`LedgerError` → 2，首行 `{code}: {detail}`。旗标/子命令/`plan_render` 未动。
- 新增 `tests/test_plan_segments.py`：跨段派生逐字一致、归档+current 事件顺序、半账本 2/无 Traceback/不重建 current、no-ledger 3、合法输入无 ledger 3、stale 2、结构损坏 2、事件读取不校验链、全仓 `current.jsonl` 直读扫描。
- 新增 `tests/fixtures/stale-plan/`：合法 PRD-9999 机器块、`docs/plan.milestones.json`、`drawings/.gitkeep`、一条合法 `prd.registered`、过期 `PROGRESS.md`。

## 3. 评审

| 项 | 结论 |
|---|---|
| 总体 | **能收**；无 p0/p1 |
| 通过 | `load_events` 无直读/无旧 import；`plan.py` 只加两个出口；半账本 2 + 首行码 + 无 Traceback + 不重建 current；no-ledger 3；stale 2；夹具 PRD/事件合法；切段前后 derive/render 逐字相同 |
| p3 | `plan.py` 先 `load_events` 一次，`derive` 内又读一次（双扫描/TOCTOU，真实账本 26KB 无实害） |
| p3 | `tests/fixtures/no-ledger` 只有 `.gitkeep`，其 3 来自缺 PRD/里程碑；真正“合法输入 + 无 ledger”的语义由临时根用例覆盖 |
| p3 | 空 `ledger/` 目录当前落 2（`E_SEGMENT_TAMPERED`），与“没有事件 → 3”存在边界歧义；交 T01/T03 钉住 |

## 4. 独立复核（不采信回执）

| 项 | 结果 |
|---|---|
| C-01 红 | 2 条失败：切段后 `prd_registered` 由 True→False、事件列表少归档事件；exit 1 |
| C-02 | `plan --write` 0；`docs/PROGRESS.md` 与改动前字节一致（`git status` 无 docs 改动） |
| C-03 | `tests.test_plan_segments` **11 条 OK** |
| C-04 | `plan --check` 0 |
| C-05 | `plan --check --root tests/fixtures/stale-plan` 2，首行“与派生结果不一致” |
| C-06 | `discover` **334 OK** |
| W-09 | `plan --check --root tests/fixtures/no-ledger` 3；合法输入无 ledger 临时根也 3 |
| W-24 | 半账本临时根 2，首行 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失`，无 Traceback，不重建 current |
| 派生 | 切段前后 `derive`/`render` 逐字相同；`--stdout` 与 `docs/PROGRESS.md` 字节一致 |
| 分层 | `plan_render.py` 无 diff；`ledger_store.py`/`ledger_core.py`/`ledger.py` 无 diff；`plan.py` 仅 12 行 |
| 全仓扫描 | `plan_model.py` 不在允许直读名单；`current.jsonl` 出现处均有白名单或精确展示行 |

## 5. 未解债务

| id | 内容 | 归属 |
|---|---|---|
| T04 p3 | `plan.py` 与 `derive` 各读一次事件（双扫描/TOCTOU） | T06/T03 可让 `derive` 接收 events |
| T04 p3 | no-ledger 夹具缺合法 PRD/里程碑，3 的语义由临时根用例补 | T06/T03 |
| T04 p3 | 空 `ledger/` 目录 2 vs “没有事件 3”的边界未钉死 | T01/T03/下一版图纸 |
| T01 p2 #4 | `Ledger` 21 方法 > 15 | T03 |
| T02 p2 | HEAD `first_seq/last_seq < 1` 的 ③/④ 边界 | T03/下一版图纸 |

## 6. 记录

- 合同：`dispatch/DRW-0001/T04/r1/prompt.md`
- worker：`dispatch/DRW-0001/T04/r1/worker.md`
- 评审：`dispatch/DRW-0001/T04/r1/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
