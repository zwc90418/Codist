verdict: fail  
counts: P0=0, P1=0, P2=2, P3=0

**R10 的裸闭包用例已覆盖，但“不同回调不得配对”尚未闭环。** `tests/test_m10_gate_consistency.py:645` 的工厂确实捕获了不同的 `label`；`tests/test_m10_gate_consistency.py:765` 起也明确断言两次退出码均为 `0`、两边均无 `collected_test_ids`、历史栏与当前栏均拒配。七文件静态复审仍发现两条历史栏误放行路径：

- **P2-1｜包装后的闭包仍会撞 ID。** `src/codist/closure_policy.py:31` 先对实际回调调用 `inspect.unwrap`，再检查闭包、限定名和模块绑定。如果工厂用 `functools.wraps(shared_check)` 包装两个捕获不同 `label` 的回调，实际运行的是两个闭包，受检的却都是同一个顶层 `shared_check`。两次成功退出后，`src/codist/closure_policy.py:279` 会按相同 ID 放行历史栏。应校验实际回调；无法证明包装不改变检查对象时不记 ID，并补这组回归。
- **P2-2｜普通 `TestCase` 标记的可能不是实际执行的方法。** `src/codist/closure_policy.py:31` 从类上取 `getattr(cls, mname)`，而 `unittest` 执行的是实例上的方法。若两个 `load_tests` 都构造 `Case("test_bug")`，其中一个将该实例的 `test_bug` 绑定为 `test_smoke`，两次可分别成功执行不同检查，却都记为 `Case.test_bug`。应核对实例实际绑定的方法与用于生成 ID 的函数是否一致，不一致则不记 ID。

上述两项影响 `legacy@1` 历史栏，不是当前栏误放行。除这两项外，七文件写集内未发现其他 P0/P1/P2/P3。本次未修改文件，未运行测试套件。