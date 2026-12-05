STATUS: blocked

# DRW-0047/T05 — propose(continue)

派工：`D-d7cb2874210f44cc810205723ed8f99a`；运行：`fa24038f6e434504b89c216b534b7cae`。

只改共享夹具 `tests/test_supervisor_wake.py:89`、`tests/test_supervisor_wake.py:136`、`tests/test_supervisor_wake.py:198`：保留缺省 `read_only=False`，从日志目录名补缺失 run ID，并在 in-process 评审 runner 内绑定假评审适配器。与本任务修改前的源码绑定对照，全部 217 条断言节点不变；未改预算套件、生产代码、门禁、账本、图纸、注册或队列，也未执行 Git 写操作。

| 门禁 | 意图 | 命令 | 实际退出码 | 输出 | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| C-01 | green | `{python} -m unittest tests.test_supervisor_budget` | `1` | `run/C-01-fa24038f.out` | `874995cf4f13cdb468fb8538773664c3b7c4494c35fc3afa6f4f9545928118f7` |
| C-02 | green | `{python} -m unittest tests.test_supervisor_wake` | `0` | `run/C-02-fa24038f.out` | `7f3eb3d8dc93ec721c8445de91ae4e8329bc055d47b7ba132842e9cae0c7a56d` |
| C-03 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | `0` | `run/C-03-fa24038f-recheck.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- C-01 跑完 15 条，13 通过、2 失败、0 error。两条失败是配置 roundtrip：沙箱拒绝 Windows 打开默认临时目录的用户目录父级（WinError 5），不是夹具回归。诊断见 `run/C-01-config-host-temp-diagnostic-fa24038f.txt`。
- 原 1 fail / 2 error 对应的三条回归全通过（`run/C-01-original-regressions-fa24038f.out`）；三条配置用例改用隔离临时目录单独跑也全通过（`run/C-01-config-isolated-control-fa24038f.out`）。分开通过不替代 C-01。
- C-02 30/30，包含 T04 替换唤醒包用例；C-03 findings 为空，有既存预算未校准警告；AC-206 四条全绿（`run/AC-206-fa24038f.out`）。

建议督导在有可用仓外临时目录的授权环境，以同一补丁完整复跑 C-01；通过后再启动宿主自评审。本轮未请求评审、未写 `report.md`、未声明验收。
