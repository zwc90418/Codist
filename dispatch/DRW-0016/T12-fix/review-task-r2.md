# DRW-0016/T12-fix 只读评审（r2）

你是评审者。**只读**审查本工作区的 T12-fix 改动，**不要运行测试套件**（会挂死；证据已在
`dispatch/DRW-0016/T12-fix/run/` 里）。不要修改任何文件。按 P0/P1/P2 列出问题；没有就写
「0/0/0」。每条问题给出文件:行号、为什么是问题、最小修法。只报真问题；宁可少报，不要漏
P0/P1。

## r1 结论与本轮修复

r1 结论：**P0 0 / P1 1 / P2 0**。唯一 P1：

> `src/codist/closure.py:476`：收窄自指判据后，异根的 `closure confirm` 也会真跑；
> `_needs_isolation` 不识别这个写入口，会直接改写原夹具账本/投影。

本轮修法（只动 `src/codist/closure.py` 与新增测试）：

- `src/codist/closure.py:340-378`：`_needs_isolation` 新增分支——`codist.closure confirm`
  带 `--root` 且解析后落在 `tests/fixtures/` 下时隔离执行，复用既有的
  `_root_argument` / `_under_fixtures`（后者已复用 `_resolve_root_argument`）。docstring
  写明它是写入口（追加 `milestone.closed`、写 `docs/closure/<m>.json`）。
- `tests/test_t12fix_self_closure.py` 新增 `FixtureConfirmIsolationTest`（4 条）：
  夹具根 confirm 的相对/`--root=`/绝对三种写法定为隔离；夹具根 `check` 仍不隔离；
  无 `--root` 的 confirm 不在这里隔离（它更早被判自指跳过）；真实执行一条隔离 confirm，
  断言原夹具账本字节不变、原夹具无 `docs/closure/M6.json`，而副本里确有该投影
  （证明写入口真的在跑，不是空跑）。
- 注意：第一次重跑证据时 `90` 曾退 1——新测试里写了字面量 `current.jsonl`，触发
  `tests.test_plan_segments` 的“未登记段直读”allowlist。修法是改用
  `Ledger(fixture).path`（既有 API），**没有**改 allowlist、没有改既有测试。失败那轮
  的日志原样留在 `run/gates-r2-failed.log`；最终证据是 `run/gates.log`（9 行，全 0）。

## 改动文件（本轮审查范围）

- `src/codist/prd_registration.py:321-411`（与 r1 相同）：`resign=True` 整段跳过注册门；
  入口身份/授权校验未改。
- `src/codist/closure.py:241-378`：`_is_self_closure_run` 同根自指判准；`_needs_isolation`
  新增夹具根 `closure confirm` 隔离。
- `src/codist/closure.py:481-494`：`_run_command` 用 `_is_self_closure_run(argv, root)`。
- `tests/test_t12fix_resign_gate.py`、`tests/test_t12fix_self_closure.py`（新建）。
- `dispatch/DRW-0016/T12-fix/run_gates.py`、`run/`（证据）。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`、
既有测试、既有夹具、图纸。

## 必须回答的四问

1. **隔离分支是否覆盖写入口且不误伤**：`closure confirm --root tests/fixtures/**` 的相对、
   `--root=`、绝对三种写法是否都隔离？`_root_argument` 取最后一个 `--root`、相对值按
   收口根解析是否与子进程 cwd 一致？`closure check`、无 `--root` 的 confirm、既有
   `ledger rotate` / `drawing amend|close|reopen` 的隔离行为是否未变？
2. **回归断言是否真的证明“原夹具没被写”**：那条执行用例里，原夹具账本**本身是空文件**
   （仓库既有状态），只看“字节不变”是否足够？投影文件不存在是否提供了独立的强断言？
   副本里的 `docs/closure/M6.json` 是否真的由隔离后的 confirm 写出（而不是测试自己造的）？
   有没有可能隔离失效时用例仍然通过？
3. **收窄自指后还有没有别的未隔离写入口**：除 `closure confirm` 外，
   `codist.closure` 还有没有会写工作树的子命令/参数？`closure confirm` 指向
   **非夹具根**（例如 `%TEMP%` 外部根）时不做隔离，是否属于本轮必须处理的范围？
   请给出判断与理由，不要把范围外的既有行为重复报成新问题。
4. **r1 的四问是否仍成立**：resign 只跳注册门（身份/授权仍在）；同根仍跳过、夹具根真跑；
   没有改夹具/夹具账本/既有测试；真实仓库没有被 01 污染（真实账本无
   `prd.resigned` 新摘要 `4c94442a…` 事件，真实 PRD 未变）。最终 `run/90-unittest-all.out`
   是否记录 **2859 tests / OK**，9 行 `gates.log` 的 sha256 是否与各自 `.out` 一致。

## 已知边界（请判断是否可接受，不要重复报告成新问题）

- 隔离只覆盖落在 `tests/fixtures/` 下的 `closure confirm`，与既有 drawing mutator 的
  判据同口径；指向仓库外绝对路径的命令不属于“写脏工作树”。
- `prd.py::confirm()` 服务入口未改（r1 已说明）。
- 全量测试 2847 → 2859（新增 12 条用例），`run/90-unittest-all.out` 记录实际数字。
- `run/gates-r1.log`、`run/gates-r2-failed.log` 是历史轮次记录；最终口径只看
  `run/gates.log` 与同名 `.out`。

## 输出格式

```
P0: <无 或 列表>
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
