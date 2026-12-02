verdict: fail  
counts: P0=0, P1=0, P2=1, P3=0

R9 原报告的三项均已闭环；七文件范围内仍有一条 P2，因此不能放行。

**剩余 P2：历史栏会把不同的闭包回调认成同一测试。** `src/codist/closure_policy.py:31` 用源文件、模块名、限定名和定义行号标识 `FunctionTestCase` 的回调。同一工厂分别返回检查 `bug` 和 `smoke` 的闭包时，这四项完全相同，实际检查的对象却不同。两条不同命令各自成功执行一个回调后，`src/codist/closure_policy.py:279` 会把相同 ID 判为覆盖，使 `legacy@1` 历史栏误放行。建议对无法唯一识别的闭包不记 ID，并补一条回归：两个回调均退出 `0`，历史栏仍须拒配。

**R9 逐项核验**
- **P2-1 已闭环。** 普通 `runTest` 不再访问不存在的基类属性；内省异常只令身份不可识别。全部不可识别时不写记录，混合红探针则标记 `partial`，历史宽配对明确拒收。退出 `0`、无 ID 及两栏拒配均有断言。见 `src/codist/closure_policy.py:31`、`src/codist/closure_policy.py:273`、`tests/test_m10_gate_consistency.py:709`。
- **P2-2 已闭环。** `run`、`_callTestMethod`、`FunctionTestCase.runTest` 均有原生实现检查。两个子类共用回调但各自覆写 `runTest` 的回归，明确断言两次退出 `0`、均无 ID、两栏均拒配。见 `src/codist/closure_policy.py:31`、`tests/test_m10_gate_consistency.py:730`。剩余 P2 不需要覆写任何方法，是另一条路径。
- **P3 已闭环。** 对照断言要求两端退出码相等且为 `0`；原生端恰跑一例、含 `test_bug` 且不含 `test_smoke`；包装端恰有一个 ID，且对应 `test_bug`。见 `tests/test_m10_gate_consistency.py:746`。

本次仅作静态复审，未修改文件、未运行测试套件。