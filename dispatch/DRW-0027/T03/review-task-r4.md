# DRW-0027/T03 R2 repair 静态代码评审任务（只读，不跑测试套件）

请对本次 `DRW-0027/T03`（REQ-171 / AC-197 c2）R2 repair 改动做**只读静态审查**（严禁修改文件，严禁运行测试套件）。

## 审查背景与裁定要求（R2 repair）
前两轮评审分别检出 `T03-BREAK-01`（分钟精度 `HH:MM` 被消费端自写正则 `_ISO_AT` 拒绝）与 `T03-BREAK-02`（ISO-8601 基本格式 `20261117T160000Z` 被 `_ISO_AT` 拒绝）。
督导 R2 裁定要求：
1. **删除 `_ISO_AT` 正则**，不得继续往正则加分支；将 `src/codist/drawing_relations.py` 的 `_parse_at` 改为与生产端（`dry_run._require_timestamp` → `worker_runtime.parse_event_at`）**同一套解析**（`datetime.fromisoformat` + `tzinfo is None` fail-closed）。
2. 语义保持：`at` 晚于注册时刻 → `E_DRY_RUN_OPEN`（`severity=block`，消息含「晚于注册时刻」）；非法 `confirmation.at` → `E_DRY_RUN_OPEN`（消息含 `confirmation.at`）；非法显式 `now` → `ValueError`；已注册版本保持 DEC-08 不回扫；`CHECK_MODULES` 三参签名兼容。
3. `tests/test_dry_run_timestamp_gate.py` 边界用例改由生产端 `dry_run.run()` 真实生成并交给 `check_relations()` 消费，覆盖扩展带秒/不带秒（T03-BREAK-01）、基本格式（T03-BREAK-02）、`Z`/`±HH:MM`/`±HH`、逗号小数及晚 1 秒负例。
4. 行数约束：`src/codist/drawing_relations.py` ≤ 400 行（实测 385/400）；`tests/test_dry_run_timestamp_gate.py` ≤ 200 行（实测 200/200）。
5. 禁改 `src/codist/dry_run.py`、`src/codist/worker_runtime.py`、`src/codist/drawing.py` 及全部禁写目录。

## 请阅读并核对以下文件
- `src/codist/drawing_relations.py`（重点第 1–80 行与 `_check_dry_run` / `check_relations`）
- `src/codist/dry_run.py`（只读对照 `_require_timestamp` / `_format_record`）
- `src/codist/worker_runtime.py`（只读对照 `parse_event_at`）
- `tests/test_dry_run_timestamp_gate.py`
- `tests/change_support.py`（第 118–145 行）
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- 红绿收据：`run/workers/402a8acf651d46c2acc25f7fb06f52c6/gate-C-01.out`、`break02-red.out`、`gate-C-02.out`、`gate-C-03.out`、`gate-C-04.out`、`gate-new-all.out`、`gate-regression.out`、`arch-check.out`、`gate-results.json`

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确给出结论：是否放行，`T03-BREAK-01` 与 `T03-BREAK-02` 是否均已彻底闭环。
3. 如有发现，按 P0/P1/P2/P3 表格列出（位置、依据、复现）。
4. 核对行数、依赖方向（R2）、R3/R4 单一事实来源、红绿收据一致性与禁写集守界。
