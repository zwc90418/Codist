STATUS: done

# DRW-0027 T03 施工报告：首次注册干跑 `at` 不得晚于注册时刻（REQ-171 / AC-197 c2）

## 1. 结论摘要

- 已在 `src/codist/drawing_relations.py`（398/400 行，保持 `CHECK_MODULES` 三参签名兼容，无 D-CH21 折叠技巧）补齐首次注册干跑时序门：`_check_dry_run` 在既有完整 64 位 `drawing_hash` 与带时区 `at:` 校验之上，强制校验每条干跑 `at` 不晚于注册时刻（优先显式注入 `now`，其次 `block.confirmation.at`；已带 `confirmation` 但 `confirmation.at` 缺失/非法时 fail-closed 报 `E_DRY_RUN_OPEN`；已注册版本保持 DEC-08 语义不回扫）。
- 已新建离线测试 `tests/test_dry_run_timestamp_gate.py`（197/200 行），先红后绿，并同步对齐 `tests/change_support.py::write_dry_run` 默认干跑时间（复用 `_parse_at`，未改动任何既有测试断言）。
- 三轮只读自评审（`gpt-6.2-astra`）均已落盘，R3 写集内计数为 **`P0: 0 | P1: 0 | P2: 1 | P3: 1`**（P0/P1 清零；达到最多 3 轮上限，R3 后未再改源码）。
- 未跑全量套件、未执行任何 Git 写操作、未修改 `dry_run.py` / `drawing.py` / `prd/` / `arch/` / `drawings/` / `ledger/` / `reviews/` / `reqdiscuss/`。

## 2. 逐条步骤结果（对照 `drawings/DRW-0027.md` T03）

| 步骤 | 编号 | 意图 | 命令 | 退出码 | 结果与收据 |
|---|---|---|---|---|---|
| Step 1 | C-01 | red | `py -X utf8 -m unittest tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_at_after_registration_is_blocked -v` | 1 | **真红（AssertionError，4 个子例，非 ImportError）**；收据：`dispatch/DRW-0027/T03/run/01-red.out` |
| Step 2 | C-02 | green | `py -X utf8 -m unittest tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_at_after_registration_is_blocked -v` | 0 | **1 test OK**（含 UTC +1s/+1d、跨时区 `+08:00`/`-05:00`、亚微秒 `.0000001Z`、逗号小数 `,1Z`、`9999` 年份边界、混合多条 `at:`）；收据：`dispatch/DRW-0027/T03/run/02-c02.out` |
| Step 3 | C-03 | green（AC-197/c2 原命令） | `py -X utf8 -m unittest tests.test_drawing_relations.DryRunGate.test_dry_run_header_requires_full_hash_and_tz_at -v` | 0 | **1 test OK**（原测试一字未改，零回归）；收据：`dispatch/DRW-0027/T03/run/03-c03.out` |
| Step 4 | C-04 | green（边界与 W-08 负例） | `py -X utf8 -m unittest tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_at_before_or_equal_registration_passes tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_runner_late_after_registration_rejected -v` | 0 | **2 tests OK**（等时/早于、跨时区等价、`0001` 年份边界、非只读 runner `E_CAPABILITY`、已注册后补跑 `E_DRY_RUN_LATE`）；收据：`dispatch/DRW-0027/T03/run/04-c04.out` |

## 3. 验收证据

- **新测试模块全量**：`py -X utf8 -m unittest tests.test_dry_run_timestamp_gate -v` → **Ran 5 tests in 0.126s, OK** (`exit=0`)；收据：`dispatch/DRW-0027/T03/run/05-new-all.out`。
- **AC-197/c2 原命令复跑**：`py -X utf8 -m unittest tests.test_drawing_relations.DryRunGate.test_dry_run_header_requires_full_hash_and_tz_at -v` → **Ran 1 test in 0.057s, OK** (`exit=0`)；收据：`dispatch/DRW-0027/T03/run/03-c03.out`。
- **既有图纸相关测试模块**：
  - 最终源码快照：`tests.test_drawing_relations` + `tests.test_drawing_archive` → **Ran 51 tests in 0.856s, OK** (`exit=0`)；收据：`dispatch/DRW-0027/T03/run/06-drawing-mods.out`（注：仓库不存在 `tests/test_drawing.py`）。
  - 扩展回归（R1 修复后跑过 10 个 `test_drawing_*` 模块：`test_drawing_relations`、`test_drawing_archive`、`test_drawing_checks`、`test_drawing_contract`、`test_drawing_amend`、`test_drawing_audit`、`test_drawing_schema`、`test_drawing_lifecycle`、`test_drawing_lifecycle_e2e`、`test_drawing_registry_rebuild`）：**Ran 184 tests, OK** (`exit=0`)。
- **13 门禁（`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`）**（最终源码快照收据：`dispatch/DRW-0027/T03/run/07-gates.out` 与 `dispatch/DRW-0027/T03/run/gates.log`）：
  - **通过（10/13，`exit=0`）**：`02-prd`、`03-sources`、`04-claims`、`05-arch`、`06-milestones`、`07b-impact-cone`、`08-doctor`、`11-portability`、`11b-ledger`、`12-review-debt`。
  - **非零（3/13，`exit=2`，均来自写集外共享工作区既有/并发改动，非 T03 引入）**：
    - `07-impact exit=2`：`E_IMPACT_PRD_DRAWING drawings/DRW-0026.md`（开工前 `drawings/DRW-0026.md` 已处于未提交修改态）；
    - `09-closure exit=2`：M8 已于 seq 411 收口，当前工作区含其他任务改动导致证据摘要与历史收口事件不同；
    - `10-plan exit=2`：`E_PROGRESS_STALE: docs\PROGRESS.md`。
- **行数核对**：`src/codist/drawing_relations.py` = **398/400 行**；`tests/test_dry_run_timestamp_gate.py` = **197/200 行**。

## 4. 改动明细（只改了写集内 3 个文件）

1. **`src/codist/drawing_relations.py`**（356 → 398 行，净增 +42 行）：
   - L23：导入 `timedelta`（移除对 `astimezone` 的依赖，改纯 `timedelta` 计算 UTC 整秒）。
   - L38–L43：新增严格 ASCII ISO-8601 正则 `_ISO_AT`（接受 `[Tt ]` 分隔符、`[.,]` 任意位小数、合法偏移 `[Zz]|[+-](?:[01]\d|2[0-3]):?[0-5]\d`，拒绝非 ASCII 数字与 `+00:60` 等越界偏移）与 `_EPOCH`。
   - L46–L58：以 `_parse_at(value)` 替换 `_valid_at`，返回 `(whole_utc_seconds, stripped_frac_digits)`，避免微秒截断与 `0001`/`9999` 年份边界 `OverflowError`。
   - L61–L71：新增 `_registration_at(block, now)`，优先校验并使用显式 `now`（非法值抛 `ValueError`）；否则若块带非空 `confirmation` 则解析 `confirmation.at`，缺失或非法返回 `bad_confirmation=True` 触发 fail-closed。
   - L315–L316、L345–L360：`_check_dry_run` 新增关键字参数 `now: str | None = None`，校验所有 `at:` 行合法且不晚于 `registered_at`（违规沿用 `E_DRY_RUN_OPEN` block，不新造错误码）。
   - L384–L387、L398：`check_relations` 保持三参向后兼容并新增可选 `*, now: str | None = None`（入口提前校验显式 `now` 合法性）。
2. **`tests/test_dry_run_timestamp_gate.py`**（新建，197 行）：
   - `DryRunTimestampGate` 5 个测试方法，覆盖：① 同偏移/跨时区/亚微秒/逗号小数/`9999` 年界/混合多行 `at:` 晚于注册时刻均报 `E_DRY_RUN_OPEN` (`severity=="block"`)；② 等于/早于（含跨时区等价、逗号小数、`0001` 年界）无 `E_DRY_RUN_*` finding；③ 显式 `now` 覆盖/独立生效、非法 `now` 抛 `ValueError`、已签字但 `confirmation.at` 非法 fail-closed；④ 合法 `at` + 错误 hash、`E_DRY_RUN_MISSING`、缺/非法 `at:`、未处置缺口与已注册 DEC-08 语义零变化；⑤ `dry_run.run()` 非只读 runner 报 `E_CAPABILITY` 与已注册后补跑报 `E_DRY_RUN_LATE`。
3. **`tests/change_support.py`**（L118–L135）：
   - 新增 `_dry_run_at(block)`（复用 `codist.drawing_relations._parse_at`，当 `block.confirmation.at` 合法时对齐它，否则回退 `2026-11-05T00:00:00.000Z`），替代原先硬编码的 `2026-11-24T20:00:00+08:00`；不改任何既有断言。

## 5. 自评审计数（3 轮均已落盘）

| 轮次 | 评审文件 | 模型 | 原文计数 | 处置 |
|---|---|---|---|---|
| R1 | `dispatch/DRW-0027/T03/review-r1.md` | `gpt-6.2-astra` | `P0: 0 \| P1: 3 \| P2: 2 \| P3: 1` | 写集内 P1(1)+P2(2)+P3(1) 全修；另 2 条 P1 属 `drawing.py` / 既有测试冻结边界，登记转交督导 |
| R2 | `dispatch/DRW-0027/T03/review-r2.md` | `gpt-6.2-astra` | `P0: 0 \| P1: 1 \| P2: 2 \| P3: 0` | 写集内 P1(1)+P2(2) 全修（`re.ASCII` + 偏移范围 + 逗号小数 + `timedelta` 消除年份溢出 + `change_support` 复用 `_parse_at`） |
| R3 | `dispatch/DRW-0027/T03/review-r3.md` | `gpt-6.2-astra` | `P0: 0 \| P1: 0 \| P2: 1 \| P3: 1` | **P0/P1 清零**；达到 3 轮上限，余下 1 条 P2 + 1 条 P3 记入遗留项供督导决策 |

## 6. `git status --porcelain`（摘录：仅标注 T03 写集与并发工作区现状）

本任务写集与交付物：
- ` M src/codist/drawing_relations.py`
- ` M tests/change_support.py`
- `?? tests/test_dry_run_timestamp_gate.py`
- `?? dispatch/DRW-0027/T03/`（含 `run/01-red.out`..`07-gates.out`、`gates.log`、`review-task*.md`、`review-r{1,2,3}.md`、`report.md`）

共享工作区开工前已存在或并发任务产生的非本任务改动（T03 均未触碰）：
- ` M dispatch/DRW-0026/dry-run.md`、` M dispatch/M8/OPS-LOG.md`、` M dispatch/M9/DRAW-M9B/DRW-0026.draft.md`、` M drawings/DRW-0026.md`、` M scripts/dispatch_session.py`、` M src/codist/ledger.py`、` M src/codist/ledger_view.py`、` M tests/test_ledger_query.py`、`?? src/codist/ledger_close.py`、`?? reviews/DRW-0026.rev2.placeholder.json` 等。

## 7. 遗留项与向督导提议（`propose`）

1. **写集外夹具同步（全量套件前督导必处理，同提交 `1fe03a4e` 模式）**：以下 3 处写集外夹具仍硬写 `at: 2026-11-24T20:00:00+08:00`，晚于各自 `confirmation.at`，新门生效后会按预期被 `E_DRY_RUN_OPEN` 拦截（已单测确认 `tests.test_artifact_closure.FullStageCliTest.test_exemption_is_a_warning_and_still_registers` 会因此报 `E_DRY_RUN_OPEN`）：
   - `tests/test_artifact_closure.py:514`（对应 `confirmation.at = 2026-11-03T00:00:00.000Z`）
   - `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md:4`
   - `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md:4`
2. **R1 冻结边界项（`propose(repair)`，超出 T03 写集且触及 `drawing.py` 1519/1519 冻结上限）**：
   - **R1-F1**：`src/codist/drawing.py:199` / `119` 的 `run_attached_checks` 目前仅三参调用 `check_relations(block, findings, root)`，未把 `validate_machine(..., now=now)` 透传给关系检查器；需督导另立项扩展接线以在真实 CLI 注册入口支持显式 `--now` 覆盖 `confirmation.at`。
   - **R1-F3**：`drawing_relations._is_repo_drawing` 跳过非规范路径（`tests/test_drawing_relations.py:247,252` 已锁定该契约），而 `drawing.check_file` 允许从任意路径提交；若需在正式入口封死非规范路径注册，需在 `drawing.py` 侧另立项收敛。
3. **R3 残余小项（供督导决定是否顺手补或转债，P0/P1 已为 0）**：
   - **R3-P2**（`src/codist/drawing_relations.py:40`）：`_ISO_AT` 偏移目前要求分钟两位，不支持 ISO-8601 纯小时偏移如 `+08`（若后续需支持，将 `:?[0-5]\d` 改为 `(?:(?::)?[0-5]\d)?` 并补测试即可）。
   - **R3-P3**（`tests/test_dry_run_timestamp_gate.py:133`）：非法 `confirmation.at` 用例里干跑时间使用了次日 `2026-11-06`，建议后续改为前一日 `2026-11-04` 以进一步隔离「非法 `confirmation.at`」与「干跑晚到」两条路径。
4. **共享工作区门禁**：`07-impact` / `09-closure` / `10-plan` 的非零退出由工作区既有/并发修改（`drawings/DRW-0026.md`、`docs/PROGRESS.md`）导致，待督导在干净基线上统一复跑全量套件与 13 门禁验收。
