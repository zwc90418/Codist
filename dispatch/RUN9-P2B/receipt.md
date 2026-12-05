# RUN9-P2B 收据

## 改动清单（只列本轮改的文件）

| 文件 | 位置 | 改动 |
|---|---|---|
| `src/codist/review_model.py` | `:40` | `CODES` 增加已登记码 `E_REVIEW_RECORD_STALE`（目标版本冲突用） |
| 同上 | `:158` `_machine_block` | 读工作稿机器块；drawing/prd/arch 分别复用 `drawing_parse` / `prd_parse` / `arch_schema` |
| 同上 | `:193` `_declared_revision` | 取 `drawing_id|prd_id|arch_id` + `revision`；id 不符/非法版本返回 `None` |
| 同上 | `:206` `_draft_hash` | 工作稿内容哈希，与注册表同口径（drawing/prd/arch） |
| 同上 | `:230` `_registered_hash` | 已注册版本内容哈希；读不到就拒，不把“核不了”当“一致” |
| 同上 | `:245` `_reject_rewritten` | 声明版本已注册且内容不同 → `E_REVIEW_RECORD_STALE`，文案要求先升 revision |
| 同上 | `:272` `_resolve_target` | 快照 / 声明 / 回落三来源 + 目标版本 |
| 同上 | `:321` `previous_revisions`、`:354` `target_revision` | 工作稿以声明版本为准；读不到才回落最新+1 |
| 同上 | `:479` `axes` | 统一算目标、`previous_revisions`、`mode`；返回 `revision_source` / `declared_revision`（`evidence` 同名键） |
| `src/codist/review.py` | `:928`、`:944` | 报告 `input.artifact.rev` 用本次 `axes()` 定位到的 `resolved_revision`（唯一 rev 写入口） |
| `tests/test_review_model.py` | `:56` `TargetRevisionFromDeclaration` | c1 rev1 工作稿 → 1/baseline；c2 rev2 候选 → 2/delta；c3 已注册 rev1 改内容 → 拒；c4 读不到声明 → 回落并标来源；c5 已注册 rev1 同内容 → 1/baseline 且报告 rev=1 |
| 同上 | `:247` `DeclarationPerKind` | PRD / ARCH 也按各自机器块声明定位 |
| 同上 | `:296` `FlowSkillContract` | `codist-flow` 的“一次只加载一片”、真实 parser 命令、无契约正文；并锁它不在五片 `SKILL_SLICES` |
| `skills/codist-review/SKILL.md` | `:21` | 改写 `records=ok` 边界（只扫已有文件、空集合也 ok、不核放行依据），删除错误 RUN9 归因 |
| 同上 | `:44` | 新增图纸四问骨架：题号/题面/固定码/`clear|finding`/`wiring`/`tasks`+预算/N4 正反例 |
| `skills/codist-drawing/SKILL.md` | `:48` | 新增八问 `declarations.checklist[{q,ref}]` 固定顺序形状与码 |
| 同上 | `:77` | 新增步骤命令解析范围、`compileall` 合同拒绝说明、scaffold unittest red/green |
| `skills/codist-flow/SKILL.md` | `:11` | 补“一次只加载一片”；说明它是遗留全链教程、不在五片 slice |
| 同上 | `:150` | 新增八问 checklist 与步骤命令解析范围（与 drawing 片一致，指向该片取完整示例） |
| 同上 | `:288` | 去掉 `"kind":` 契约正文示例；`setup`/负例命令改为真实 stdlib CLI，避免假命令 |

## 逐条对 RUN9-P2-04…07

| 债 | 处置 | 实现/证据 |
|---|---|---|
| RUN9-P2-04 | 工作稿按图内 `revision` 定位；冲突拒绝；报告 rev 用实际定位值 | `review_model.py:272`、`:479`；`review.py:928/:944`；`tests/test_review_model.py:59/81/107/163/182` |
| RUN9-P2-05 | 四问题面/键/`verdict`/`wiring`/`tasks`+预算/N4 正反例 | `skills/codist-review/SKILL.md:44`、`:81` |
| RUN9-P2-06 | 八问固定顺序、命令解析范围、`compileall` 合同拒绝、scaffold unittest | `skills/codist-drawing/SKILL.md:48`、`:77`；`skills/codist-flow/SKILL.md:150`；`tests/test_review_model.py:296` |
| RUN9-P2-07 | `records=ok` 扫描边界与空集合行为；删除 RUN9 错误归因 | `skills/codist-review/SKILL.md:21` |

## 测试计数（最终证据）

| 命令 | 退出 | 输出 | 计数 |
|---|---:|---|---|
| `py -m unittest tests.test_review_model -v` | 0 | `dispatch/RUN9-P2B/run/01-target-rev.final.out` | `Ran 10 tests` / `OK` |
| `py -m unittest tests.test_skills_inventory -v` | 0 | `dispatch/RUN9-P2B/run/02-skills.final.out` | `Ran 60 tests` / `OK` |
| `py -m codist.doctor --skills` | 0 | `dispatch/RUN9-P2B/run/03-doctor-skills.final.out` | 五片+路由；`32 条 {python} -m codist.*` 全支持 |
| `py -m unittest discover -s tests -t .` | 1 | `dispatch/RUN9-P2B/run/04-unittest-all.final.out` | `Ran 2963 tests` / `failures=2` / `errors=0` |

全量套件两条红：
1. `tests/test_portability.py:66`：`run/00-baseline-unittest-all.out` 是仓库已有的 UTF-16LE 基线（18656 字节，`FF FE` 开头），非本轮生成，未改。
2. `tests/test_t12fix2_write_isolation.py:460`：`E_MILESTONE_NOT_READY` 点名 `RUN9-P2-04…07` 与 `HIST-P2-01` 未关；`reviews/P2-DEBT.json` 由督导关闭，worker 不碰。

## 评审计数（与落盘文件逐字一致）

| 轮次 | 文件 | 计数 |
|---|---|---|
| r1 | `dispatch/RUN9-P2B/codex-r1.md` | `P0=0、P1=0、P2=3、P3=0` |
| r2 | `dispatch/RUN9-P2B/codex-r2.md` | `P0=0、P1=0、P2=0、P3=1` |
| r3 | `dispatch/RUN9-P2B/codex-r3.md` | `P0=0、P1=0、P2=0、P3=0（0/0/0/0）` |

## 证据与流程

- `dispatch/RUN9-P2B/run/gates.log`：11 条非 `ANNOTATION` 行，输出文件存在且 SHA-256 一致（本机复核）。前 3 条是包装脚本错误（命令名也传给了 `py`），exit=2；`.out` 字节保留、未改写，已追加 `ANNOTATION` 说明。有效证据为 `.real` / `.final` 行与 `04-final`。
- `gates.log` 由 cp936 转为 UTF-8，仅编码变化、行内容未改；已追加 `ANNOTATION` 说明。
- 未声称 F1–F4：文件级事实不能证明“同一次调用 / 只由工具写入且之后只追加”，见 `docs/DISPATCH-TEMPLATE.md` 的边界说明。

## 没碰

- 没写 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`。
- 没改 `reviews/P2-DEBT.json`。
- **没 Git**：没有提交、checkout、reset、clean 或任何 Git 写操作。
