STATUS: done

# RUN9-P2B：评审目标版本按图内声明定位 + 三条 skill 教学

## 结论

- RUN9-P2-04…07 四条**非作者** P2 已逐条处置；自评审三轮：r1 `0/0/3/0` → r2 `0/0/0/1` → r3 `0/0/0/0`。
- 测试：`01` 10 tests OK；`02` 60 tests OK；`03` `doctor --skills` 退出 0；`04` **2963 tests，failures=2，errors=0**。
- `04` 的 2 条红**不是本轮代码回归**：
  1. `test_portability`：仓库已有的 `run/00-baseline-unittest-all.out` 是 UTF-16LE（`FF FE` 开头，非本轮生成），`portability --all` 按 `git ls-files` 读到它后报“不是 UTF-8”；本轮没有改这个文件。
  2. `test_t12fix2_write_isolation`：`reviews/P2-DEBT.json` 里 RUN9-P2-04…07 等 P2 债尚未关闭，里程碑检查按设计拒绝；债由督导关闭，worker 不碰 `reviews/`。
- 范围：只改 `src/codist/review_model.py`、`src/codist/review.py`（仅 `input.artifact.rev` 写入口）、`tests/test_review_model*.py`、`skills/codist-review|drawing|flow/SKILL.md`；另按本轮要求写 `dispatch/RUN9-P2B/` 下的评审题、评审产物、证据与回执。**没 Git**。

## 逐条处置

### RUN9-P2-04：目标版本按图内声明定位

- 工作稿（路径无 `.revN`）先读自身机器块：drawing 用 `drawing_id`、prd 用 `prd_id`、arch 用 `arch_id`，再加 `revision`；**以声明版本为目标**。实现见 `review_model.py:158` `_machine_block`、`:193` `_declared_revision`、`:272` `_resolve_target`。
- 读不到声明才回落「最新已注册 + 1」，并在 `axes()` 返回 `revision_source` / `declared_revision`（`evidence` 同名键）标出来源；报告 `input.artifact.rev` 取 `axes()` 的 `revision`。实现见 `review_model.py:479` `axes`、`review.py:928` 与 `:944`。
- 冲突拒绝：声明版本已注册但工作稿内容哈希与注册哈希不同 → `E_REVIEW_RECORD_STALE`（`review_model.py:245` `_reject_rewritten`，文案要求“先升 revision”，并说明是“已注册版本的改动副本”）。没有静默当成下一版。没有新增 `E_TARGET_REVISION_CONFLICT`（未在既有码表登记），按任务允许使用现有闭集里语义最近的码；该码同时在 `review_schema.CODES` 里，`_run_report` 能原样转成 finding。
- 按“一个事实一个权威”复用既有哈希口径：drawing `declarations.drawing_hash`、prd `canonical.prd_hash`、arch `arch_schema.content_digest`（`review_model.py:206` `_draft_hash`）；已注册哈希走 `review_store.registered_content_hash`（`:230` `_registered_hash`）。

### RUN9-P2-05：`codist-review` 的四问与 N4

- `skills/codist-review/SKILL.md:44` 新增「图纸四问」：四题号逐字为 `drawing-four#1`…`drawing-four#4`，题面/固定码与 `review_rubric.py` 的 `DRAWING_QUESTIONS`（约 424 行）一致；`questions` 以题号建对象，`verdict` 只能是 `clear|finding`，`verdict=finding` 必须在 `findings[]` 带该题固定码。
- 第 2 问要求 `wiring`；第 4 问要求 `tasks`（任务 id 顺序）并写出单任务预算判断（机器只校验 `tasks` 非空，`budget` 是同一答案里人读文字，不冒充 schema 字段）。
- `skills/codist-review/SKILL.md:81` 明确 N4 只判声明完整性与可解析性；给出声明层正例与“要求运行证据”反例（`findings[].requires`/任一题 `requires` 写 `ast`/`runtime`，或 `message` 出现“AST 解析/运行证据/运行结果”即 `E_RUBRIC_DRAWING_N4_EVIDENCE`）。

### RUN9-P2-06：`@7` checklist 与步骤命令解析

- `skills/codist-drawing/SKILL.md:48` 与 `skills/codist-flow/SKILL.md:150` 补八问：`declarations.checklist` 固定 8 个 `{"q","ref"}` 对象、顺序即位置，`q` 逐字是 `checklist.py` 的 `QUESTIONS`（属主/错误码/顺序/幂等/锁/配置/确定性/证据）；`ref` 必须落在本图 scope 的 REQ/AC 或本图 DEC-nn；缺项/空答案/顺序错 `E_CHECKLIST_MISSING`，悬空 `E_CHECKLIST_DANGLING`，第九项 `E_FIELD_OUT_OF_RANGE`。
- `skills/codist-drawing/SKILL.md:77` 与 `skills/codist-flow/SKILL.md:158` 补步骤命令解析范围：入口 `invoke` 同签名、声明模块名、运行器白名单（目前只有 `unittest`），否则 `E_STEP_CMD_UNRESOLVED`；`{python} -m compileall tests` 被拒是**合同正确**，并给出合法的 `-m unittest` scaffold red/green 示例（red 的 `expect` 点名 `test_import` 断言、green 同命令转 0）。
- `codist-flow` 的既有假命令 `codist.ledger append --dry-run --event …` 已替换为真实存在的 stdlib CLI 负例；`"schema": "codist/…"` 内联契约示例已改成文字表述。`tests/test_review_model.py:296` 新增 `FlowSkillContract`，单独锁它的“一次只加载一片”、真实 parser 命令与无契约正文。

### RUN9-P2-07：`records=ok` 边界

- `skills/codist-review/SKILL.md:21` 改成准确边界：`review check` 只扫描已有文件；`*.placeholder.json` 走占位专用校验；带 `codist/review@2` 的 `*.report.md` / `*.review.json` 走 `validate_report` 形状校验；其它匹配 `--type` 的 `*.review.json` 只做部分 artifact 检查；**不要求存在记录，空集合也回 `records=ok`（exit 0）**；不核完整 @2 放行依据、字节绑定、coverage 完整性、四问或放行结论。
- 已删除错误的“RUN9 agent 把它当成评审过了”归因。

## 测试与证据

`dispatch/RUN9-P2B/run/`（`.final` 是 r3 后的最终证据；`.real` 是 r1 前的中间证据，保留未改）：

| 命令 | 退出 | 输出 | 计数 |
|---|---:|---|---|
| `py -m unittest tests.test_review_model -v` | 0 | `run/01-target-rev.final.out` | Ran 10 tests，OK |
| `py -m unittest tests.test_skills_inventory -v` | 0 | `run/02-skills.final.out` | Ran 60 tests，OK |
| `py -m codist.doctor --skills` | 0 | `run/03-doctor-skills.final.out` | 五片+路由，32 条 `{python} -m codist.*` 全支持 |
| `py -m unittest discover -s tests -t .` | 1 | `run/04-unittest-all.final.out` | Ran 2963 tests，failures=2，errors=0 |

`run/gates.log`：11 条非 `ANNOTATION` 记录的输出文件都存在且 SHA-256 一致（本机复核）。前 3 条是包装脚本错误（把命令名也传给了 `py`，exit=2），其 `.out` 字节保留未改写并已用 `ANNOTATION` 说明；有效证据是 `.real` / `.final` 行与 `04-final`。

## 评审计数

| 轮次 | 文件 | P0/P1/P2/P3 | 结果 |
|---|---|---|---|
| r1 | `dispatch/RUN9-P2B/codex-r1.md` | 0/0/3/0 | 3 条 P2：锚点格式、flow 门禁、缺 c5 分支 |
| r2 | `dispatch/RUN9-P2B/codex-r2.md` | 0/0/0/1 | 3 条 P2 全关；新增 1 条 P3（c5 注释） |
| r3 | `dispatch/RUN9-P2B/codex-r3.md` | 0/0/0/0 | P3 关闭，无新问题 |

## 全量套件的两条红（如实记录，未改）

1. `tests/test_portability.py:66`：`file is not valid UTF-8: run/00-baseline-unittest-all.out`。该文件是仓库已有的 FIX-P2A 改动前基线（根 `run/gates.log:9` 的 `ANNOTATION` 可对照），18656 字节、`FF FE` 开头（UTF-16LE）；本轮没有改它，也不属于本轮允许写的范围。
2. `tests/test_t12fix2_write_isolation.py:460`：输出 `E_MILESTONE_NOT_READY`，逐条点名 `RUN9-P2-04`…`RUN9-P2-07` 与 `HIST-P2-01` 未关；这是 `reviews/P2-DEBT.json` 的债门，按硬规矩 6 由督导关闭，worker 不碰 `reviews/`。

## 已知边界（不声称）

- `run/gates.log` 的文件级事实（`.out` 存在 + sha256 一致）只证明字节一致，**不证明**每条都来自同一次调用、也不证明 `gates.log` 只由工具写入且之后只追加（F1–F4）。本轮不声称这些。
- 派工基线 `dispatch/RUN9-P2B/run/baseline.md` 只证明派工时 `report.md` / `blocked.md` / `codex-r*.md` 不存在；不证明之后没有短暂写过。
- 未跑 Git；范围判断只按文件与源码合同事实。

## 没碰

- 没写 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；没改 `reviews/P2-DEBT.json`；没 Git。
