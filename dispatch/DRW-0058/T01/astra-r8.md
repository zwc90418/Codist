verdict: fail  
counts: P0=0, P1=1, P2=4, P3=0

七文件范围内不能放行。**R7 的四个原始反例均已有对应断言，但 P2-2 的来源配对仍能误放行。** 另有一个更直接的阻断项：新包装器会把“一个测试也没跑”的退出码从 `5` 改成 `0`，使普通绿灯证据通过。

**R7 逐条复核**
- **P2-1｜事后重收集：已闭环。** `src/codist/closure.py:710` 只启动一次证据进程；`src/codist/closure_policy.py:30` 在该次运行的 `addSuccess` 中记录通过成员。`tests/test_m10_gate_consistency.py:604` 的状态型 `load_tests` 用例要求历史栏、当前栏均拒绝。未见第二次收集。
- **P2-2｜来源文件与 ID 配对：未完全闭环。** `tests/test_m10_gate_consistency.py:605` 覆盖了两个文件各自定义同名 `TestCase` 的原例；裸 ID 也会被拒绝。但实现取的是**测试对象的类文件**，不一定是**实际执行函数的文件**，见下方 P2①。
- **P2-3｜无参数 `unittest`：已闭环。** `src/codist/closure.py:659` 接受空参数尾部；`tests/test_m10_gate_consistency.py:617` 和 `tests/test_m10_gate_consistency.py:618` 分别覆盖显式发现与裸命令，均要求历史栏通过、当前栏拒绝。
- **P2-4｜非 UTF-8 stderr：已闭环。** `src/codist/closure.py:591` 对输出按替换策略解码；`src/codist/closure.py:712` 单独按字节读取 ID 记录。`tests/test_m10_gate_consistency.py:619` 覆盖非 UTF-8 stderr，`tests/test_m10_gate_consistency.py:643` 覆盖记录本身无法解码。下列记录**写入**故障与此不同。

**剩余发现**
- **P1｜零用例误报绿灯。** `src/codist/closure_policy.py:33` 只按 `wasSuccessful()` 返回 `0/1`。例如 `discover -p never_matches_*.py` 没有发现用例且没有跳过项时，CPython 3.12 原生命令退出 `5`，包装器却返回 `0`。`src/codist/closure_model.py:307` 对普通 `expect_exit=0` 证据直接按退出码判定，不要求 ID 记录，因此两栏都可能误放行。应保留原生退出语义，并补零匹配端到端断言。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/main.py))
- **P2①｜共享包装类仍可让不同文件的测试配对。** `src/codist/closure_policy.py:29` 使用 `getsourcefile(type(t))`。若两个模块各自定义 `test_bug`，再由 `load_tests` 用仓内同一个 `FunctionTestCase` 子类包装，类文件相同，而继承的 `id()` 只返回函数名；两条记录都会是 `shared.py::test_bug`。历史栏因此会把不同函数当作同一探针。应核对被包装函数的来源，不能确定时不配对，并补这个反例。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/case.py))
- **P2②｜测试看到的命令行已改变。** `src/codist/closure_policy.py:28` 只为 `TestProgram` 构造局部 `argv`，没有更新测试模块实际读取的 `sys.argv[0]`。原生入口把它设成 `<解释器名> -m unittest`，而 `src/codist/closure.py:694` 用 `-c` 启动。读取该值的 `load_tests` 可以选出不同套件；即使同次记录，也不是原命令会执行的成员。应补原生与包装入口的选例一致性断言。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/__main__.py))
- **P2③｜记录写入失败会改写测试结果。** `src/codist/closure_policy.py:32` 在测试成功后写记录，但未捕获 `OSError`。临时盘写满时，本应退出 `0` 的测试进程会因记录写入异常而退出 `1`；在 `src/codist/closure_model.py:307`，这甚至可以满足一条没有 `expect_code` 的 `expect_exit=1` 证据。写入失败应只导致“无 ID 记录”，不能改变原退出码。
- **P2④｜空任务输入绕过未知策略拒绝。** `src/codist/closure_model.py:724` 的 `l1_closure` 只在逐任务调用 `_task_findings` 时校验策略。传入空 `tasks`、空 `acs` 和 `policy_id="future@99"` 会返回空 findings，而不是 `E_FIELD_OUT_OF_RANGE`。应在入口先校验默认策略；`tests/test_m10_gate_consistency.py:751` 的现有断言未覆盖空任务分支。

本次仅静态复核，未修改文件、未运行测试套件；除以上五项外，七文件范围内未发现其他 P0/P1/P2/P3。