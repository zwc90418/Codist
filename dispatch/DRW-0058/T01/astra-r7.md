verdict: fail  
counts: P0=0, P1=0, P2=4, P3=0

**R6 的原反例已覆盖，但 P2 未彻底闭环。** `tests/test_m10_gate_consistency.py:579` 已覆盖模块 `load_tests` 固定排除 `test_bug` 的情形，并在 `tests/test_m10_gate_consistency.py:609` 断言两栏均不通过。剩余问题是：历史栏拿到的 ID 仍不一定属于**那次实际退出 0 的绿灯运行**。

- **P2-1｜事后重收集可能误放行。** `src/codist/closure.py:762` 先执行证据命令，`src/codist/closure.py:765` 再开进程收集 ID。例如，`load_tests` 根据临时标记选例：绿灯首次只选 `test_smoke`，该用例运行时创建标记；第二次收集才选入 `test_bug`。此时历史栏会通过，实际绿灯却没收集红探针。应从产生退出码的同一次运行记录套件成员；拿不到就保留缺口。
- **P2-2｜不同测试文件可以产生相同 ID。** `src/codist/closure_policy.py:277` 只比较 ID 字符串集合。红、绿分别用 `discover -s suite_a` 和 `discover -s suite_b` 时，如果两目录各有一个 `test_alpha.py`，都定义 `Case.test_bug`，两个不同用例都会得到 `test_alpha.Case.test_bug`。应同时核对相对快照根的来源文件；来源不明不配对。([docs.python.org](https://docs.python.org/3.12/library/unittest.html?utm_source=openai))
- **P2-3｜无参数的合法绿灯会被误拒。** `src/codist/closure_policy.py:226` 要求至少四个 token，漏掉了 `{python} -m unittest`。它与显式 `discover` 等价，却不会进入收集；在无 basis 的历史任务中，仅改变这两种等价写法就可能改变结论。应接受空参数列表，并补等价正例。([docs.python.org](https://docs.python.org/3.12/library/unittest.html?utm_source=openai))
- **P2-4｜收集输出解码失败会中断收口，而不是保留缺口。** `src/codist/closure.py:751` 用 `text=True` 解码两个输出流，但只捕获超时和 `OSError`。例如在 UTF-8 的 POSIX 环境中，模块导入时向 stderr 写一个非 UTF-8 字节，即使测试退出 0，收集端也会抛出 `UnicodeDecodeError`，两栏都无法生成。应按字节捕获，只解码承载 ID 的 stdout；解析失败按无证据处理。

七文件范围内未见其他 P0/P1/P2/P3。本次仅静态复核，未修改文件，未运行测试套件。