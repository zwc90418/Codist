结论：**r2 的 P1 只修复了已列举形式，尚未彻底修掉；不可收口。仍有 P1 ×1，未发现其他 P0/P2。**

**P1：covers 仍接受不执行测试用例的模式。**  
位置：[drawing_selfproof.py:327](F:/codist/src/codist/drawing_selfproof.py:327)、[drawing_selfproof.py:350](F:/codist/src/codist/drawing_selfproof.py:350)。

当前只对完整 token 做集合匹配，以下形式仍会放行：

| 命令参数 | 实际行为 |
|---|---|
| `pytest --fixtures` / `--funcargs` | 列出 fixture 后成功退出 |
| `pytest --fixtures-per-test` | 列出用例使用的 fixture，不运行用例 |
| `pytest --setup-plan` | 展示计划，不执行测试 |
| `pytest --setup-only` | 执行 fixture 设置与清理，不执行测试函数 |
| `unittest --he` / `-vh` | 帮助长选项缩写／短选项组合，打印帮助并退出 0 |

例如，`invoke="{python} -m codist.ledger rotate"`，配上 `e2e.cmd="{python} -m unittest --he"`、`covers="codist.ledger"`、`expect_exit=0`，静态追踪仍只产生 `W_E2E_COVERS_DECLARED`。本机 Python 3.12 的 `unittest/main.py` 使用默认 argparse；其默认允许长选项缩写和短选项组合，支持上述反例。

**可执行修法：**仅在 covers 新出口补齐 pytest 非执行模式，并按运行器的参数语义识别 unittest 帮助缩写和短选项组合；不能只继续添加完整 token。普通入口、引用入口均补这些反例，保留真实测试命令的正例。引用入口本轮测试实际没有 `--version`，也应补齐。

其余核对结果：

- **严格放宽：**旧同签名判断在新检查之前返回，未被改严；常规 unittest/pytest 测试命令仍可放行。
- **union 来源：**直接合并既有码表，已包含 sources、milestones；缺码、伪造码仍拒绝。
- **covers 边界：**显式 `-m`、非空声明、模块点号边界、产品命令拒绝、多跳引用最终 invoke 均有对应检查。
- **两向测试：**已有放行与拒绝断言，但未覆盖上述绕过形式。
- **证据：**定向日志为 104 tests OK；全量日志为 2557 tests、9 failures，九项失败详情与基线一致。本次只读核查，未运行测试套件。