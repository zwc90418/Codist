# B2a 只读评审（round 2）：`codist.flow_model` / `codist.flow` 最小真实实现

你是只读评审员。不要修改、创建或删除任何文件；只输出评审结论。

> 这是 round 2。round 1 的 5 条 P1 已按建议修过：`pending → blocked` 出口、
> 终态出边的反例、`handle_failure()` 的码/对象范围校验、重复档位检测、文件行数
> （当前 `flow_model.py` 372 行 < 400）。请复核这些点是否真的关闭，并继续找新问题。

## 背景

- B1a 的 `dispatch/M3/B1a/DRW-0011.candidate.md` 只差 2 条 `E_AC_UNREACHABLE`
  （AC-10 / AC-12 的 `-m codist.flow` 解析不到 `src/codist/flow.py`）。
- B2a 落了 `src/codist/flow_model.py` 与 `src/codist/flow.py`，并加了
  `tests/test_flow_model.py`、`tests/test_flow_ladder.py`、
  `tests/test_flow_dependency_gate.py`，目标是把这 2 条严格门解掉，同时让实现是真的。

## 必读

- 需求：`prd/PRD-0001.md` 的 REQ-06、REQ-07、AC-10、AC-11、AC-12。
- 流程设计：`reqdiscuss/codist/FLOW.draft.md` §2（状态/出口/依赖门）、§3（四档与
  blocked 码）、§6（死路检查）。
- 图纸：`dispatch/M3/B1a/DRW-0011.candidate.md` 的 `architecture.modules` /
  `entrypoints` / `wiring` / T01 / T02（只读，作为契约）。
- 架构：`arch/ARCH-0001.md` rev3 的 `flow_model`(domain) / `flow`(cli) 与层规则。
- 实现与测试：
  - `src/codist/flow_model.py`
  - `src/codist/flow.py`
  - `tests/test_flow_model.py`
  - `tests/test_flow_ladder.py`
  - `tests/test_flow_dependency_gate.py`
- 8 个 blocked 码的取数依据：`docs/TODO.md` 的“blocked 码 7 → 8”条目（7 个来自
  `FLOW.draft.md` §3.3，第 8 个是 REQ-39 的 `BLOCK_AMEND_BUDGET`）。
- 本仓库需要 `PYTHONPATH=src` 才能导入 `codist`；复核命令：
  `$env:PYTHONPATH='src'; py -m unittest tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate`
  与 `py -m codist.flow check --dead-ends` / `check --ladder`。

## 请重点查

1. **状态闭集与出口**：是否恰好六个非终态 + `accepted`/`skipped` 两个终态；每个非终态
   是否真有通往另一个状态的合法出口；自环、未知端点、终态是否被正确处理。
2. **依赖门槛**：上游未 `accepted` 时下游是否保持 `pending`，是否可能产生 `blocked`；
   `skipped` 是否被误当 `accepted`；空依赖是否正确放行。
3. **失败四档与 8 码**：档 1–3 是否绝不停；只有档 4 是否产生 blocked；8 个码是否
   恰好是文档里的 8 个（有没有自造码、漏码、重复码）；task/loop 适用范围是否正确。
4. **CLI**：`check --dead-ends` / `check --ladder` 的 exit 0/2 是否与 AC 一致；
   `--json` 形状是否稳定；非法参数（`--bogus`、缺旗标、互斥旗标）是否 exit 2；
   是否真的只读、不读写账本、不写盘、不取墙钟。
5. **是否真能解 AC-10/AC-12**：`check --stage list dispatch/M3/B1a/DRW-0011.candidate.md`
   是否只因文件存在就通过，还是实现/测试有实质内容；有没有“假绿”。
6. **测试是否假绿**：是否只断言常量、复制实现；反例是否真能让检查变红；注入坏表
   的用例是否覆盖死路、码外、档位错配、依赖门。
7. **边界**：是否只改了 `src/codist/flow*.py`、`tests/test_flow*.py`、
   `dispatch/M3/B2a/**`；有没有碰 `drawings/**`、`prd/**`、`reqdiscuss/**`、
   `arch/**`、账本或 Git。
8. **与图纸契约的偏差**：`flow_model#states` / `#dead_ends` / `#ladder` /
   `#blocked_codes`、`flow#check_dead_ends` / `#check_ladder` 是否都存在且名副其实；
   `dispatch` / `note` 子命令未实现是否被诚实说明（不应造占位假实现）。

## 输出格式

按 `P0` / `P1` / `P2` 分级，逐条给：

- 级别；
- `文件:行`；
- 问题（一句话）；
- 证据（引用代码/测试/需求原文）；
- 建议改法（最小改动）。

没有 P0/P1 就明确写“P0=0，P1=0”；P2 可以列已知取舍。不要复述整个实现。
