已有输出计数为 **10 条 block（1+1+7+1）**，未发现归因掩盖图纸问题。本轮三条检查均因 `py` 找不到 Python 未能运行。W-04“不追溯”、T02 保留 `requested`、C-08 显式列类已修正；引用集合也一致，但仍有以下问题。

- [P0] [§4.4、W-01/W-07](F:/codist/drawings/DRW-0020.md:511) — “两种输入”实际仍是同一种：W-07 将“两制品”绑定 `E_FIELD_OUT_OF_RANGE`，AC-166/c3 却要求 `E_DISPATCH_MULTI_ARTIFACT`；W-01 对闭集外类型也同时要求两个码。换测试名称没有消除合同冲突。— 改用真正不同的形状输入，例如 `artifacts` 非列表、`worker_type` 非字符串；合法形状下的业务错误保持原码，并明确调用入口与断言。

- [P1] [§5.2 与任务依赖](F:/codist/drawings/DRW-0020.md:176) — 跨图 `depends_on` 仍只在正文，机器块全部只有本图依赖；正文把能力表改动分给 T02，交付物却放在 T03；声称 Events 先于 Budget，实际步骤顺序相反。— 注册前选定施工路径，把外部依赖写入机器块，统一任务归属并重排步骤；不能留给施工 worker 修改图纸。

- [P1] [T03/D-05](F:/codist/drawings/DRW-0020.md:1261) — `ledger_shapes.py` 只安排新增 started/deferred 与 ended 引用，遗漏 ARCH §7.1 的 `requested` 可选字段。现有账本拒绝未知键，T01/T02 要求写入的三轴、`worker_md`、`config_digest` 无法通过真实账本。— 补齐 requested 字段形状，并安排在消费它们的验收之前；测试必须将真实生产者输出交给账本严格解析。

- [P1] [T02/D-04、T03 验收](F:/codist/drawings/DRW-0020.md:1035) — 对 `dispatch.once` 只安排三轴门，没有明确安排其写 started、连接单轮预算。现有 `once` 仍先运行 runner，再追加 requested/ended；Events 接受人工构造事件、Budget 测服务函数，都可能通过而生产路径仍坏。— 明确施工任务修改 `once`，增加真实 `once`＋假 runner／时钟验收：runner 执行时 started 已落账，结束后三事件同 ID，超时与预算口径成立。

- [P1] [T04/C-02、T05/C-02](F:/codist/drawings/DRW-0020.md:1388) — “无收据不得提交”和“缺锚点候选判定的讨论提交被拒”仍没有提交消费者及接线任务。仅测试 `check_receipt`／权限函数，可以在提交入口完全缺失时绿，r1 指出的提交接缝未修完。— 明确与 DRW-0021 提交入口的接口、施工任务和验收前置；拆分基础实现与提交集成验收，避免循环依赖及用纯函数测试冒充入口拒绝。

- [P1] [T06/D-02](F:/codist/drawings/DRW-0020.md:1915) — C-09 新增 Docs，但本任务仍明确“不新增断言”，`must_not` 又限定只写收据与教学文档；前置任务也没有认领 Docs。新增检查没有可执行的实施归属。— 明确由哪个任务实现 Docs，同步修改交付物、写权与 `declarations.contracts`，要求文档缺失、缺节、缺命令时测试失败。

- [P2] [§4.4 码表债](F:/codist/drawings/DRW-0020.md:121) — “登记后 rev2 可把每条 negative 收紧到业务码”仍不成立：`code_registry` 明确排除 `flow_model.BLOCKED_CODES`，往该表登记不会让 `BLOCK_ROUTE_MISMATCH` 成为合法拒绝码。— 删除自动收紧承诺；保留独立形状负例，或明确另需经过审批的拒绝码登记机制变更。

VERDICT: changes-requested