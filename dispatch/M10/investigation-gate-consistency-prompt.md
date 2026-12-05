# 独立调查：DRW-0058/T01 十三轮评审不收敛的根因与最优修法（只读）

你是独立调查 worker。**只调查、不改代码、不写账本、不跑全量套件**。产出写进 `-o`。

## 事实基线

- 图纸 `drawings/DRW-0058.md` rev1（已注册，`drawing_hash e69a3119…`），任务 **T01** 契约只覆盖 `REQ-195`（`AC-221`）的 **c1 受理钉 basis** 与 **c2 收口按 policy_id 输出历史/当前两栏**；c3（红绿配对）、c4（编写期负例阻断）、c5（退役 replay-basis）属 **T02**，另加 `REQ-202/AC-228` 属 T03。
- 施工 worker 在 T01 里除了 c1/c2，还实现了 **A3 红绿配对**的大部分机制：`src/codist/closure_policy.py`（398 行）里有 `UNITTEST_RUN_SCRIPT`（运行时包装 `unittest.TestProgram` 采集测试 ID）、`parse_collected_test_ids`、`_exact_green_pair`、`_legacy_broad_green_pair`、`evaluate_red_flip`、`resolve_policy` 等；`tests/test_m10_gate_consistency.py`（约 900 行）大量用例围绕"采到的测试 ID 是否可信"。
- 自评审（`gpt-6.2-astra` 只读）连续 **13 轮 fail**，全部集中在同一族：**测试身份采集的边界**（实例重绑、包装函数身份、`sys.argv[0]` 与被包装入口的选例等价、零用例退出码、清理阶段恢复绑定、历史栏误配）。每轮都修一条、下一轮又冒同类新变体；第 14 轮评审输出为空（0 字节），worker 随后退出且**没有写 `report.md` 也没有写 `blocked.md`**。
- 当前树：`tests.test_m10_gate_consistency` 2 个用例通过（c1/c2），`py -X utf8 -c "import codist.closure"` 可导入（中途出现过的 SyntaxError 已被 worker 自己修掉）。

## 要你回答的问题（逐条给 `file:line` 证据）

1. **T01 到底需不需要那套运行时采集**：`AC-221` 的 c1/c2 判据（PRD 原文）是否要求"记录实际执行的测试 ID"？这套 `UNITTEST_RUN_SCRIPT` + 包装 `TestProgram` 的机制是 c1/c2 的必要条件，还是把 c3（配对）的判据提前塞进了 T01？
2. **c3 的最小正确判据**：红绿配对单位是"同任务同断言的一次修前红 + 一次修后绿"。图纸 `steps[].run` 本身已带 `cmd`（精确 unittest 目标）、`intent`、`expect_exit`；`task.accepted.basis.red_refs` 也可静态记。是否**根本不需要运行时采集**，只在 closure 里按 `(task_id, run.cmd, intent)` 与已受理 basis 做静态配对即可？若需要运行时证据，`unittest` 的哪个公开接缝能稳定拿到"实际执行的 test id"而不用包装内部类（例如 `TestResult` 子类 + `suite` 遍历、或 `-v` 文本解析）？给出各方案的边界与代价。
3. **现有 c1/c2 实现是否真有缺陷**（与配对机制无关的部分）：`build_acceptance_basis`/`validate_acceptance_basis`/`extract_task_bases`/`evaluate_red_flip` 的 basis 形状、加性、未知 policy fail-closed、两栏输出是否满足 PRD 六键与两条 AC case 的判据。若有缺陷，逐条指出。
4. **最优修法**：给出一个"最小、可评审通过"的 T01 交付方案：保留哪些函数、删掉哪些（连同测试）、c3/c4/c5 应该怎么留给 T02（T02 的题面要不要改）。必须满足：不删 AC-221 的任何验收、不放松既有断言、不改 PRD/ARCH、净增行数不超 rev68 基线（closure_policy ≤400、closure.py ≤1513、closure_model ≤936、ledger_core ≤1106、submit ≤726；`closure_policy` 当前 398）。
5. **风险**：若按方案删掉采集机制，后续 T02 做 c3 时会不会被迫重新引入同一族问题？给出替代判据的失败模式清单（哪些"伪配对"会被放过）。

## 交付格式

- 结论先行；每条结论后跟 `file:line`。
- 最后一节「建议的修法（T01 立刻可执行）」用编号步骤，标注删/留/改的文件与函数。
- 不确定就写「不确定」。
