B32 r1 三项 P1 已修复。授权现在绑定具体 dispatch/run，首次准入前会拒绝门禁输入漂移，模块型门禁从只读快照导入。同派工冷重放后，评审调用仍累计 1 次。

指定验证最终均退出 0。bundle 套件 15 项通过，state 套件 6 项通过，架构检查通过。bundle 首次运行遇到 Windows `host.key` 锁冲突，原样重跑通过，两次输出均已保留。

`supervisor_bundle.py` 恰好 400 行，P3 保留原实现。未写 Git，未运行全仓套件或自评审。修法、行号和原始证据见 [implementation-r1.md](F:/codist/dispatch/M10/toolfix-b32/implementation-r1.md)。