verdict: fail  
counts: P0=0, P1=0, P2=4, P3=0

**R3 列出的四个原反例都已被拦截，但历史栏的套件覆盖判定尚未闭环。** 剩余 4 条 P2 都可能把没有运行目标探针的宽套件记为历史绿灯；未发现当前栏因此放行。

| R3 项 | 复核结论 |
|---|---|
| P2-1 命令入口 | **已闭环。** `src/codist/closure_policy.py:217` 从首个 token 严格匹配 `{python} -m unittest`；伪入口反例在 `tests/test_m10_gate_consistency.py:548`。 |
| P2-2 包与模块 | **部分闭环。** 已按实际 `.py` 文件名匹配，缺模块表也会拒绝。嵌套非匹配文件和缺表断言分别见 `tests/test_m10_gate_consistency.py:549`、`tests/test_m10_gate_consistency.py:582`。但文件存在不代表 discovery 会进入该目录。 |
| P2-3 路径归一化 | **原绝对路径与 `..` 问题已闭环，仓根绑定仍不完整。** `src/codist/closure_policy.py:240` 会拒绝绝对路径和父目录段；绝对路径反例见 `tests/test_m10_gate_consistency.py:550`。仍有两种路径解释与执行器不一致。 |
| P2-4 非 discover 包含关系 | **部分闭环。** 裸包 `tests` 被拒，合法模块覆盖只放行历史栏；用例见 `tests/test_m10_gate_consistency.py:551`，两栏断言见 `tests/test_m10_gate_consistency.py:578`。但类名前缀不能证明方法被选入套件。 |

**剩余 4 条 P2**

1. **Discovery 会跳过模块表已收录的目录。** `src/codist/closure.py:263` 用 `rglob` 收录 `tests/sub/test_probe.py`，`src/codist/closure_policy.py:255` 只检查目录前缀和文件名。若 `tests` 是普通包、`sub` 没有 `__init__.py`，探针可以按点名导入，但 Python 3.12 的 `discover -s tests -t .` 不会递归进入 `sub`；同级另有一个通过的测试就能制造假绿。应核实发现路径可达，无法核实时保留缺口。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/loader.py))
2. **省略 `-t` 被误判为显式绑定仓根。** `src/codist/closure_policy.py:229` 把 `t` 默认设为 `.`；实际 `discover -s tests` 默认以 `tests` 为顶层，按 `test_alpha` 而不是 `tests.test_alpha` 导入。若模块仅在以包名导入时注册目标用例，宽套件可只运行其他用例并成功。应按实际 `start` 推导缺省 `top`，再判断是否绑定仓根。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/loader.py))
3. **POSIX 上的反斜杠会被解释成另一个目录。** `src/codist/closure_policy.py:242` 把 `tests\sub` 改成 `tests/sub`，但执行器在 `src/codist/closure.py:503` 原样传递相对参数。在 POSIX 上，若同时存在字面名为 `tests\sub` 的测试包和正常的 `tests/sub`，前者的绿灯会被算给后者的探针。应拒绝有平台歧义的写法，或由 service 按执行平台解析后再传给 domain。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/loader.py))
4. **显式可运行的方法不一定属于类套件。** `src/codist/closure_policy.py:277` 会把 `tests.test_alpha.Case` 当作 `tests.test_alpha.Case.check_bug` 的覆盖。`unittest` 可以点名运行 `check_bug`，但默认加载整个 `Case` 时只选 `test` 前缀的方法；只要 `test_smoke` 通过，历史栏就会错误翻绿。应以实际选入的测试 ID 为证，或在无法证明包含关系时保留缺口。([raw.githubusercontent.com](https://raw.githubusercontent.com/python/cpython/3.12/Lib/unittest/loader.py))

本次仅静态复核指定写集，未修改文件、未运行测试套件。六个生产文件行数均与申报一致，未见 domain 层新增磁盘 I/O 或写集内越界改动。