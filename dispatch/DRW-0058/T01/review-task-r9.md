# 只读独立复审任务（R9）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R8 报告（`dispatch/DRW-0058/T01/astra-r8.md`）列出的 1 条 P1 与 4 条 P2 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 390 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 921 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1512 行，≤1513，+12）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R8 全部五项（1 P1 + 4 P2）逐条修复清单（请逐条核验源码与测试）

1. **R8 P1（零用例保持 CPython 3.12 原生退出码 5，不误报绿灯）**：
   - `src/codist/closure_policy.py:34-35`（`UNITTEST_RUN_SCRIPT`）改为子类化 `unittest.TestProgram`（`_Prog(module=None, testRunner=_Run, exit=True)`），在 `runTests` 内调用 `super().runTests()` 直接沿用 CPython 3.12 原生退出语义（0 个测试且无跳过退出 `5`、通过退出 `0`、失败退出 `1`、`--help`/参数错误保持原生退出码）。
   - 端到端回归测试 `tests/test_m10_gate_consistency.py:671-686`：运行 `{python} -m unittest discover -s tests/beta -p never_matches_*.py -t .`（`expect_exit: 0`），断言 `actual_exit == 5`、无 `collected_test_ids`、历史栏与当前栏均拒绝。
2. **R8 P2①（共享包装类 `FunctionTestCase` 子类不再误配对不同文件的测试）**：
   - `src/codist/closure_policy.py:30-31`（`_rel` 与 `_tag`）：
     - 对 `unittest.FunctionTestCase`（含子类）解包真实被包装函数 `fn = inspect.unwrap(t._testFunc)`，用 `inspect.getsourcefile(fn)` 核对相对快照根的来源文件并附带 `fn.__module__.fn.__qualname__@lineno`（来源不明、越出快照根或不可内省时返回 `None` 并置 `bad = True`）。
     - 对普通 `TestCase` 校验 `cls.id is unittest.TestCase.id`、拒绝覆写 `runTest` 的自定义委派器，同时核对类文件 `c_rel`、真实方法函数文件 `m_rel` 与行号 `line`（`f"{c_rel}::{m_rel}@{line}::{t.id()}"`）。
     - 捕获 `TypeError`/`ValueError`/`OSError`，确保 `_tag` 绝不在 `addSuccess` 内抛异常破坏原测试运行。
   - 端到端回归测试 `tests/test_m10_gate_consistency.py:604-621, 634`（`shared_function_testcase_different_files`）：`tests/shared_wrap.py` 定义共享 `RepoFuncCase(unittest.FunctionTestCase)`，`fn_a.py` 与 `fn_b.py` 各自用它包装同名 `test_bug`，断言两栏均拒绝。
3. **R8 P2②（测试看到的 `sys.argv[0]` 与原生 `python -m unittest` 一致）**：
   - `src/codist/closure_policy.py:29` 在运行 `_Prog` 前直接设置 `sys.argv[0] = os.path.basename(sys.executable) + ' -m unittest'`（与 CPython `unittest/__main__.py` 一致），`_Prog` 直接读取 `sys.argv`。
   - 端到端回归测试 `tests/test_m10_gate_consistency.py:622-629, 648, 688-691`（`argv0_matches_native_unittest`）：`test_argv0_lt.py` 的 `load_tests` 按 `sys.argv[0].endswith(' -m unittest')` 选例，同时对照原生 `python -m unittest -v tests.test_argv0_lt` 与 `closure._run_evidence`，断言选例与退出码完全一致。
4. **R8 P2③（记录写入 `OSError` 不改写原测试退出码）**：
   - `src/codist/closure_policy.py:34` 在 `_Prog.runTests` 的 `finally` 中把 `Path(rec).write_text(...)` 包在 `try: ... except OSError: pass` 内，写入失败仅导致无 ID 记录（历史栏 fail-closed），绝不把退出码 0 改成 1。
   - 回归测试 `tests/test_m10_gate_consistency.py:693-699`：将 `CODIST_UNITTEST_RECORD` 指向目录（必触发 `OSError`）运行通过测试，断言进程退出码仍为 `0`。
5. **R8 P2④（空任务输入也拒绝未知 `policy_id`）**：
   - `src/codist/closure_model.py:729-731` 在 `l1_closure` 入口先校验默认 `policy_id` 及 `task_policies` 全部值。
   - 回归测试 `tests/test_m10_gate_consistency.py:813-818` 断言 `tasks=[]` 且 `acs=[]` 时，非法 `policy_id` 与非法 `task_policies` 均抛 `PolicyError(E_FIELD_OUT_OF_RANGE)`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R8 全部五项（1 P1 + 4 P2）的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
