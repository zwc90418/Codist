# 独立评审：DRW-0001 rev21 / T04

你是独立评审者。仓库根。只读审查，不要修改文件、不要 git 写操作、不要 commit、不要安装依赖。

## 输入

- `drawings/DRW-0001.md` rev21 的 T04 段 / `dispatch/DRW-0001/T04/r1/prompt.md`
- worker 回执：`dispatch/DRW-0001/T04/r1/worker.md`（不要相信，自己跑）
- 改动：`src/codist/plan.py`、`src/codist/plan_model.py`、`tests/test_plan_segments.py`、`tests/fixtures/stale-plan/`

## 合同

- D-01 `plan_model.load_events` 只从 `ledger_store` 跨段读取面取事件，不再打开 `current.jsonl`、不 import `codist.ledger`；切段前后派生逐字相同。
- D-02 `tests/fixtures/stale-plan/`：合法 PRD、`docs/plan.milestones.json`、`drawings/.gitkeep`、一条合法 `prd.registered` 的 `ledger/current.jsonl`、故意过期的 `docs/PROGRESS.md`。
- D-03 `tests/test_plan_segments.py` 全仓断言：除 `ledger_store` 外不得出现直读 `current.jsonl` 的代码（夹具与测试名录白名单）；切段前后派生逐字相同。
- D-04 `plan main` 补带码拒绝出口：结构损坏 2、首行 `{code}: {detail}`；缺输入 3；不改 CLI 旗标/子命令/派生口径。
- W-08：过期 → 2；W-09：no-ledger → 3（不是 2）；W-24：半账本 → 2、首行 `E_SEGMENT_TAMPERED`、无 Traceback。

## 自跑（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，334 条左右）
- `python -m unittest tests.test_plan_segments`（0）
- `python -m codist.plan --check`（0）
- `python -m codist.plan --check --root tests/fixtures/stale-plan`（2，过期）
- `python -m codist.plan --check --root tests/fixtures/no-ledger`（3）
- 临时根：合法输入 + 无 `ledger/` → 3；合法输入 + 半账本（current 缺失）→ 2、首行 `E_SEGMENT_TAMPERED`、无 Traceback；干净根 → 0
- 切段前后 `derive`/`render` 逐字相同；`plan --write` 后 `docs/PROGRESS.md` 与旧文件字节一致。

## 重点判断

1. `plan_model.py` 是否还有任何 `current.jsonl` 直读/自己解析段；是否 import `codist.ledger`。
2. `plan.py` 是否只加输入缺失 3 与带码 2 的出口，未改旗标、子命令、派生口径；`plan_render.py`/`derive` 未改。
3. 半账本是否 2（不是 3/traceback）；合法输入无账本是否 3（不是 0/2）；no-ledger 是否 3。
4. stale-plan 夹具是否真正“过期”而非“缺输入”（2 不是 3），且 PRD 机器块/事件合法。
5. D-03 全仓扫描是否真能抓住新增直读代码，白名单是否过宽/过窄；至少 `src/codist/plan_model.py` 不应在允许直读的名单里。
6. 测试是否只断退出码、空断言、或把“没有事件”当正常；`plan --check` 是否写文件。
7. 已知 T01/T02 债务（Ledger 21 方法、busy 码、`_ledger_recover` 模块登记、HEAD <1 边界）不重复当阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别；每条指到具体文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行，表格优先。
