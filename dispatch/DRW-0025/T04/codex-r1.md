**STATUS: blocked · PROPOSE: repair**

`E_DEPENDS_CYCLE` 已按 R1 接入队列，并登记到 `OTHER_CODES` 和 §9.9，`fix` 逐字一致。`E_SUPERVISOR_QUEUE_CYCLE` 保留为 T01 预留码，T04 不使用。`EDIT_CANDIDATE` 已含该码，无需变更。

- **主阻塞**：`dispatch/DRW-0025/T04/run/00-codes.out:1` 为 `exit=1`。`E_DEPENDS_CYCLE` 原已在 `DRAWING_CODES`，全仓并集修改前后都是 309 个码；加入 `M9_SUPERVISOR_CODES` 后，冻结断言把它当成全仓新增，扣除后得到 274 而非 275。建议授权仅拆开 `OTHER_CODES` 新增与全仓并集净新增的计算，保留全部 `PRE_T1_*` 冻结值和摘要断言。
- 队列 7 项测试通过，架构检查 0 错误、2 告警。定向套件另有 2 项配置写入因权限失败。阶段委派和收口只验证了分流，尚未验证自动推进及 L4 唤醒。
- 只读评审启动被拒，未生成 `report.md`；原 `blocked.md` 未改，本轮未写 Git 或仓库账本。