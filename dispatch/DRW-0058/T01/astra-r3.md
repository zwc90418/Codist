verdict: fail  
counts: P0=0, P1=0, P2=4, P3=0

R2 五项中，**四项已闭环，P2-2 部分闭环**。小写类名和 `--help` 两个原反例均已修复，但历史栏仍有四种把无关绿灯当作红探针覆盖证据的路径。它们影响历史判定，不代表当前栏也会放行。

**R2 逐项复核**
- **P1｜已闭环。** 激活版缺 `drawing.validated` 时，只要该图已有生命周期事件，默认 `accept_code` 和显式传 `basis` 都报 `E_LEDGER_SCHEMA`；无图事件的旧夹具仍走兼容分支。实现：`src/codist/closure_policy.py:189`；两条拒绝路径的断言：`tests/test_m10_gate_consistency.py:370`。
- **P2-1｜已闭环。** 先核对顶层 `policy_id`、`red_refs`，再核对显式 `basis`；合法 `basis` 不再遮蔽矛盾输入。实现：`src/codist/closure_policy.py:202`；两个组合反例：`tests/test_m10_gate_consistency.py:331`。
- **P2-2｜部分闭环。** `tests/test_m10_gate_consistency.py:536` 已覆盖小写类名、过滤开关和 `--help`，但未覆盖下列四条误判路径。
- **P2-3｜已闭环。** 同一份 `unreachable_gaps` 进入主 L1 和两栏 `findings`，两栏均从各自的 `findings` 派生 `gaps`、`ok`。实现：`src/codist/closure.py:1199`、`src/codist/closure.py:1221`、`src/codist/closure_policy.py:354`；严格模式断言：`tests/test_m10_gate_consistency.py:581`。
- **P2-4｜已闭环。** 错误码取决于去掉 `basis` 后是否仍有顶层形状错误，不再匹配提示文案。缺 `task_id` 与仅 `basis` 类型错误分别保留 `E_SEGMENT_TAMPERED`、`E_LEDGER_SCHEMA`，写入和回放都有断言。实现：`src/codist/ledger_core.py:428`；断言：`tests/test_m10_gate_consistency.py:413`、`tests/test_m10_gate_consistency.py:438`。

**剩余四条 P2**
1. **未验证命令入口。** `src/codist/closure_policy.py:233` 从任意位置的 `unittest` 开始解析。例如绿命令 `{python} -c pass unittest tests.test_alpha` 只执行 `pass`，却能给 `tests.test_alpha.Case.test_bug` 配绿。应先确认实际入口是 `-m unittest`。
2. **嵌套包仍会被当作模块。** `src/codist/closure_policy.py:262` 把 `tail[0]` 固定当作文件名。若红目标 `tests.test_group.check_inner.Case` 实际位于 `tests/test_group/check_inner.py`，`discover -s tests -t . -p test*.py` 不匹配 `check_inner.py`；其他测试跑绿时，历史栏却因 `test_group.py` 匹配而放行。应使用可核实的模块路径，无法区分包与模块时保留缺口。
3. **绝对发现目录被当作仓内相对目录。** `src/codist/closure_policy.py:255` 对 `-s`、`-t` 使用 `strip("/")`，把 `-s /tests -t /` 判成 `-s tests -t .`。外部目录中的同名套件跑绿，不能证明覆盖仓内红探针。应在归一化前拒绝未绑定仓根的绝对路径。
4. **点号前缀不等于套件包含。** `src/codist/closure_policy.py:278` 允许 `{python} -m unittest tests` 给 `tests.test_alpha.Case.test_bug` 配绿。若 `tests/__init__.py` 仅导出另一个通过的用例，该命令可成功退出，却不会自动发现 `test_alpha`。非 `discover` 分支也应要求可核实的模块或测试类包含关系。

建议将这四例加入 `tests/test_m10_gate_consistency.py:536` 的反例表，均断言历史栏保留缺口。本次仅静态复审指定写集；未修改文件，未运行测试套件。