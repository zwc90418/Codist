# C8-B r2：把剩下的 #6、#7 做完（#1–#5 已验收通过，别重做）

`report.md` 里 #1–#5 已改完，督导复跑 334 项定向测试全绿，`arch check` 仍是 9 error/6 warning（无新增）。本轮只做 #6、#7；**ARCH 归层由督导在 rev21 做，你不许改 ARCH**。

## #6 `drawing_audit`(service) → `drawing`(cli)

现状：`drawing_audit.py:33` 从 `drawing` 导入 `CheckModule, _unreachable_ac_findings, load_checker, load_milestone_ranks, load_referenced_drawings, load_registered_entrypoints`。

按你 propose 的方向落实（名字定死，督导要按这些名字注册 ARCH 模块）：
- 新建 `src/codist/drawing_inputs.py`（**io** 层，<400 行）：放装载器 `load_checker`／`load_milestone_ranks`／`load_referenced_drawings`／`load_registered_entrypoints`（及它们私有依赖），从 `drawing.py` 原样搬（对象同一性保持：`drawing.py` 里 `from .drawing_inputs import ... as ...` 重导出）。
- `_unreachable_ac_findings` 与 `CheckModule`：搬进**已存在**的 service 模块（`drawing_audit` 自己 208 行、未进棘轮，可以涨到 400 行以内；若你判断放 `drawing_checks` 更合适，注意它 2362 行已到棘轮上限，**不许让它增长**）。
- 完成后 `git grep -n "from \.drawing import" src/codist` 里不得再有 `drawing_audit`；`arch/layers-allowlist.json` 删掉 `drawing_audit → drawing` 那一行（只删这一行）。

## #7 `plan_model`(domain) → `ledger_store`(io)

按你 propose 的方向落实：
- 新建 `src/codist/plan_inputs.py`（**io** 层，<400 行）：放 `_machine_block`／`load_prd`／`load_drawings`／`load_events`／`load_editorial` 与 `derive(root)`（按原顺序收集 PRD、图纸、事件、编辑判断，再委托 `plan_model` 的纯 fold）。
- `plan_model` 只留纯 fold 与纯 helper（`qualified`/`resolve_dependency`/`compress`/`fold_skips`/`task_state` 等），**不得**再 import `ledger_store`、不得 `Path(` 读盘；`plan_model` 在 ARCH 里仍是 `domain`（我不改它）。
- 调用方跟改：`closure.py:97` 的 `plan_model.load_prd(root)`、`plan.py` 的 `derive` 调用、`drawing_graph`/`plan_render` 只 import 纯函数（它们现在就是），以及测试。`plan_model` 的公开纯函数保持原名与对象同一性。
- 完成后 `arch/layers-allowlist.json` 删掉 `plan_model → ledger_store` 那一行。

## 收尾硬要求

1. `& $py -m codist.arch check arch/ARCH-0001.md`：error 集合与现在**逐项相同**（9 条），不得新增；`W_ARCH_LAYER_IMPORT_STALE` 仍为 0。新模块会带来 2 条 `E_ARCH_MODULE_UNMAPPED` + 若干 `E_ARCH_LAYER_IMPORT_INPUT`（"未在 ARCH 归层"），这是**预期**，在报告里列清楚，别去消掉它们（那要改 ARCH）。
2. 定向测试：`tests.test_plan_report tests.test_m2_closure tests.test_closure_gate* tests.test_drawing_audit tests.test_drawing_checks tests.test_artifact_closure tests.test_deliverable_trace tests.test_run_debt tests.test_m5b_checks`（能跑的都要跑，不许只跑新写的）。
3. 行数：已进棘轮的文件只许减不许增；`drawing.py` 应显著变短；新文件 <400 行。
4. 不写 Git；不跑全量 discover；不 nest codex；判断不了就 propose。

报告 `dispatch/C8-B/report-r2.md`，首行 `STATUS: done|blocked`；含：两条边的 grep 前后、新模块行数与导出清单、`arch check` 前后 finding 对照、测试命令与结果、`git diff --stat`。
