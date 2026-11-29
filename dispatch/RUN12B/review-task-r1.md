# RUN12B r1：作者终态只读自评审

仅在 F:\codist_run12 读本任务相关文件，禁止读取 F:\codist 下的任何外部制品，不改文件、不写账本、不跑会写门禁日志的命令，不启动委派。不将作者审批等同独立终审。工作目录 F:\codist_run12。上班的 r4 不算本班评审。

1. 评终态 drawings/DRW-0001.md、注册的 PRD、ARCH、M1 计划：scope、每个 AC/case、上下游 pin、步骤 do/intent/expect（red 不能作绿证据）、25 个负例码是否归给真实的边或有说明的映射，e2e / invoke 语义，以及是否有为了过门而退化。区分冻结工具已有行为（tool/src/codist 可读）和预定实现，不假称任何测试已运行。
2. 复算 run/gates.log 的所有 RUN12B 行及非零、full 次数，逐份核对 run/calls/00–05 的输出（00 是已有移交占位）及 run/first-round.json 和 run/calls/RUN12B-worker-report.md、RUN12B-receipt.md。检查 findings 计数、fix 与实际改动、图纸统计。草案报告中待填写的自评审结果不算缺陷。
3. 以 drawings/REGISTRY.json、ledger/HEAD.json、ledger/current.jsonl 和工具快照交叉核对注册确实发生、rev 和 hash 匹配、干跑 at 不晚于签署和注册；禁止对已注册 rev1 直接改写。
4. 代签范围仅 2026-11-29 授权 F:\codist_run12 的 DRW-0001 rev1；必须由 02 full 缺签触发、by 为 supervisor、at 带 +08:00、hash 等于工具值；capability_ref 必须逐字为：

operator@2026-11-29:RUN12 冷启动复跑授权（RUN12B 为同一授权的门禁注册续跑）；范围仅 F:\codist_run12 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。

输出中文，给 pass 或 fail、P0/P1/P2/P3 各级计数、每个发现的路径与行号、事实或合同反例和最小修复。分清静态证据与实跑缺口。未发现缺陷才能给零计数；不要虚构命令或缺陷。
