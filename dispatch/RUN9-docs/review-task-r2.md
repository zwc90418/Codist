# RUN9-docs 只读评审（r2）

你是评审者。r1 已给出 3 条 P2（无 P0/P1）；本轮已按 r1 修复，请**只读复审**。
不要跑测试套件、不要跑 `drawing check`、不要写文件、不要改代码、不要做 Git 提交。
可以读文件、读源码、用 `git diff` / `git status` 核对改动范围。

## 本轮只允许改的三个文件

- `docs/DRAWING-CODES.md`
- `skills/codist-review/SKILL.md`
- `skills/codist-drawing/SKILL.md`

除此之外只允许写 `dispatch/RUN9-docs/` 下的证据与评审产物；`src/`、`tests/`、`prd/`、
`arch/`、`drawings/`、`ledger/`、`reviews/` 与其它 `skills/*/SKILL.md` 必须零改动。

## r1 的三条 P2 与修复说明

1. **包初始化段把 RUN9 的现象写成了必然判定。** 已改成：RUN9 的 `id="__init__"` 没有
   任何 wiring，所以同时丢了两条；判定代码没有 `__init__` 特殊禁令，编 `__init__#...`
   或裸 `__init__` 边（以及同 `path_prefix` 的旧图兼容）可能让 finding 消失，但那只是
   把 finding 藏起来，不是真实可接线能力。请核对新文案是否与
   `drawing_relations._check_modules`、`drawing_checks._wiring_node_ok` /
   `check_wiring_reachable` 一致，且仍说清“包初始化不占 module id”。
2. **“点名边”缺 red 限定。** 已在 `docs/DRAWING-CODES.md` 该小节开头改为“对
   `intent: red` 的步骤……”，并补一句 green 不判边匹配（判 `expect_exit=0` 与可观察
   token）。请核对 `_check_step_intent` 是否确实只在 `intent == "red"` 时判边。
3. **review skill 未说明 `review run` 成功仍不是语义放行。** 已改成：在线 `run` 成功
   写出的也只是运行记录（空 coverage、未声明独立性），不能放行；语义结论始终由评审者
   本人完成。请核对 `review._run_report` / `review_schema.check_release_basis` 的
   真实行为，并确认没有把“运行记录”说成“语义评审”。

## 仍要逐条复核的四项（与 r1 相同）

### ① 新增内容与真实判定逐条一致

- `_step_runs_edge` 的入口边：`invoke` 或 `e2e.cmd` 的 `command_key` 全等，或
  `_command_prefix`（去掉 `{python}`、开头旗标，收集到下一个旗标/可选段之前的前两个
  token）都被 `_mentions` 命中；命令先经 `_command_code` 去注释。
- wiring 节点：`_mentions(code, module) and _mentions(code, symbol)`；不是要求逐字写
  `module#symbol`。
- 两个反例是否逐字正确：`{python} -m unittest tests.test_ledger_main` 与
  `{python} -c "…" # codist.demo run`。
- 两个 JSON 样板在所述入口/wiring 前提下是否同时过 `_check_step_intent` 与
  `_check_red_is_test`（只读推理，不要运行）。
- 新增文字有没有把“检查器会做”说成“不会做”或反过来。

### ② 有没有把判定细节复制进 skill

- `skills/codist-drawing/SKILL.md` 只应新增 2–4 行指路，指向码表对应小节；不应出现
  判定算法、反例清单、码表或字段表。
- `skills/codist-review/SKILL.md` 可以列报告的最低义务（`input` / `coverage` /
  `findings` / `conclusion` / `brief` / `ac_verdicts` 等），但不应出现完整字段表、
  JSON schema 或码表；精确形状应留在 `review_schema.py`。
- 两片 skill 行数是否仍 ≤200（`codist-drawing` 约 95 行，`codist-review` 约 70 行）。

### ③ 有没有顺手放宽任何门或改代码

- `git diff` / `git status`：允许的三个文件之外零改动；码表原有
  `| 码 | 组 | fix | 归属任务 |` 行逐字未变。
- 检查新增文字有没有放宽：把 `E_MODULE_UNREACHABLE` 接线要求说成可选、把
  `E_STEP_INTENT` 边匹配说成“名字像就行”、把 `records=ok` 说成可放行、或建议为过门
  补假 wiring/假模块声明。若发现改代码或改测试，按 P0 报。

### ④ `E_MODULE_UNREACHABLE` 段落是否说清“包初始化不占 module id”

- 是否明确 `__init__` 正常没有 `module#attr` 端点、RUN9 因无 wiring 同时丢两条；
- 是否明确包的实际能力按文件级模块 id 声明（`ledger`、`review_checks`）；
- 是否明确包初始化只体现在 `modules[].path_prefix`，不要单列 `id=__init__`；
- 是否既不把“同时触发”写成无条件的绝对断言，也没有把门说松。

## 输出

逐条给证据（`文件:行号` + 原文/代码引用），按 P0/P1/P2 分级；最后一行写计数：

```text
P0=0 P1=0 P2=0
```

没有 finding 就明确写 `0/0/0`，不要用“基本没问题”代替计数。
