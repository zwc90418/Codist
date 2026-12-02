verdict: fail  
counts: P0=0, P1=0, P2=1, P3=0

**R5 两个原反例均已闭环，但历史栏仍有一条误放行路径。**

- **R5 P2-1（`discover`）：已闭环。** `src/codist/closure_policy.py:218` 直接拒绝 `unittest discover`，不再推断是否递归收集。`tests/test_m10_gate_consistency.py:544` 起的六个反例均要求历史栏和当前栏保留缺口，断言在 `tests/test_m10_gate_consistency.py:582`。
- **R5 P2-4（含点文件名）：已闭环。** `src/codist/closure.py:263` 在扫描时排除含点文件名；即使直接注入模块表，`src/codist/closure_policy.py:238` 也要求文件路径与模块名逐段相等。直接注入和实际文件扫描分别有回归断言：`tests/test_m10_gate_consistency.py:554`、`tests/test_m10_gate_consistency.py:593`。
- **剩余 P2：显式模块名不能证明绿灯套件收集了红探针。** `src/codist/closure_policy.py:257` 仅凭点分名称前缀就认可配对。反例：红探针是 `tests.test_alpha.Case.test_bug`，绿灯点名 `tests.test_alpha`，但该模块的 `load_tests` 只返回 `test_smoke`。Python 在显式加载模块时也会调用 `load_tests`，不只在 `discover` 时调用。因此两条命令即使都退出 0，绿灯也可能没跑 `test_bug`；历史栏仍报通过，当前栏不受影响。`tests/test_m10_gate_consistency.py:556` 的模块正例没有区分这两种情况。([docs.python.org](https://docs.python.org/3.12/library/unittest.html?utm_source=openai))

建议以绿灯实际收集的测试 ID 确认包含关系；若无此证据，则保留历史栏缺口，并补上模块 `load_tests` 排除目标的反例。七文件范围内未发现其他 P0/P1/P2/P3。全程只读，未运行测试套件。