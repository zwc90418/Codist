# 只读复审 r2：RUN9-P2-04…07（针对 r1 的 3 条 P2）

你只读复审，**不要运行测试套件、不要修改文件、不要 Git**。仓库根 `F:\codist`。
r1 结论在 `dispatch/RUN9-P2B/codex-r1.md`：**P0=0、P1=0、P2=3、P3=0**。本轮只核这三条是否关闭，
以及修复有没有引入新问题。

## r1 的 3 条 P2 与处置

### P2-1：四问示例的锚点格式不合法

- r1 指出 `skills/codist-review/SKILL.md` 的四问骨架写了
  `reqdiscuss/codist/2026-11-11-m6-review#03`，而 `review_rubric._ANCHOR` 只接受
  `<项目>/<文件>#NN`（一个斜杠）。
- 已改成 `codist/2026-11-11-m6-review#03`。请用 `src/codist/review_rubric.py` 的
  `parse_evidence` 口径复核：该骨架里的每条 `evidence` 都应能解析出 anchor/REQ/AC/task，
  `invalid` 为空。

### P2-2：`codist-flow` 的门禁与命令

- 已加“**一次只加载一片**”短语；已把 3 处 `"schema": "codist/…"` 改写成
  “机器块 schema 是 `codist/…`”（不再命中 doctor 的契约-body 正则）；
- 已把不存在的 `{python} -m codist.ledger append --dry-run --event bad.json` 换成真实存在的
  stdlib CLI 负例 `{python} -m json.tool bad.json`；`setup` 占位命令也换成
  `{python} -m json.tool tests/fixtures/setup.json`，避免在 JSON 字符串里出现
  无法被 doctor 词法解析的 `{python} -m codist.*`；
- 新增 `tests/test_review_model.py::FlowSkillContract`：锁“一次只加载一片”、
  flow 的每条 `{python} -m codist.*` 都过真实 parser、flow 不复制契约正文，并断言
  `codist-flow` 不在 `doctor.SKILL_SLICES` 里。
- **关于 353 行**：`codist-flow` 是遗留的全链教程，不是 REQ-30 的五片 slice。
  `src/codist/doctor.py` 的 `SKILL_SLICES`（约 383 行）只列 requirements/prd/drawing/
  review/supervisor 五片；`dispatch/DRW-0019/T03/report.md:98` 明确写
  “codist-flow（旧教程，310 行）未改；它不属于 REQ-30 的五片”。因此 `doctor.check_skills`
  的 `SLICE_MAX_LINES=200` 与“五片不复制契约正文”判据并不套用到它；本轮只要求它的命令
  真实、教学不漂。请判断这个豁免是否成立；若不成立，请明确指出应套用哪条已登记规则，
  而不是只按五片上限判。

### P2-3：目标版本测试缺“已注册 rev1 + 同内容”成功分支

- 新增 `tests/test_review_model.py::TargetRevisionFromDeclaration.test_c5_registered_rev1_unchanged_stays_baseline`：
  夹具注册 rev1、工作稿声明 rev1 且内容哈希等于注册哈希，断言 target 1、previous []、
  mode baseline、`revision_source=declared`；并直接调 `review._run_report` 断言报告
  `input.artifact.rev == 1`。
- 请确认该分支不是“对已注册工作稿一律拒绝”，并确认 `tests/test_review_model.py` 的
  10 条测试没有削弱既有 `tests/test_m6_review.py::ReviewAxes` 的断言。

## 还要核的既有面（防止修复回归）

- `review_model._resolve_target` / `_reject_rewritten` / `_draft_hash`：
  声明已注册且内容不同 → `E_REVIEW_RECORD_STALE`，文案包含“改动副本”“升 revision”；
  不得静默推到下一版。`axes()` 的 `revision_source`/`declared_revision` 与
  `review.py` 的 `input.artifact.rev` 一致。
- `skills/codist-review/SKILL.md` 的 `records=ok` 边界仍准确（只扫描已有文件、
  placeholder 专用校验、@2 形状、历史 `.review.json` 部分检查、空集合也 ok、
  不核完整 @2/字节绑定/coverage/四问/放行结论），且没有 RUN9 错误归因。
- `skills/codist-drawing/SKILL.md` 与 `skills/codist-flow/SKILL.md` 的 checklist 固定八问、
  命令解析范围、`compileall` 拒绝说明与 scaffold unittest 示例仍在，
  且 `q` 名与 `src/codist/checklist.py::QUESTIONS` 逐字一致。

## 证据

- 先读代码/文档本身；`dispatch/RUN9-P2B/run/01-target-rev.real.out` 是 r1 时的测试输出，
  可能尚未包含 c5/FlowSkillContract 的最新结果；最终证据会另行重跑并追加 gates.log。
- 不要运行测试套件；只按文件事实和源码合同判断。

## 输出

按 P0/P1/P2/P3 分级，逐条给 `file:line`；最后给出 `P0=<n>、P1=<n>、P2=<n>、P3=<n>`。
若三条 P2 都关闭且无新问题，明确写 0/0/0/0。
