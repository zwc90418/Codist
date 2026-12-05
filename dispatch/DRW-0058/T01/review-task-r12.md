# 只读独立复审任务（R12）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R11 报告（`dispatch/DRW-0058/T01/astra-r11.md`）列出的 2 条 P2 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 399 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 921 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1513 行，≤1513，+13）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R11 两条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R11 P2-1（不再 `inspect.unwrap`，直接校验实际回调，拒绝 `functools.wraps` 包装闭包）**：
   - `src/codist/closure_policy.py:31` 移除 `FunctionTestCase` 与普通 `TestCase` 分支的 `inspect.unwrap`，直接校验实际回调 `fn = getattr(t, '_testFunc', None)` 与类方法 `meth = inspect.getattr_static(cls, mname, None)`；同时要求 `not hasattr(..., '__wrapped__')`、`not ...__closure__`、`'<locals>' not in ...__qualname__` 及顶层模块绑定一致性（`getattr(sys.modules.get(...), ..., None) is ...`）。
   - 回归测试 `tests/test_m10_gate_consistency.py:659-672, 799-812`：`ftc_wraps_factory.py` 使用 `@functools.wraps(shared_check)` 包装捕获不同 `label` 的闭包，经 `ftc_wraps_a.py` / `ftc_wraps_b.py` 传入 `RepoFuncCase`，断言两次均退出 `0`、均不产出 `collected_test_ids`、历史栏与当前栏均拒配。
2. **R11 P2-2（普通 `TestCase` 校验实例实际绑定方法与类静态函数一致）**：
   - `src/codist/closure_policy.py:31` 在普通 `TestCase` 分支要求 `mname not in vars(t)`（排除实例 `__dict__` 遮蔽）、`meth = inspect.getattr_static(cls, mname, None)`、`bound = getattr(t, mname, None)`，并强制校验 `inspect.ismethod(bound) and bound.__self__ is t and bound.__func__ is meth`，同时校验 `cls` 顶层模块绑定一致。
   - 回归测试 `tests/test_m10_gate_consistency.py:673-681, 814-826`：`rebind_a.py` 返回 `Case('test_bug')`，`rebind_b.py` 构造 `Case('test_bug')` 并把 `inst.test_bug = inst.test_smoke`；断言两次均退出 `0`、`rebind_b` 不产出 `collected_test_ids`、历史栏与当前栏均拒配。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R11 两条 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
