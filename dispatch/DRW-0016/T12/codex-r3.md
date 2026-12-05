P0: 0  
P1: 2  
P2: 1  
结论: **不可收口**

P1：

1. **独立 artifact 仍可缺失关键字段。** [review_checks.py:1426](/F:/codist/src/codist/review_checks.py:1426) 在调用方未给路径时回退到报告自己的路径；身份比较跳过缺失字段，独立哈希也是可选检查。因此，传入仅含 `scope` 的 artifact，合法报告仍可通过，目标身份和文件由报告自行指定。最小修法：先验证独立 artifact 的必需字段，至少包含 `kind/id/rev/path/scope`；缺字段即拒，目标路径不回退到报告声明。

2. **超期争议仍可通过重复登记直接核销。** [review_debt.py:879](/F:/codist/src/codist/review_debt.py:879) 在既有状态为 `open` 时直接采用传入行的状态。因此 `argue → argue_overdue → add_rows(同 ID、status=closed)` 不检查裁决即可落盘，随后门禁视为已清。`close_p2/set_status` 已修，但该入口遗漏。最小修法：登记合并不得自行进入已清状态，或统一调用包含账本裁决检查的状态迁移校验；补此组合路径的回归。

P2：

1. **正式证据与收据仍未更新到本轮。** [全量正式输出:75](/F:/codist/dispatch/DRW-0016/T12/run/90-unittest-all.out:75) 仍为 2842 项，[定向输出:19](/F:/codist/dispatch/DRW-0016/T12/run/02-review-gates.out:19) 仍只有 8 项，不含 c10–c12。虽然 [最新预检:75](/F:/codist/dispatch/DRW-0016/T12/run/90-precheck6.out:75) 已有 2847 项通过，但正式日志仍只有旧的 16 条记录，收据也仍写 2842 项、44 条未决。最小修法：完成所述重跑，由工具追加日志并更新收据。当前 16 份输出哈希均匹配，没有发现哈希伪造。

r2 五项逐条复核：

| 项目 | 结果 |
|---|---|
| P1-1 实际绑定/pins | 部分关闭：省略 artifact 已拒；必需 pins 来自注册制品；独立 artifact 字段完整性仍遗漏 |
| P1-2 超期后无裁决核销 | 两个指定入口已修；整体未关闭，遗漏 `add_rows` |
| P1-3 删除 ARCH pin | 已关闭；事件没有 ARCH 时不比较，保留历史兼容 |
| P2-1 有效豁免挡派工 | 已关闭；使用 `requested.at` 同一时钟，已有真实 `once` 用例 |
| P2-2 查询误判过期豁免 | 已关闭；统一调用 `cleared`，缺 `now` 按未清 |

七问复核：

1. 三个指定消费者接入同一 `gates`，`closure_gate` 是内部委托；`prd.py::_review_gate` 仍属范围外既有路径。`write_confirmation` 提供完整 artifact；dispatch/closure 不传报告，不受新增注册拒绝影响。
2. `closure.check/confirm`、公开 `run_cases` 均先判门。内层 `_run_cases` 在这些调用链上不构成绕过，既有接缝测试未改。
3. argue 保留 severity/owner/due，不新增裁决或唤醒；裁决前核销仍有上述合并漏洞。当前账本读取失败已返回 `None`，两个核销入口据此拒绝，用户特别指出的“失败返回空集”问题已修。
4. 正常合同调用满足机械筛先行、通道不同源、仍反驳才问人；每次发回自查计一次重派，争议未收口不得推进。
5. 两种历史 schema 仍可读，作为注册/派工依据会被拒。实际累计去重为 **103 条未决建议**；rev29 为 41、rev31 为 44。只取最新版会遗漏历史未决。
6. 有摘要时同计数修改可判 stale；无摘要返回可见降级及带 owner/due 的 P2 债。ARCH 缺失检查已修；降级债不会自动落表阻塞 M6。`ledger_core` 的兼容改动可接受。
7. 未发现削弱既有测试断言或新增跳过；main 探针仍无条件红，P2-DEBT 保持空仓。证据交付问题见上述 P2。

本轮仅静态只读复核，未运行测试套件、未修改文件。