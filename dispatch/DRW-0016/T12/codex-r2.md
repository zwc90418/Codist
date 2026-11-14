P0: 0  
P1: 3  
P2: 2  
结论: **不可收口**

P1：

1. **实际绑定仍可跳过，r1 P1-3 未关闭。** [review_checks.py:1280](/F:/codist/src/codist/review_checks.py:1280) 仅在提供 `artifact` 时核实际绑定；省略它，形状合法的报告仍可凭虚构哈希通过注册门。此外，[上游检查:1501](/F:/codist/src/codist/review_checks.py:1501) 只核报告列出的 pins，没有核必需集合，删除全部 pins 可跳过上游检查。最小修法：注册放行必须提供独立 artifact/scope，并从制品取得必需 pins 核完整性。现有 c10 未覆盖这两条路径。

2. **超期转债后仍可未经裁决核销，r1 P1-4 未关闭。** [review.py:1791](/F:/codist/src/codist/review.py:1791) 将超期争议改回 `open`；[close_p2:633](/F:/codist/src/codist/review_debt.py:633) 和 `set_status` 仅对当前 `argued` 检查裁决。因此 `argue → argue_overdue → close_p2` 无需 `finding.adjudicated` 即可解除阻塞。最小修法：按账本中的未裁决争议检查核销资格，不依赖当前状态。c2/c3 分别测试，遗漏了这条组合路径。

3. **无摘要计划删除 ARCH pin 仍放行，r1 P1-6 未关闭。** [review_store.py:694](/F:/codist/src/codist/review_store.py:694) 只有事件含 ARCH 且计划 ARCH 可解析时才比较；删除或破坏计划 `arch` 后，检查直接跳过，`plan_binding` 仍返回降级成功。最小修法：事件含 ARCH 时，计划缺失、形状错误或不匹配均拒绝；同时执行计划 schema 的必需 pin 约束。现有 c5/c6 夹具没有 ARCH，覆盖不到。

P2：

1. **有效豁免仍挡真实派工。** [dispatch.py:444](/F:/codist/src/codist/dispatch.py:444) 调用 `gates(root)` 没有传 `now`；即使 `once` 注入了时钟，有效的 waived P1 也必然被拒。最小修法：把派工时钟传到门禁，并用 `dispatch.once` 验证未过期放行、过期拒绝。当前 c8 只直接调用 `gates`。

2. **“已清”查询仍把过期豁免永久视为已清。** [counts_as_cleared:1754](/F:/codist/src/codist/review.py:1754) 仍按 `CLEARED_STATUSES` 判断；[open_severity:597](/F:/codist/src/codist/review_debt.py:597) 同样排除全部 waived。结果与门禁的到期语义矛盾。最小修法：这些查询也注入 `now`，统一调用 `cleared`。

r1 逐条复核结果（实现静态复核）：

| r1 项 | 结果 |
|---|---|
| P1-1 缺报告绕过 | 按本轮明确的兼容边界已修 |
| P1-2 CLI 定义顺序 | 已修，入口位于末尾 |
| P1-3 实际绑定 | 未关闭，见 P1-1 |
| P1-4 裁决前核销 | 未关闭，见 P1-2 |
| P1-5 重复登记降级 | 原降级路径已修 |
| P1-6 无摘要 pin/计数 | 部分修复，见 P1-3 |
| P1-7 遗忘旧拆分建议 | 已修 |
| P2-1 降级未进 gates | 已修 |
| P2-2 豁免到期 | 门禁已修，查询仍有遗漏 |
| P2-3 waived 解释不一致 | 核心判据已修，真实派工接线遗漏 |
| P2-4 跨 PRD 裁决串用 | 已修 |

七问复核：

1. 三个指定消费者已接入 `gates`；`closure_gate` 是内部委托。`prd.py::_review_gate` 仍是范围外既有路径。不能宣称全仓注册已统一。
2. `closure.check/confirm`、公开 `run_cases` 均先判门；内层 `_run_cases` 在这些路径上不构成绕过。既有接缝测试未修改。
3. argue 不改 severity/owner/due，未发现新增裁决写入或唤醒调用；但超期后的裁决前核销仍可绕过。
4. 正常合同调用满足机械筛、不同通道、仍反驳才问人；每次发回自查计一次重派，争议未收口时拒绝推进。
5. 两种历史 schema 仍可读，显式作为注册/派工依据会被拒。当前历史候选累计去重为 **103 条**，未见裁决文件，均挡收口；rev29 是 41 条、rev31 是 44 条，最新展示不能替代历史未决集合。
6. 摘要生产侧与 ledger 校验已接通，同计数修改可判 stale；无摘要降级和债行已进入 gates，但 ARCH pin 缺失仍漏检。降级债不会自动落表阻塞 M6。`ledger_core` 的兼容修改可接受。
7. 未发现修改既有测试断言、增加跳过或伪造证据的迹象；main 探针仍无条件红，P2-DEBT 仍空。16 份输出哈希全部匹配日志，但仍是旧的 **2842 项**结果，尚不含本轮新增三个测试，不能据此认定 r2 已验证。

本轮未运行测试套件，未修改文件。