verdict: fail  
counts: P0=0, P1=0, P2=2, P3=0

R4 列出的原始反例都已有对应断言，但 **P2-1 和 P2-4 仍各有一条会让历史栏误过的路径**。两条都发生在历史策略的宽套件配对中，未发现当前栏因此放行。以下为静态复核；未修改文件，未运行测试套件。

1. **R4 P2-1：部分闭环。** `src/codist/closure.py:263` 已收录 `__init__.py`，`src/codist/closure_policy.py:259` 也逐级检查包链；`tests/test_m10_gate_consistency.py:557` 覆盖了缺少中间包标记的反例。剩余问题是：**包链完整不等于 discovery 会递归**。若 `tests/pkg/__init__.py` 的 `load_tests` 只返回一个通过的 smoke 用例，`discover -s tests -t .` 就不会进入 `pkg` 收集目标探针，但现有判据仍会把这次绿灯配给它。应以实际选中的测试 ID 为证，或在无法证明递归时保留缺口。([docs.python.org](https://docs.python.org/3.12/library/unittest.html))
2. **R4 P2-2：已闭环。** `src/codist/closure_policy.py:229` 保留“未指定 `-t`”的状态，`src/codist/closure_policy.py:256` 用 `start` 推导实际顶层。因此 `discover -s tests` 不再被当作绑定仓根；反例见 `tests/test_m10_gate_consistency.py:558`。
3. **R4 P2-3：已闭环。** `src/codist/closure_policy.py:240` 直接拒绝反斜杠，模块路径也在 `src/codist/closure_policy.py:250` 经过同一检查。`tests/test_m10_gate_consistency.py:559` 与 `tests/test_m10_gate_consistency.py:564` 分别覆盖反斜杠反例和 POSIX 正例；共用断言还要求当前栏保持拒绝。
4. **R4 P2-4：部分闭环。** `tests/test_m10_gate_consistency.py:560` 的普通类、模块反例已被拦住。但若 `tests/test_alpha.py` 旁还有文件 `tests/test_alpha.Case.py`，`src/codist/closure.py:263` 会把后者登记为 `tests.test_alpha.Case`。此时 `src/codist/closure_policy.py:246` 按最长前缀解析 `tests.test_alpha.Case.check_bug`，剩余段只有 `check_bug`，绕过只对两段生效的 `test` 前缀检查。`src/codist/closure_policy.py:277` 随即接受类套件 `tests.test_alpha.Case`，哪怕它只运行了 `test_smoke`。应拒绝文件名与点分模块名不能逐段对应的候选，并补这个双文件反例。