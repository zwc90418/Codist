# R05-C 派工：`impact@2` 历史图纸回退丢 `scope` 导致 `amend` 互锁（T04a，仅 scope 恢复）

你是施工 worker。工作区 `F:\codist`。只做这一件事：**让 `impact@2` 在只有 `drawings/<id>.rev<N>.json` 可用时也能拿到历史基准**，从而解开 `drawing amend` 的二次互锁。

## 现场（已核实，不是猜测）

- `src/codist/impact_cone_inputs.py` 的 `_load_one`（第 33–60 行）在加载历史图纸时按顺序试：`drawings/<id>.md` → `drawings/archive/<id>.rev<N>.md` → `drawings/<id>.rev<N>.md` → `drawings/<id>.rev<N>.json`。
- 当工作区把 `drawings/<id>.md` 改成候选 `rev(N+1)` 准备 `amend` 时，前三个候选都拿不到 `revN`；最后落到 `.rev<N>.json`（`codist/drawing-json@1`）。但该 JSON **没有顶层 `scope`**，`impact_points.has_scope(d)` 恒为 `False`，于是返回 `None`，`impact@2` 报 `missing: ["drawing:<id>.revN"]`，反过来把 `amend` 挡死（M8 收口夜 `DRW-0024` rev3 事故根因）。
- 已核实：`drawing-json@1` 的 `tasks[]` **保留完整的 `traces{req_refs[],ac_refs[]}`**；仓内 **23 张现图的顶层 `scope` 全部等于其 `tasks[].traces` 并集**（逐张比对，0 例外）。所以从 traces 恢复 `scope` 不是造第二真值，而是同一条派生规则。

## 要改成什么

1. `src/codist/impact_cone_inputs.py`：在 `_load_one` 的 `.rev<N>.json` 关卡里，读入 `d` 后若 `d` 没有顶层 `scope`（或 `has_scope(d)` 为假），按确定性规则从 `d["tasks"][i]["traces"]` 求并集补出 `{"req_refs": sorted(set(...)), "ac_refs": sorted(set(...))}`，再用补过 `scope` 的视图做 `has_scope` 判定。
   - **fail-closed**：`tasks` 不是数组、任一 task 不是对象、任一 `traces` 不是对象、或 `req_refs`/`ac_refs` 不是字符串数组 → 一律按拿不到处理（返回 `None`），**不许部分拼一个 scope**。
   - 原有核对一条都不许放松：`drawing_id`/`revision` 必须相等、`drawing_hash` 必须等于期望值（`exp`）、`sha256(raw)` 必须等于 `jhash`。
   - 不许改 `has_scope` 本身（它在 `impact_points.py`，别动）。
2. 文件行数：`impact_cone_inputs.py` 现 **198/400**，**净增 ≤25 行**。
3. 测试（新增或并入 `tests/test_impact_cone.py`）：
   - 单元：构造一份不含 `scope` 的 `drawing-json@1` 夹具（放 `tests/fixtures/` 或临时目录），断言 `_load_one` 返回的 block 的 `scope` 等于 traces 并集、且 `drawing_hash` 与期望一致；
   - 反例：`tasks` 缺 `traces`、`traces.req_refs` 是字符串而非数组、`drawing_hash` 不匹配 → 均返回 `None`；
   - e2e：在 `tests/fixtures/amend-cycle` 的临时副本里**删掉** `drawings/archive/DRW-9002.rev1.md`（若无此文件则构造同等条件：只留 `DRW-9002.rev1.json`），跑 `amend --reason repair --of 1`，断言 exit 0 且落 `drawing.validated`。

## 明确不做（下一轮才做）

- **不在本轮加"注册时自动归档 `drawings/archive/<id>.rev<rev>.md`"**。那要动 `drawing.py`（1519 行冻结），留给紧随其后的抽模块轮一起做。本轮只解 `amend` 互锁。

## 硬规矩

1. **写集**：`src/codist/impact_cone_inputs.py`、`tests/test_impact_cone.py`、`tests/fixtures/`（只许新增/修补与本任务相关的夹具文件）、`dispatch/M8/REPAIR-03/R05C/{report.md,receipt.md}`。**禁写**其它一切（`drawing.py`、`worker.py`、`channel_adapter.py`、`prd/**`、`arch/**`、`ledger/**`、`drawings/**`、`docs/**`、`dispatch/M8/OPS-LOG.md`）。
2. 不新增错误码、不改 CLI、不动 `has_scope` 与 `impact@2` 的其他判据。
3. **本轮起暂停 codex/astra 自评审**（操作员 2026-11-24 决定：M9 前所有决策与欠账清完后一次性拉 astra 复核）。改为自查清单，写进 report：
   - 定向测试与全量套件是否真的跑了（贴 `Ran N tests` 与 `OK/FAILED` 行）；
   - 有没有放松任何既有断言（逐条列你改过的断言及理由）；
   - 行数对照（改前/改后）；
   - 是否存在"为了变绿而删测试/改夹具断言"的行为（必须为否）。
4. 证据命令（`PYTHONPATH` 用绝对路径）：
   ```powershell
   $env:PYTHONPATH="F:\codist\src"
   py -X utf8 -m unittest tests.test_impact_cone -q
   py -X utf8 -m unittest tests.test_change_dependency_e2e -q
   py -X utf8 -m unittest discover -s tests -t . -q
   ```
   注意：工作区里有一份**未提交的** `reqdiscuss/codist/2026-11-24-m9-supervisor.md`，它会让全量套件出现 7 条 `sources`/`claims` 红（111+ 条 `E_SRC_NO_DISPOSITION`），**与你的改动无关**。报告里照实写："除该 7 条既有红外全绿"，并附失败测试名。
5. 不做 Git 提交、不 `git reset/checkout/clean`。
6. 完工写 `report.md`（首行 `STATUS: done|blocked`，≤1 屏）+ `receipt.md`（逐条命令 + 退出码 + 关键输出）。
