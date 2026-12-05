# PRE-M4 只读复核（codex task）

你是只读评审。仓库根 `F:\codist`，分支 `main`。本轮是 **pre-M4 清账轮**：只改文档 +
`dispatch/PRE-M4/**`，不写 Git、不写账本、不注册、不跑 closure、不跑全量测试。
请只判下面五件事，逐条给 **P0 / P1 / P2** 与**具体文件/行/路径**依据；P2 也要写清是否阻塞。
不要给实现建议，不要改任何文件。

## 改动范围（应只出现这些）

- `docs/TODO.md`
- `docs/HANDOFF_TWO_MACHINES.md`
- `docs/M2-EXECUTABILITY-DESIGN.md`（只允许 §8 末尾追加 / 已有条目末尾补状态）
- 新增 `dispatch/PRE-M4/**`（`report.md` 可在你评审后由施工者补；本任务至少应有
  `todo-triage.md`、`design-notes.md`、`dispatch.md`、`prompt.md`、`tools/apply-todo.py`）

请用 `git status --porcelain` / `git diff --stat` / `git diff -- <file>` 核对；允许读任何文件。
禁止运行 `unittest discover`、`codist.closure check/confirm`、任何写 `tests/fixtures/**` 或
`dispatch/**` 的命令；允许 `py -m codist.plan --check`、`py -m codist.claims check --strict`、
`py -m codist.sources check`、`--help`、只读 `py -c` 读取 JSON/JSONL。

## 判据 1：新勾选的 `- [ ]` 是否真有证据

`docs/TODO.md` 本轮从 56 条 `- [ ]` / 44 条 `- [x]` 变成 **31 条 `- [ ]` / 69 条 `- [x]`**
（静态计数 `^- \[ \]` / `^- \[x\]`）。新增勾选 25 条，逐条列在
`dispatch/PRE-M4/todo-triage.md` 的表格里（结论=已关闭 25 条；另 29 条仍开、2 条不做）。

请逐条核：

1. 该条是否真的满足“仓库里存在可复核的关闭证据”（已注册图 revision + 校验命令 / 测试模块与用例名 /
   已落地 CLI 子命令）；
2. 证据路径/命令是否**存在且可只读复核**（特别核 `tests/test_prd_revision.py::NewRevisionPinsLatestTest`、
   `tests/test_multi_drawing.py`、`tests/test_skip_resume.py`、`tests/test_drawing_amend.py`、
   `tests/test_drawing_reopen.py`、`tests/test_claims_strict.py`、`tests/test_scope_drift.py`、
   `tests/test_entry_relabel.py`、`src/codist/scope_drift.py`、`src/codist/flow_model.py`
   的 `BLOCK_AMEND_BUDGET`、`docs/DRAWING-CODES.md` §8.16/§8.16.1）；
3. 是否把“仍开”写成“已关闭”（重点：REQ-37、REQ-36、REQ-40、REQ-74、`drawing amend`、
   码表 5 码 + `BLOCK_AMEND_BUDGET`、`E_ENTRY_RELABELED` 家族、claims 条款级）；
4. `reviews/DRW-0004.rev5.md` **不存在**是事实吗？施工者是否如实改指
   `dispatch/M3/A3/report.md`，还是伪造了路径；
5. `dispatch/M3/A2/report.md` 是否能支撑“claims 条款级”关闭（1129 条、738 条 `basis=clause`、
   `claims check --strict` exit 0）。

## 判据 2：数字是否与仓库一致

请核对并逐项给结论：

- 测试数 **1808**：静态计数 `def test_`（`tests/**/*.py`）是否 = 1808；
- 账本 **165** 条；seq165 = `milestone.closed M3`；seq164/165 都是 M3 收口；
- 最新 `milestones.confirmed` = **seq85 / plan rev6 / `prd_rev=16`**，17 条；
- `docs/plan.milestones.json` 已钉 PRD **rev17**；`plan --check` exit 0；
- `docs/HANDOFF_TWO_MACHINES.md` §0 的 1270 → 1808、§1 表的 149 → 165 / 1270 → 1808 是否一致；
- 图版本：`DRW-0001` rev28、`DRW-0002` rev25、`DRW-0003` rev16、`DRW-0004` rev5 与
  `drawings/REGISTRY.json` / `ledger/current.jsonl` 是否一致；
- `docs/TODO.md` 的“1808（静态计数 `def test_`）”是否与 `dispatch/PRE-M4/todo-triage.md` 一致。

## 判据 3：三条 M4 前置决定有没有越权

见 `dispatch/PRE-M4/design-notes.md`。只判是否把“决定/计划”写成了“已实现”，或暗示改了契约：

1. 夹具隔离：是否只写“选 (a)，M4 首轮做，验收是连续两次 closure check 不脏树”，
   有没有声称已经改了图纸/`closure.py`；
2. `arch check` G-2：是否只写“督导决定不接”，有没有声称已接线或已改 `arch` 契约；
3. `arch_register` G-1：是否只写“留 M4+ / 若需要再升 `arch@3`”，有没有声称已加
   `arch.content` 或 sidecar；
4. `docs/M2-EXECUTABILITY-DESIGN.md` §8 第 7 条是否如实写“M4 首轮前置（设计件）：未完成”，
   第 13 条是否只是摘要 + 指向 design-notes，没有把决定写成实现。

## 判据 4：有没有改禁止路径 / 删历史正文

- 禁止路径：`src/**`、`tests/**`、`drawings/**`、`prd/**`、`arch/**`、`reqdiscuss/**`、`ledger/**`、
  `docs/closure/**`、`docs/capability-baseline.json`、`docs/MILESTONES.draft.md`、
  `docs/plan.milestones.json`、`dispatch/M1/**`、`dispatch/M2/**`、`dispatch/M3/**`、
  `dispatch/DRW-*/**`、`reviews/**`。用 `git status --porcelain` 核对是否只动了允许路径。
- 历史正文：`docs/TODO.md` 的 26 条只在末尾追加 `（已关闭：…）` 并把 `- [ ]` 改 `- [x]`，
  是否删改原文；`dispatch/PRE-M4/tools/apply-todo.py` 是否有 `replace` 掉了历史正文；
- `docs/HANDOFF_TWO_MACHINES.md` 的旧数字是否保留并标“历史快照（2026-11-04）”，
  不是直接删除；
- `docs/M2-EXECUTABILITY-DESIGN.md` 是否只动 §8（第 7 条末尾 + 末尾第 13 条），没有重排列表。

## 判据 5：链接/路径是否存在

逐条核（存在性，不要求内容全对）：

- `dispatch/PRE-M4/design-notes.md`
- `dispatch/PRE-M4/todo-triage.md`
- `docs/closure/M3.json`
- `dispatch/M3/A3/report.md`
- `dispatch/M3/A2/report.md`
- `dispatch/M3/A6a/report.md`
- `dispatch/M3/A6a-fix/report.md`
- `tests/test_prd_revision.py`、`tests/test_multi_drawing.py`、`tests/test_skip_resume.py`、
  `tests/test_drawing_amend.py`、`tests/test_drawing_reopen.py`、`tests/test_drawing_close_cli.py`
- `src/codist/scope_drift.py`、`src/codist/flow_model.py`、`src/codist/checklist.py`
- `drawings/DRW-0001.md`、`drawings/DRW-0004.md`、`drawings/REGISTRY.json`
- 特别检查：文中是否引用了**不存在**的 `reviews/DRW-0004.rev5.md` 作为证据（允许作为
  “不存在”的说明出现，不允许当作证据路径）。

## 上一轮 codex 的 P1/P2 与本轮修正（请复核，不要只信声明）

上一轮结论 `P0=0 P1=1 P2=3`，本轮已按下面处理，请逐条用文件/命令复核：

1. **P1**：`docs/TODO.md` 的「校验器缺两条码」曾被勾选为已关闭，但只证明了前半
   （`E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT`），后半“machine 的 run 必须断言内容”没有证据。
   ——已改回 `- [ ]`，并在句末写明“前半已落地 / 后半未落地”，`todo-triage.md` #39 改为
   “仍开 / M4”，清账统计改为 **25 已关闭 / 29 仍开 / 2 不做**。
2. **P2**：`NewRevisionPinsLatestTest` 写 6 用例、`test_drawing_amend.py` 写 19 用例 ——
   已改为 **8 / 20**（`docs/TODO.md`、`todo-triage.md`、`tools/apply-todo.py` 同步）。
3. **P2**：交接表把 `DRW-0004` rev5 的 schema 写成 `@6` —— 已改为实际 **`@5`**。
4. **P2**：`dispatch/PRE-M4/prompt.md` 仍把不存在的 `reviews/DRW-0004.rev5.md` 列为候选 ——
   已在该行加注“实际不存在，记录在 `dispatch/M3/A3/report.md`”。

## 输出格式

```text
P0=n P1=n P2=n
[P0/P1/P2] 判据N：<一句话>
  依据：<文件:行 / 命令 / 结果>
  处置：<需要改什么；P2 可写“不阻塞”>
...
结论：<可交付 / 需修>
```

若某项没有问题，也要逐判据写“无 P0/P1/P2”并给核对方式。不要泛泛而谈“看起来没问题”。
