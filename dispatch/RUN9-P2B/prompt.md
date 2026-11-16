# P2 清账 B：评审目标版本按图内声明定位 + 三条 skill 教学补齐

你是本仓施工 worker。本轮只做 `dispatch/RUN9/codex-r1.md` 里被登记为
`reviews/P2-DEBT.json` 的 4 条**非作者** P2（RUN9-P2-04…07），不碰 `prd/`、`arch/`、
`drawings/`、`ledger/`、`reviews/`，不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实（原文在 `dispatch/RUN9/codex-r1.md` 第 48–79 行，逐条读）

- **RUN9-P2-04（工具）**：`src/codist/review_model.py:186` 与 `:190` 把「没有 `.revN` 的工作稿路径」
  一律按「最新已注册版本 + 1」定位目标版本。结果：一份声明 `revision: 1` 的 rev1 工作稿被当成
  rev2/delta，`src/codist/review.py:937` 又把推导版本写进报告 `input.artifact.rev`。
  影响：评审目标版本与 baseline/delta 选择可能与被读内容错位。
- **RUN9-P2-05（skill）**：`skills/codist-review/SKILL.md:30` 附近的四问教学缺四问题面
  （`drawing-four#1..#4`）、`questions` 以题号建对象 + `verdict=clear|finding`、第 2 问必须有
  `wiring`、第 4 问必须有 `tasks` 与预算判断、N4 只判声明完整性/可解析性。权威在
  `src/codist/review_rubric.py:424/1571/1610`。
- **RUN9-P2-06（skill）**：`skills/codist-drawing/SKILL.md:37`、`skills/codist-flow/SKILL.md:129`
  缺 @7 的 `checklist[{q,ref}]` **固定顺序**形状与「步骤命令须落在入口/声明模块/允许运行器范围」
  的解析范围规则；缺一个合法 scaffold unittest 示例（`compileall` 被拒是合同正确，不是误判）。
- **RUN9-P2-07（skill）**：`skills/codist-review/SKILL.md:21` 把 `records=ok` 的边界写宽了，
  且错写成「RUN9 agent 把它当成评审过了」。真实边界（`src/codist/review.py:1032` 附近）：
  只扫描已有文件，placeholder 走专门校验，匹配类型的 `.review.json` 只做部分 artifact 检查；
  不要求存在记录，空集合也可能 ok；不核完整 @2、字节绑定、coverage、四问或放行结论。

## 要做的事

### A. 目标版本按图内声明定位（RUN9-P2-04）

- `review_model.target_revision` / `previous_revisions`：工作稿（路径无 `.revN`）先读文件里的
  机器块声明（drawing / prd / arch 各自的 `drawing_id|prd_id|arch_id` + `revision`），
  **以声明版本为目标**；读不到声明时才退回「最新已注册 + 1」并在报告里可复核地标出来。
- **冲突必须拒绝**：声明版本已注册且文件内容哈希与该版本注册哈希不同 → 明确错误
  （如 `E_TARGET_REVISION_CONFLICT` 或现有闭集里语义最近者），提示「评审对象是已注册版本的
  改动副本，必须先升 revision」；不许静默当成下一版。
- `review.py:937` 写进报告 `input.artifact.rev` 的必须是**这次实际定位到的版本**。
- 测试：`tests/test_review_model.py`（或既有 axes 测试模块）补三类用例——
  ① rev1 工作稿 → target 1 / baseline；② rev2 候选（最新注册 rev1）→ target 2 / delta；
  ③ 已注册 rev1 被改内容后声明 rev1 → 拒绝。

### B. 三条 skill 教学（RUN9-P2-05/06/07）

- 只改 `skills/codist-review/SKILL.md`、`skills/codist-drawing/SKILL.md`、
  `skills/codist-flow/SKILL.md`（需要时含其引用的小节），按上面「事实」逐条补齐与更正；
- P2-07 必须删掉错误的 RUN9 归因，写出扫描边界与空集合行为；
- 四问骨架、@7 checklist 样例都必须是**可直接照抄**的 JSON/命令，并与 `review_rubric.py`、
  `drawing_schema.py` 的真实字段名逐字一致（写完用 grep 对照源码核对）。
- `tests/test_skills_inventory.py` 与 `py -m codist.doctor --skills` 必须保持绿：skill 里出现的
  每条命令都得是真实存在的入口。

## 硬规矩（违反任何一条本轮作废）

1. **只在范围内工作**：只写 `src/codist/review_model.py`、`src/codist/review.py`（仅限
   `input.artifact.rev` 写入口）、`tests/test_review_model*.py`、`skills/codist-*/SKILL.md`。
   不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；不 Git。
2. **不伪造证据**；不手改账本/REGISTRY/图纸机器块；不把没跑的测试写成已跑。
3. **不许把 red 改 green**：不许删断言/删 case 来迁就实现。
4. **报告只能在评审落盘后写**：`codex-r*.md` 存在且被引用前只写 `blocked.md`。
5. **`gates.log` 只许工具追加**；`ANNOTATION` 不带精确时刻。
6. **不自己关债**：`reviews/P2-DEBT.json` 由督导改。

## 要读的文件

- `AGENTS.md`、`docs/DISPATCH-TEMPLATE.md`、`dispatch/RUN9/codex-r1.md`。
- `src/codist/review_model.py`、`src/codist/review.py`、`src/codist/review_rubric.py`、
  `src/codist/drawing_schema.py`、`skills/codist-review/SKILL.md`、
  `skills/codist-drawing/SKILL.md`、`skills/codist-flow/SKILL.md`。

## 证据（落到 `run/`）

```bat
set PYTHONPATH=src
py -m unittest tests.test_review_model -v                     > run/01-target-rev.out 2>&1
py -m unittest tests.test_skills_inventory -v                 > run/02-skills.out 2>&1
py -m codist.doctor --skills                                  > run/03-doctor-skills.out 2>&1
py -m unittest discover -s tests -t .                         > run/04-unittest-all.out 2>&1
```

- `run/04`：全量套件 0 failures / 0 errors（§已知的 `test_t12fix2_write_isolation` 那条
  若仍因未关 P2 债为红，如实记录、不许改）。
- 每条调用按硬规矩 5 追加到 `run/gates.log`。

## 自评审（必须）

`dispatch/RUN9-P2B/review-task-r1.md` → codex（`gpt-6-astra` / `high` / read-only / 不跑套件）
`-o dispatch/RUN9-P2B/codex-r1.md`，修完再复审到 0/0/0。

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：逐条对 RUN9-P2-04…07 的处置、实现 `file:line`、
测试计数、评审计数、没碰的目录与「没 Git」。
