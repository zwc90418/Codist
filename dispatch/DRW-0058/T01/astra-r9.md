verdict: fail  
counts: P0=0, P1=0, P2=2, P3=1

**R8 的 P1 已闭环；七文件范围仍不能放行。** 两条 P2 都在测试身份记录：一条会把原本通过的测试改判失败，另一条会让历史栏把不同测试误配。另有一条 P3 是回归断言不足。本次仅做静态复核，未修改文件，未运行测试套件。

**R8 逐项核验**
- **P1｜已闭环。** `src/codist/closure_policy.py:34` 委托原生 `TestProgram.runTests()` 决定退出码。`tests/test_m10_gate_consistency.py:680` 明确断言零用例退出 `5`、没有 `collected_test_ids`，且历史栏、当前栏均拒绝；与 CPython 3.12 语义一致。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/main.py))
- **P2①｜原反例已修，未完全闭环。** `src/codist/closure_policy.py:31` 已按被包装函数的来源区分 `fn_a.py` 和 `fn_b.py`，`tests/test_m10_gate_consistency.py:633` 覆盖了这个场景。但“无法确认身份时只不记 ID，不改变测试结果”仍有两个反例，见下方 P2。
- **P2②｜实现已修，验证不完整。** `src/codist/closure_policy.py:29` 设置了测试实际读取的 `sys.argv[0]`，值与原生入口一致；现有断言只能证明选中了目标用例，不能证明两边选例完全相同。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/__main__.py))
- **P2③｜已闭环。** `src/codist/closure_policy.py:34` 只在写 ID 文件时捕获 `OSError`，不覆盖原退出码。`tests/test_m10_gate_consistency.py:695` 把记录路径指向目录，明确断言通过测试仍退出 `0`。
- **P2④｜已闭环。** `src/codist/closure_model.py:729` 在遍历任务前校验默认策略及全部任务策略。`tests/test_m10_gate_consistency.py:814` 分别断言空输入下两种非法策略均报 `E_FIELD_OUT_OF_RANGE`。

**剩余发现**
- **P2｜`runTest` 成功后，记录器可把退出码从 `0` 改成 `1`。** `src/codist/closure_policy.py:31` 对自行实现 `runTest`、继承默认 `id` 的普通 `TestCase`，会读取不存在的 `unittest.TestCase.runTest`。`AttributeError` 从 `addSuccess` 逸出，而非仅放弃记录 ID。这样既会拒绝真实绿灯，也可能误满足无 `expect_code` 的 `expect_exit=1`。应直接把这种用例标为不可配对，并补“原生与包装均退出 `0`、包装不产出 ID”的断言。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/v3.12.0/Lib/unittest/case.py))
- **P2｜`FunctionTestCase` 子类仍可把不同执行体记成同一 ID。** `src/codist/closure_policy.py:31` 对所有子类直接取 `_testFunc`。若两个子类传入同一回调，却各自覆写 `runTest` 执行不同检查，记录就会相同；`src/codist/closure_policy.py:270` 随后会据此放行历史栏。只有原生 `FunctionTestCase.runTest` 保证调用 `_testFunc`。应至少对覆写该方法的子类不记 ID，并补“两次均退出 `0`，但历史栏不得配对”的断言。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/v3.12.0/Lib/unittest/case.py))
- **P3｜`argv[0]` 对照没有验证完整选例。** `tests/test_m10_gate_consistency.py:647` 通过历史栏的集合包含关系验证包装端；`tests/test_m10_gate_consistency.py:690` 对原生端只检查退出 `0` 和输出含 `test_bug`。即使包装端额外运行 `test_smoke`，这些断言仍可通过。应直接断言两端退出码相等，且选例均恰为 `{test_bug}`。