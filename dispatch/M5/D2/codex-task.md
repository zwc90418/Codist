# Codex 只读评审任务：DRW-0015 / M5 D2

你是只读评审。仓库根 `F:\codist`，HEAD `8e8a6ed`。施工轮按 `drawings/DRW-0015.md`
rev2（`drawing_hash=3a2117ba…`，`drawing.validated` seq188）施工；不得改图纸、
PRD、ARCH、账本、`reviews/**`、`reqdiscuss/**`、`arch/impacts/**`，也不得 `git add/commit`。

## 待评审的施工产物

新增模块（图纸允许的五个）：
- `src/codist/next.py`
- `src/codist/next_model.py`
- `src/codist/bootstrap.py`
- `src/codist/impact_prd.py`
- `src/codist/__main__.py`

既有模块改动：
- `src/codist/prd.py`（`confirm` 子命令）
- `src/codist/prd_registration.py`（`write_confirmation`）
- `src/codist/prd_schema.py`（`confirmation_hash`）
- `src/codist/claims.py`（`init_merge` / `--reset` 门）
- `src/codist/claims_store.py`（`merge` / `rebuild`）
- `src/codist/impact.py`（`prd-candidates` / `check` 下限）
- `src/codist/checklist.py`（集成修复，见下）

新增测试与夹具：
- `tests/test_next.py`、`tests/test_next_stage.py`
- `tests/test_next_model_preflight.py`、`tests/test_next_model_preflight_readonly.py`
- `tests/test_bootstrap.py`、`tests/test_init_idempotent.py`
- `tests/test_cli_entry.py`、`tests/test_cli_help.py`、`tests/test_cli_install.py`、`tests/test_cli_errors.py`
- `tests/test_prd_confirm.py`、`tests/test_prd_confirm_mismatch.py`、`tests/test_prd_confirm_idempotent.py`
- `tests/test_claims_init_merge.py`、`tests/test_claims_init_reset_gate.py`、`tests/test_claims_init_idempotent.py`
- `tests/test_impact_prd_candidates.py`、`tests/test_impact_prd_no_mapping.py`、
  `tests/test_impact_prd_readonly.py`、`tests/test_impact_affected_lower_bound.py`
- `tests/test_m5_integration.py`、`tests/test_m5_gates.py`、`tests/test_m5_progress.py`
- `tests/fixtures/impact/lower-bound-bad/`

收据：`dispatch/DRW-0015/T01…T08/receipt.md`；报告：`dispatch/M5/D2/report.md`。

## 请逐项判定

1. **AC 与 step**：AC-49/126/127/128/129/130/131 是否由对应任务的 `steps[].run`
   真跑并命中 `expect_exit`；收据是否逐条有命令、实际退出码、stdout 摘要；是否存在
   “计划检查”冒充运行。
2. **范围纪律**：实现是否只做了图纸要求的事；有没有顺手改 PRD/ARCH/图纸/账本/
   `reviews/**`/`reqdiscuss/**`/`arch/impacts/**`。`git status --short` 与
   `git diff --stat` 只应出现 `src/**`、`tests/**`、`pyproject.toml`、
   `dispatch/DRW-0015/**`、`dispatch/M5/D2/**`。
3. **T06 增量合并**：`claims init --write` 是否真幂等；既有 verdict/摘要是否可能被
   清空或覆盖；`--reset` 无操作员确认是否退 2 且字节不变；真实
   `reqdiscuss/codist/claims.json` 是否零字节改动。
4. **T04 等价性**：统一入口转发是否真的透传各模块 `main(argv)` 与退出码；未知子
   命令/缺参数是否退 2；`tests/test_cli_install.py` 是否离线（不联网 `pip install`），
   清空 `PYTHONPATH` 后 console script 与 `-m codist` 是否等价。
5. **T02 预检**：`--preflight --json` 是否一次列全五类缺口（评审记录/占位/干跑/
   上游 pin/影响面记录），输出是否确定、是否只读。
6. **T07 候选集**：两版 PRD 的 REQ/AC diff 是否可复算、排序稳定；scope→模块/组件
   映射是否只读已注册图纸；无映射是否显式写「无图纸可映射」；`impact check` 是否
   真的消费候选集下限并对漏项退 2。
7. **T08 收据**：七入口 e2e、全量测试、五条门禁、`plan --write`/`--check` 的收据
   是否与本次实跑一致（可自行复跑只读命令）。

## 需要特别审查的一处集成修复

`src/codist/checklist.py` 不在图纸的 7 个既有模块清单里，但本次新增的统一入口
`codist.__main__` 与 `next`/`prd confirm`/`claims init`/`impact prd-candidates`
会被 `enumerate_inventory()` 枚举成新能力；`docs/capability-baseline.json` 是
M4 冻结快照（施工轮硬边界不允许改 `docs/**`），
`tests/test_code_capability_trace.py` 要求“基线 == 当前枚举”。因此本次在
`checklist.load_baseline()` 上追加**派生条目**：只对真实 PRD/已注册图纸
（`authority_of` / `produces` / 入口 invoke）已认领的缺失能力追加 `claimed_by`，
不落盘、不改冻结摘要；未认领的新能力仍会被棘轮拒绝。

请判断这是否构成 P0/P1（例如绕过棘轮、让未认领能力蒙混过关），或只是 P2 的实现
方式问题；如果认为必须改成另一种做法，请给出满足“不改 docs/**、全量测试绿”的
具体方案。

## 输出格式

请按 P0 / P1 / P2 分级，每条给：位置（文件:行或函数）、问题、可执行修复、为什么
会影响 AC/门禁。最后给结论：是否可进入督导复核（P0=0 / P1=0）。只读，不要改文件。
