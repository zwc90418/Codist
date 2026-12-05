**结论：r5 的 P2 已修掉；仍有 P1 ×1，暂不可收口。未发现其他 P0/P2 判据缺陷。** 本轮只读审查，未跑测试套件。

**P1：pytest 的三个内置别名仍能绕过“非执行模式”检查。**

位置：[drawing_selfproof.py:335](/F:/codist/src/codist/drawing_selfproof.py:335)、[drawing_selfproof.py:369](/F:/codist/src/codist/drawing_selfproof.py:369)。

| 漏掉的选项 | 实际模式 |
|---|---|
| `--collectonly` | `--collect-only` 的别名，只收集、不执行。([raw.githubusercontent.com](https://raw.githubusercontent.com/pytest-dev/pytest/8.3.5/src/_pytest/main.py)) |
| `--setupplan` | `--setup-plan` 的别名，只展示计划。([raw.githubusercontent.com](https://raw.githubusercontent.com/pytest-dev/pytest/8.3.5/src/_pytest/setupplan.py)) |
| `--setuponly` | `--setup-only` 的别名，只执行 fixture，不执行测试函数。([raw.githubusercontent.com](https://raw.githubusercontent.com/pytest-dev/pytest/8.3.5/src/_pytest/setuponly.py)) |

例如 `e2e.cmd="{python} -m pytest --collectonly tests/test_ledger_rotate.py"`，配正确的 `covers="codist.ledger"`：当前静态逻辑只给 `W_E2E_COVERS_DECLARED`。但成功收集到用例且无收集错误时，该命令可退出 0，完全不执行用例。([raw.githubusercontent.com](https://raw.githubusercontent.com/pytest-dev/pytest/8.3.5/src/_pytest/main.py))

原因是三种别名既不在表中，也不是表内连字符写法的前缀，`info.startswith(option)` 捕获不到；普通入口与引用入口共用此缺陷。

**可执行修法：**把三个别名明确加入 pytest 分表，或先按运行器将已知别名归一化，再判断模式。两个入口都补三种别名的拒绝用例，并保留正常执行选项的放行用例；`--setupshow`／`--setup-show` 会继续执行测试，不应一并拒绝。([raw.githubusercontent.com](https://raw.githubusercontent.com/pytest-dev/pytest/8.3.5/src/_pytest/setuponly.py))

其余核对结果：

- **r5 修复：**长选项已按运行器分表；`unittest --ver`、`--c` 的两入口正例齐全，引用入口也补了 `--durations -1`。未再发现受支持内置正常命令的确定性误拒。【对应测试：[普通入口:255](/F:/codist/tests/test_drawing_selfproof.py:255)、[引用入口:487](/F:/codist/tests/test_entrypoint_reference.py:487)】
- **严格放宽、旧同签名路径：**同签名仍先返回；新增模式检查只作用于 covers 出口。[实现:451](/F:/codist/src/codist/drawing_selfproof.py:451)
- **union 来源：**直接合并九份既有闭集；包含 sources、milestones；缺码、伪造码反例及 union 防漏测试存在。[登记表:41](/F:/codist/src/codist/code_registry.py:41)
- **covers 绕过面与两向测试：**显式 `-m`、非空声明、模块点号边界、产品命令拒绝、引用链最终 invoke 均已覆盖；当前缺口是上述别名。[普通入口测试:182](/F:/codist/tests/test_drawing_selfproof.py:182)、[引用入口测试:427](/F:/codist/tests/test_entrypoint_reference.py:427)
- **静态边界文档：**配置、插件、加载逻辑、全跳过及真实模块覆盖关系仍交收口执行／人工确认；[文档:175](/F:/codist/docs/DRAWING-CODES.md:175) 已明确，不另列缺陷。三个显式内置别名属于可静态修复项，不能归入该边界。

现有日志确认 104 tests OK；全量 2559 tests 的九条失败段与基线一致，但不能覆盖未写入测试的上述模式。另外，[receipt.md:117](/F:/codist/dispatch/M6-fix/N1N2N3/receipt.md:117) 已预填“r6 零问题、可收口”，须按本轮实际结论更正。