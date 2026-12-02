verdict: fail  
counts: P0=0, P1=0, P2=2, P3=0

**R12 两条复核**
- **P2-1 已闭环。** `src/codist/closure_policy.py:32` 在调用 `_orig(self, m)` 前对实际传入的 `m` 取样；`startTest` 清旧键，`addSuccess` 只消费已存结果，不再从清理后的实例反推。`tests/test_m10_gate_consistency.py:686` 构造清理时恢复绑定的场景，`tests/test_m10_gate_consistency.py:849` 起断言两次退出均为 `0`、重绑侧无 ID、两栏均拒配。
- **P2-2 的实例重绑路径已闭环。** `src/codist/closure_policy.py:31` 核对 `m` 是绑定到该实例的方法，实例上的 `lambda` 不会被记成原回调。夹具在 `tests/test_m10_gate_consistency.py:692`，对应的四项结果断言从 `tests/test_m10_gate_consistency.py:864` 开始。但“只认原生 `runTest`”仍有一个类级缺口。

**七文件内剩余 P2**
1. **原生方法的比较基准会随类属性一起改变。** `src/codist/closure_policy.py:31` 比较的是取样当时的 `unittest.FunctionTestCase.runTest`。若绿套件加载时替换了基类的 `runTest`，实际 `m.__func__` 和比较右侧会同时指向替代方法；即使它没有调用 `_testFunc`，记录仍会写入 `_testFunc` 的 ID，历史栏可在 `src/codist/closure_policy.py:279` 误配。应在加载测试模块前保存原生方法引用，并补一条类级替换的回归。
2. **旧图纸的红探针 ID 可为新图纸上的不同命令背书。** `src/codist/closure.py:225` 构造任务输入时未携带图纸版本或哈希；`src/codist/closure_policy.py:305` 仅凭当前证据 ID 命中旧 `basis.red_refs` 和存在绿步骤，就认定历史红转绿。若 rev2 保留 `C-01` 但更换命令，rev1 的受理依据仍可让历史栏通过。应先证明当前探针与钉入版本的探针相同；无法证明时保留缺口，并补“同 ID、不同命令”的跨版回归。

除上述两条 P2 外，七文件范围内未发现其他 P0/P1/P2/P3。本次仅做静态复核，未修改文件，未运行测试套件。