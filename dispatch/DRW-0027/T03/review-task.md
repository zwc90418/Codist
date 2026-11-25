# DRW-0027 T03 自评审任务（R1）

你是只读评审者。**严禁修改任何文件，严禁运行全量或单项测试套件**（只允许读文件、读 diff 与静态审查）。

## 审查范围（仅限本任务写集）

1. `src/codist/drawing_relations.py`（当前 379 行，≤400 行上限）
2. `tests/test_dry_run_timestamp_gate.py`（新建，当前 190 行，≤200 行上限）
3. `tests/change_support.py`（仅对齐 `write_dry_run` 的默认干跑时间戳）

## 合同基线

- **PRD**: `prd/PRD-0001.md`（rev40）`REQ-171` / `AC-197`（尤其 `AC-197/c2`：首次注册干跑缺 64 位 hash、缺带时区 `at` 或 `at` 晚于注册时刻即 block）。
- **图纸**: `drawings/DRW-0027.md` 的 `T03` 任务块：
  - `steps` C-01（red，已落 `dispatch/DRW-0027/T03/run/01-red.out`）、C-02、C-03、C-04；
  - `expected` X-01 / X-02 / X-03；
  - `done_when.fail`（首次注册干跑 `at` 晚于注册时刻未被 `E_DRY_RUN_OPEN` 阻断；`drawing_relations.py` 超 400 行或破坏 `CHECK_MODULES` 三参签名或修改了 `dry_run.py` / `drawing.py`；放宽或修改了既有测试的断言语义）；
  - `must_not`（不放宽既有断言、不重写已落地模块、不动禁区目录与 `dry_run.py` / `drawing.py`）；
  - `deliverables` D-01 / D-02 / D-03 / D-04；
  - `declarations.time`（优先使用调用方注入的 `now` 与图纸块 `confirmation.at` 解析带时区 datetime 进行比较，不依赖本地系统时区；ISO-8601 aware 按 UTC 等价时刻比较；已注册版本保持 DEC-08 既有语义）。

## 核对重点

1. **真实缺口闭环**：`src/codist/drawing_relations.py::_check_dry_run` 是否严格阻断所有「首次注册干跑 `at` 严格晚于注册时刻（显式 `now` 优先，其次 `block.confirmation.at`）」的情形（含同偏移、跨时区偏移、多条 `at:` 混排）？是否存在绕过路径或把合法等于/早于误杀？
2. **既有门禁零放宽**：`E_DRY_RUN_MISSING`、`E_DRY_RUN_OPEN`（64 位 `drawing_hash` 匹配、带时区 `at:` 存在与格式、缺口未处置）、已注册版本 DEC-08 语义、`CHECK_MODULES` 三参签名兼容性是否全部零退化？
3. **时钟与边界**：`now` 非法值（空串、无时区、非字符串、非法 ISO）是否 fail-closed 报错，绝不回退系统墙钟？`block.confirmation` 缺失或非合法带时区时行为是否与既有测试（如 `DryRunGate.test_dry_run_header_requires_full_hash_and_tz_at`）兼容且无未捕获异常？
4. **测试质量与夹具对齐**：`tests/test_dry_run_timestamp_gate.py` 是否真正覆盖 `expect` X-01/X-02/X-03、W-07/W-08 负例（`E_CAPABILITY`、`E_DRY_RUN_LATE`）以及假绿风险？`tests/change_support.py` 是否仅调整夹具时间戳而不改任何既有断言语义？
5. **规矩与约束**：`drawing_relations.py` ≤400 行且无折叠 AST 技巧（D-CH21）；`test_dry_run_timestamp_gate.py` ≤200 行；未触碰写集外文件。
6. **已知写集外影响**（供确认，不是本任务越权修改理由）：`tests/test_artifact_closure.py:514` 及 `tests/fixtures/{amend-cycle,scope-change}/dispatch/*/dry-run.md` 仍硬写 `2026-11-24T20:00:00+08:00`（晚于对应夹具的 `confirmation.at`），因不在 T03 写集内未修改，将在 `report.md` 遗留项提示督导同步。

## 输出格式要求

1. 开头给出清晰计数行：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`。
2. 每条 finding 必须明确标注严重度（P0/P1/P2/P3）、`file:line`，并引用 `drawings/DRW-0027.md` T03 的 `expect` / `must_not` / `done_when` 或 `prd/PRD-0001.md` 的 `AC-197` case。
3. 若 P0/P1/P2 均为 0，明确写出零缺陷放行结论并列出已核对项。
