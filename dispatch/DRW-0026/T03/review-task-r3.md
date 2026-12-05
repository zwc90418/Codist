# Code Review Request (Round 3 Final): DRW-0026 T03 — 四层投影删缓存重算逐字节一致（集成收口）

你是只读独立代码评审者。**严禁修改任何文件，严禁运行测试套件（`unittest`/`pytest` 会挂死）**；请逐条复核 Round 2（`dispatch/DRW-0026/T03/review-r2.md`）剩余 2 条 P2 finding 的修复情况及是否引入新缺陷。

## 1. 评审范围

- `src/codist/ledger_view.py`（396/400 行，`service` 层）
- `src/codist/ledger_close.py`（397/400 行，`service` 层）
- `src/codist/ledger_query.py`（392/400 行，未改动）
- `src/codist/ledger.py`（143/400 行，未改动）
- `tests/test_ledger_query.py`
- 上轮评审记录：`dispatch/DRW-0026/T03/review-r2.md`

## 2. Round 2 两条 P2 修复对照（请逐项复核）

1. **R2-P2-1（R1-P2-3：子进程四层复核需在同一个冻结时刻 `NOW` 下比较）**：
   - `tests/test_ledger_query.py:264-277` 新增测试启动器 `_run_cli_at(*args, now=NOW)`，在子进程进入 `codist.ledger.main` 前注入冻结的 `clock.utc_now = NOW`；
   - `tests/test_ledger_query.py:1834-1872` 在删 `HEAD.json` 前用 `_run_cli_at(..., now=NOW)` 采集全部 4 层 `sub_before[1..4]` 并逐层断言 `sub_before[tier] == cli_before[tier]`，删 `HEAD.json` 后再次用 `_run_cli_at(..., now=NOW)` 采集全部 4 层并逐层断言 `sub_after[tier] == sub_before[tier] == cli_before[tier]`（零墙钟漂移风险，同刻跨进程四层逐字节一致）。

2. **R2-P2-2（公共 L4 入口不应接收外部可变 `p2_cache`，防止跨请求/跨根目录复用污染）**：
   - `src/codist/ledger_close.py:157-174` 改为模块私有请求级 `ContextVar`（`_P2_CACHE`，键为 `root.resolve()`）与私有上下文管理器 `_p2_snapshot_scope()`（`try/finally` 必 `reset(token)`，异常安全、线程/协程隔离、跨根隔离）；
   - `project_l4`、`build_tier4`、`CloseDebtLedger.build_from_events`、`CloseDebtProjection.render` 全部恢复原始签名，不暴露任何缓存参数；
   - `src/codist/ledger_view.py:386-387` 仅在 `FourTierRebuild.rebuild_all` 内部用 `with ledger_close._p2_snapshot_scope():` 作用域包裹单次批量重建；
   - `tests/test_ledger_query.py` 保留 `(1,2,3,4)` 与 `(4,2)` 仅读盘一次的断言，并新增签名回归断言确认上述 4 个公共入口均不接受 `p2_cache`。

3. **督导侧两项既有遗留（单列，不计入本轮代码/测试 finding）**：
   - ① 无 `HEAD.json` 时同时删除 `current.jsonl` 末条完整行在无外部可信尾锚下与合法短链不可区分（归既有 `ledger_store` 契约边界）；
   - ② `tests/test_ledger_view.py:279` 帮助断言仍为 `{1,2,3}`（该文件不在本轮派工写集内；`tests/test_ledger_query.py` 已补 `{1,2,3,4}` 断言）。
   - 说明：按硬规矩 3，`dispatch/DRW-0026/T03/report.md` 只能在本次最终评审落盘后编写，届时会将上述两项督导遗留显式落盘交接。

## 3. 输出要求

- 逐项核对上述 2 条 P2 是否完全关闭、是否引入新缺陷、四个生产文件行数是否全部 ≤ 400。
- 两项督导侧遗留单列说明，不计入代码/测试 finding。
- 末尾必须给出汇总计数：`P0=<n>, P1=<n>, P2=<n>, P3=<n>`。
