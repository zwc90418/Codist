# C8-B r5：关掉 ARCH rev21 复评的 P1-1、P2-3（都是 C8-B 引入的）

先读 `dispatch/C8-D/codex-r1.md` 的 P1-1、P2-3。

## P1-1：`drawing_inputs`(io) 在运行时动态加载 service 检查器

`drawing_inputs.load_checker` 通过运行时解析加载 `checklist`、`drawing_relations`、`prd_revision`、`ownership` 等 service 模块——io→service，层图反了。静态扫描看不见（`ImportFrom` 之外的形式），所以 `arch check` 是绿的，但它是本轮搬代码引入的真实倒挂（搬之前在 `drawing.py`(cli) 里合法）。

改法：把「检查器名 → 模块/属性」的绑定与加载从 io 移走：
- `load_checker` 移到 **service 或 cli**（`drawing_audit` 或 `drawing` 都行，你论证），`drawing_inputs` 只保留输入装载；
- 优先改成**显式 import 表**（`{name: (module, attr)}` 用真实 import 而不是字符串解析），让门禁看得见真实依赖；
- 若必须保留动态解析，就在报告里说明为什么，并给出「哪些依赖静态门看不见」的清单。
- 判据：`git grep -n "import_module\|__import__" src/codist/drawing_inputs.py` 为空；`arch check` 仍 0 error。

## P2-3：`load_milestone_ranks` 在 io 里做了「全序」业务判定

发现任意两个里程碑互不可达时返回 `{}`，下游把 `{}` 当成「读不到已确认划分」，最终报 `E_ENTRY_REF_NO_DEPENDENCY`——即使本图与目标的先后关系可证。

改法：io 只返回读到的 `after` 关系（及可判定的原始事实）；「整个计划是否构成全序」「本图与目标的先后」放到纯函数里判，失败时给出能区分「读不到」与「存在并行里程碑」的 finding/文案。
- 判据：新增/修改的测试覆盖两种情形：①计划有并行里程碑但本图目标可排序 → 不误报；②计划本身不可读 → 仍是「读不到」的码。

## 收尾

`& $py -B -m unittest tests.test_drawing_audit tests.test_drawing_checks tests.test_drawing_selfproof tests.test_drawing_contract tests.test_deliverable_trace tests.test_artifact_closure tests.test_m5c_rules tests.test_arch_progression tests.test_code_registry tests.test_review_channel tests.test_run_debt tests.test_plan_report -q` 全绿；`arch check` 0 error；行数：`drawing_inputs` <400 且不含 service 依赖，`drawing.py`/`drawing_audit` 不超各自基线（`drawing.py` 2059、`drawing_audit` 未进棘轮但 <400）。

不改 ARCH/ratchet/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量；不 nest codex。

报告 `dispatch/C8-B/report-r5.md`，首行 `STATUS: done|blocked`。
