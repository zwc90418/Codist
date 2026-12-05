# 只读独立复审任务（R11）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请复核 R10 报告（`dispatch/DRW-0058/T01/astra-r10.md`）唯一的剩余 P2 是否已彻底闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 399 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 921 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1513 行，≤1513，+13）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R10 唯一剩余 P2 修复说明（请逐条核验源码与测试）

R10 指出：同一工厂返回不同闭包回调时，源文件、模块名、限定名与定义行号相同，实际检查对象不同，历史栏不应配对。

1. **源码修复（`src/codist/closure_policy.py:31`）**：
   - 在 `FunctionTestCase` 分支强制要求：`inspect.isfunction(fn)`（排除 `partial`/绑定方法/可调用实例）、`not fn.__closure__`（排除闭包）、`'<locals>' not in fn.__qualname__`（排除工厂内局部函数/默认参数捕获）、且 `getattr(sys.modules.get(fn.__module__), fn.__name__, None) is fn`（必须是该模块顶层绑定函数本人，唯一对应）。不满足时返回 `None`（标记 `partial=True`，不记 ID）。
   - 同时对普通 `TestCase` 分支也叠加 `'<locals>' not in cls.__qualname__` 与 `inspect.isfunction(meth) and not meth.__closure__ and '<locals>' not in meth.__qualname__`，一并排除工厂生成的局部类与闭包方法。
2. **回归测试（`tests/test_m10_gate_consistency.py:645-658, 758-771`）**：
   - `ftc_closure_factory.py` 提供 `make_check(label)` 工厂函数；`ftc_closure_a.py` 与 `ftc_closure_b.py` 各自把 `make_check('bug')` 与 `make_check('smoke')` 传入 `RepoFuncCase`。
   - 断言两次运行均退出 `0`、均不产出 `collected_test_ids`、历史栏与当前栏均拒配。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请确认 R10 剩余 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
