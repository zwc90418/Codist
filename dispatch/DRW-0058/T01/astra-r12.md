verdict: fail  
counts: P0=0, P1=0, P2=2, P3=0

**R11 逐条核验**
- **P2-1：已闭环。** `src/codist/closure_policy.py:31` 不再调用 `inspect.unwrap`，而是检查实际回调并拒绝带 `__wrapped__` 或闭包的函数。`tests/test_m10_gate_consistency.py:661` 构造了捕获不同 `label` 的包装回调；`tests/test_m10_gate_consistency.py:805` 明确断言两次退出码均为 `0`、均无 `collected_test_ids`、两栏均拒配。
- **P2-2：原反例已修复，但“记录的就是实际执行的方法”尚未闭环。** `src/codist/closure_policy.py:31` 会拒绝实例遮蔽，并核对绑定方法的 `__self__` 与 `__func__`。`tests/test_m10_gate_consistency.py:681` 和 `tests/test_m10_gate_consistency.py:821` 覆盖了重绑一直保留到测试结束的情形；未覆盖清理阶段恢复绑定。

**剩余 P2**
1. **普通 `TestCase` 的身份取样晚于清理。** `src/codist/closure_policy.py:32` 在 `addSuccess` 才调用 `_tag`，此时 `tearDown` 和 `addCleanup` 已执行。如果实例把 `test_bug` 重绑为 `test_smoke`，并登记清理以删除该实例属性，实际执行的是 `test_smoke`，取样时看到的却是类上的 `test_bug`。建议在测试方法调用时记录绑定身份，成功后只提交该记录，不再从实例反推。
2. **`FunctionTestCase` 未核对实例实际执行的 `runTest`。** `src/codist/closure_policy.py:31` 只核对 `cls.runTest`，随后按 `t._testFunc` 生成 ID。若一个实例正常执行顶层回调，另一个实例仅将自身 `runTest` 重绑为不同检查，两者可成功执行不同检查，却得到同一回调 ID。建议核对实际绑定的 `runTest`，不能证明调用了该回调时不产出 ID。

两条路径都会使 `src/codist/closure_policy.py:279` 的 `legacy@1` 历史栏误配；当前栏不走该宽套件匹配。七文件范围内未发现其他 P0/P1/P2/P3。本次仅作静态复核，未修改文件、未运行测试套件。