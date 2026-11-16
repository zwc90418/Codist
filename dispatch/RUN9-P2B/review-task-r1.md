# 只读复审：RUN9-P2-04…07 的四条非作者 P2

你只读复审下面这轮施工，**不要运行测试套件、不要修改任何文件、不要 Git**。仓库根是
`F:\codist`。被复审的改动只在：

- `src/codist/review_model.py`
- `src/codist/review.py`（只允许 `input.artifact.rev` 写入口）
- `tests/test_review_model*.py`
- `skills/codist-review/SKILL.md`、`skills/codist-drawing/SKILL.md`、`skills/codist-flow/SKILL.md`

其余目录（`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`）不应有本轮改动。

## 背景（权威原文）

`dispatch/RUN9/codex-r1.md` 第 48–79 行登记了 4 条维护者 P2：

- **RUN9-P2-04**：`review_model.py` 旧行为把无 `.revN` 的工作稿一律当“最新已注册 + 1”；
  一次声明 `revision: 1` 的 rev1 工作稿会被推成 rev2/delta，`review.py` 又把推导版本写进
  `input.artifact.rev`。
- **RUN9-P2-05**：`codist-review` skill 缺图纸四问的题面/键/`verdict`/`wiring`/`tasks`/N4 边界。
- **RUN9-P2-06**：`codist-drawing`/`codist-flow` skill 缺 `@7` 的
  `declarations.checklist[{q,ref}]` 固定顺序、步骤命令解析范围、合法 scaffold unittest 示例。
- **RUN9-P2-07**：`codist-review` skill 把 `review check` 的 `records=ok` 边界写宽，并错写成
  “RUN9 agent 把它当成评审过了”。

## 请逐项核对

1. **目标版本定位（P2-04）**
   - `review_model.target_revision` / `previous_revisions` 对工作稿是否先读图内机器块声明
     （`drawing_id|prd_id|arch_id` + `revision`），以声明版本为目标；读不到声明才回落
     “最新已注册 + 1”，并在 `axes()` 里用 `revision_source` / `declared_revision`
     （`evidence` 同名键）可复核地标出。
   - 声明版本已注册且工作稿内容哈希与该版本注册哈希不同 → 是否**拒绝**（用既有闭集码，
     当前实现是 `E_REVIEW_RECORD_STALE`），错误文案是否明确要求“先升 revision”，
     且没有静默当成下一版。核对 `_registered_hash` / `_draft_hash` / `_reject_rewritten`。
   - `axes()` 的 `revision`、`previous_revisions`、`mode` 是否与声明一致；`review.py`
     写报告 `input.artifact.rev` 是否用**本次实际定位到**的版本（不是另一套推导）。
   - `tests/test_review_model.py` 是否覆盖：① rev1 工作稿 → target 1 / baseline；
     ② 最新注册 rev1 + 声明 rev2 → target 2 / delta；③ 已注册 rev1 改内容后声明 rev1 → 拒绝；
     并检查有没有为了让实现变绿而删改既有断言（既有 `tests/test_m6_review.py::ReviewAxes`
     必须仍然成立）。

2. **`codist-review` 的四问与 N4（P2-05）**
   - 四问题号是否逐字是 `drawing-four#1`…`drawing-four#4`，题面是否与
     `src/codist/review_rubric.py` 的 `DRAWING_QUESTIONS`（约 424 行）一致；
   - 是否教了 `rubric.questions` 以题号建对象、`verdict` 只能是 `clear|finding`、
     `verdict=finding` 必须在报告 `findings[]` 带该题固定码；
   - 第 2 问是否要求 `wiring`，第 4 问是否要求 `tasks` 且写出单任务预算判断；
   - N4 是否明确只判声明完整性与可解析性，并给出正例/反例（`requires=ast|runtime` 或
     “运行证据”措辞会被 `E_RUBRIC_DRAWING_N4_EVIDENCE` 拒）。
   - 示例 JSON 的字段名必须与 `review_rubric.py` 的实际校验逐字一致（`verdict` /
     `evidence` / `wiring` / `tasks`）；不要接受编造的必填字段。

3. **`records=ok` 边界（P2-07）**
   - 对照 `src/codist/review.py` 的 `command_check` / `_record_findings` / `_report_findings`
     （约 1016–1146 行）：skill 是否准确写出“只扫描已有文件、placeholder 专用校验、
     匹配类型的 `.review.json` 只做部分 artifact 检查、空集合也可能 `records=ok`、
     不核完整 @2/字节绑定/coverage/四问/放行结论”；
   - 是否删掉了错误的“RUN9 agent 把它当成评审过了”归因。

4. **`@7` checklist 与命令解析（P2-06）**
   - checklist 是否写成固定 8 个 `{"q","ref"}` 对象的数组，`q` 是否逐字是
     `src/codist/checklist.py` 的 `QUESTIONS`：属主/错误码/顺序/幂等/锁/配置/确定性/证据；
     是否说明顺序参与判定、`ref` 必须落在本图 scope 的 REQ/AC 或本图 DEC-nn、第九项拒绝；
   - 步骤命令解析范围是否与 `src/codist/drawing_selfproof.py` 的 `_resolves` /
     `RUNNER_WHITELIST` 一致（入口 invoke/e2e、声明模块、`unittest` 白名单）；
   - 是否明确 `{python} -m compileall tests` 被 `E_STEP_CMD_UNRESOLVED` 拒是**合同正确**，
     并给出合法的 scaffold unittest red/green 示例（命令是 `-m unittest`、`expect` 点名断言）。
   - `skills/codist-drawing/SKILL.md` 与 `skills/codist-flow/SKILL.md` 都要有对应教学。

5. **skill 机器门禁**
   - 用 `src/codist/doctor.py` 的规则核对：skill 不复制契约正文（无字段表/码表行/
     `"schema": "codist/` 机器块）、每片 `<=200` 行、保留“一次只加载一片”、
     `{python} -m codist.*` 命令都被真实 parser 支持。可以读
     `dispatch/RUN9-P2B/run/02-skills.real.out` 与 `03-doctor-skills.real.out` 的原始输出，
     但不要重新跑测试套件。

6. **证据与范围**
   - `dispatch/RUN9-P2B/run/01-target-rev.real.out`、`02-skills.real.out`、
     `03-doctor-skills.real.out`、`04-unittest-all.out` 是否存在；`run/gates.log` 的非
     `ANNOTATION` 行 `out=` 文件是否存在且 sha256 一致。
   - 注意 `run/gates.log` 前 3 行是一次包装脚本错误（把命令名也传给了 `py`，exit=2），
     其 `.out` 字节保留未改写；有效证据是带 `.real` 的 3 行与 `04` 行。请判断这种处置
     是否违反“旧行不得改写 / 只许工具追加”，还是可以接受并需要注明。
   - 检查改过的文件之外没有本轮改动；**不要 Git**，只按文件事实判断。

## 输出

按 P0/P1/P2/P3 分级，逐条给 `file:line` 或证据路径；最后给出
`P0=<n>、P1=<n>、P2=<n>、P3=<n>` 的计数。若没有发现问题，明确写 0/0/0/0。
