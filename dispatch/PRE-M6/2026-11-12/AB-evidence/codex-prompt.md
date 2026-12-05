# 只读评审：PRE-M6 A+B（@7 三条新判据 + skill 教学）

你在 `F:\codist` 做只读评审。**不要运行测试套件**（`py -m unittest discover ...` 会跑约 6 分钟并可能挂住）；
可以读代码、读测试、读文档，必要时只运行单文件/单函数的极小探针（可选，不要求）。

## 本轮改了什么

1. `src/codist/drawing_checks.py`：`@7` 起新增三条判据（`_needs_v7` 门控，沿用 `add()` / `drawing_finding`）：
   - `E_STEP_RED_NOT_TEST`：`intent=red` 的 `run.cmd` 必须含 `-m unittest` 或 `tests/`/`tests.` 探针，
     `expect` 必须含 `AssertionError` / `assert` / `test_*` 之一；path 指到该步 `run`。
   - `check_wiring_negative_codes`：`negative.error_code` 必填且在 `DRAWING_CODES` 闭集内
     （`E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN`）；
     同一张图内两条 `to` 不同的 wiring 复用完全相同的 `negative.cmd` → `W_WIRING_NEGATIVE_REUSED`（warn）；
     `negative_case` 含「同一条命令」或 `shared-by-design` 消警告。
   - `check_ac_case_coverage`：任务 `traces.ac_refs` 的每个 `verify.kind=cases` AC 的每个 `cases[].id`，
     必须被**该任务某步** `expect` 以 `AC-149/c2`（或空格分隔、大小写不敏感）点名 →
     `E_AC_CASE_UNPROVEN`；反向点名别的任务的/不存在的 case → `E_STEP_CASE_UNKNOWN`；
     `verify.kind=manual` 整条跳过。
2. `src/codist/drawing_codes.py` + `docs/DRAWING-CODES.md` §8.22：六个新码（含 fix 与归属）。
3. `docs/capability-baseline.json`：登记六个新码（354 条）；`tests/test_code_capability_trace.py`
   的冻结摘要与 `tests/test_capability_claim_binding.py` 的计数随之更新。
4. `tests/test_m5c_rules.py`：新类 `StepEvidenceContract`（14 条），每条判据都有正反例 + `@6` 不判。
5. `tests/drawing_support.py` / `tests/change_support.py` / `tests/test_m5b_checks.py`：`@7` 夹具补
   `error_code`，并让不同 `to` 用能区分的 `negative.cmd`。
6. `tests/fixtures/{amend-cycle,multi-drawing,scope-change,skip-resume,task-freeze}`：用
   `dispatch/M3/B4/build-fixtures.py` 按更新后的 support 重新生成（119 个文件）。
7. `tests/test_next_stage.py`：M5C 收口后真实根已进入 M6（`DRW-0016/T01`），把过期的真实根断言从
   M5C/DRW-0018 更新为 M6/DRW-0016。
8. `skills/codist-flow/SKILL.md` 阶段 4：补「写证据：red / wiring 负例 / case 点名（@7 起）」一小节
   + 一段正例 + 一段反例。

## 请回答（按题号，给严重度 P0/P1/P2/P3 + 文件:行 + 具体证据）

① 三条判据是否**只对 `@7` 生效**、有没有误伤 `@6` 或 `@1–@5`？重点看：
   - 是否有任何路径把新判据跑到 `version < 7`；
   - `@7` 的正例（`tests/test_m5b_checks.py` 的 `_clean_at7_block`、重新生成的 fixtures）是否真的不被误伤；
   - `docs/DRAWING-CODES.md` / `DRAWING_CODES` 的新码是否只在 @7 emit。

② 判据有没有「写法对但语义空」的漏洞？例如：
   - `red` 写 `{python} -m unittest tests.nonexistent` 也能过？
   - `negative.error_code` 写一个码表里的码、但 `negative.cmd` 根本不返回它，能过？
   - `expect` 里写 `AC-149/c1` 但该步 `run.cmd` 根本不执行这条 case，能过？
   如果这些是**形式约束**（本轮只要求形式），请在评审里明确说清；并检查码表 fix 文案有没有把
   「只约束形式」写进去。不要要求本轮实现语义执行（收口执行是 `codist.closure` 的职责）。

③ 新增测试能否在**回退实现**后变红？逐条检查 `tests/test_m5c_rules.py::StepEvidenceContract`：
   每个 case 的断言是否真的依赖新代码（而不是因为别的 finding 偶然通过），尤其：
   - 删掉 `_check_red_is_test` 调用 / `check_wiring_negative_codes` / `check_ac_case_coverage` 后，
     哪些测试会红、哪些不会；
   - `@6` 不判的测试是否真的会因「门控被删」而红。

④ `skills/codist-flow/SKILL.md` 的正例/反例是否与判据一致？逐字检查：
   - 正例的 red 命令/`expect` 能否过 `E_STEP_RED_NOT_TEST`（也看 `E_STEP_INTENT` 的 `expect` 可观察 token）；
   - 反例是否真的会红、红在哪个码；
   - prose 里说的 `E_*` 码名/触发条件是否与实现一致（含 `E_AC_CASE_UNPROVEN` 的 `/` 与空格分隔）。

## 输出

- 先给结论（是否有 P0/P1/P2），再逐题列 finding；P3 也列出但可简短。
- 不要改文件、不要 `git commit`、不要运行全量测试。
