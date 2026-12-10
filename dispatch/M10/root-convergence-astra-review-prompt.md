# DRW-0064/T01 全写入口统一收敛方案：codex astra 独立审查

你是独立只读 reviewer。请审查 agy carbon high 的根治方案与督导修订稿，给出可执行的最终意见。不要修改任何仓库文件、不写 Git、不派工、不启动子代理。最终回复就是完整审查报告。

## 必读输入

1. `dispatch/M10/investigation-t01-root-convergence-carbon-high.md`（agy 原报告，SHA-256 `ff5df815c27ff97328d144c985c45f71c13cf7c86fb8c86865a134a0afc8c4fe`）。
2. `dispatch/M10/root-convergence-supervisor-review.md`（督导修订稿）。
3. `docs/codist_optimal_remediation_plan.md`（操作员指定统一计划）。
4. `dispatch/M10/operator-authorizations.md` 的 2026-12-10T01:47:51+08:00 节。
5. `dispatch/DRW-0064/T01/adjudication-fourth-bounded-repair.md`。
6. `run/workers/e7d44c2abcd34ce39af1481a090860d5/blocked.md` 与 `r4-readonly-probes.out`。
7. 当前源码，重点：`ledger_time_view.py`、`ledger_store.py`、`_ledger_recover.py`、`registration_transaction.py`、`dispatch.py`、`supervisor_wake.py`、`review.py`、`review_channel.py`、`grant.py`、`drawing.py`、`submit.py`、`review_debt.py`、`supervisor.py`、`supervisor_adhoc.py`、`closure.py`。
8. `tests/test_ledger_time_view.py` 的写入口登记与现有回归；`worker_receipt.py` 的红证逻辑；`ledger_shapes.py` 的 grant scope 闭集；`arch/ratchet.json` 与当前 ARCH 模块映射。

## 审查任务

操作员已明确：按“全部写入口统一收敛”的根治口径修；历史证据与工程严谨性缺失暂时授权绕过；尽量合法，不合法也可显式绕过。当前只审查方案，不实施。

请独立判断，不要默认 agy 或督导正确。重点：

1. 共同根因与写点规模是否准确；是否仍有未被覆盖的独立写入口或副作用入口。
2. 唯一写事务门禁的契约是否足够：锁、可见/物理双视图、前件、幂等、后缀策略、CAS、单时钟、写后可见性、隐藏事件重放。
3. 模块归属是否合理：
   - agy 主张把 IO 事务执行器放进 `_ledger_recover.py`；
   - 督导主张新建 `ledger_write_tx.py`（ledger/io），纯域类型留在 `ledger_time_view.py`。
   请给明确推荐与理由。
4. 兼容壳是否会留下后门：`Ledger.append` / `append_planned` 如何既兼容旧测试又禁止生产绕过？`gate_view()` 三元组是否应立即改为不可解包对象？
5. 文件副作用协议是否可行：outbox/replay、注册快照顺序、P2 债表、预算、队列、租约、closure 投影的崩溃一致性；是否仍有锁内文件 IO 或锁顺序死锁风险。
6. 六批迁移顺序是否合理，是否应调整；每批准出与回滚点是否清楚。
7. C-01 原红证缺失应走新增 `red_evidence_waiver@1` schema，还是 operator override；当前代码下哪条更小、更可审计。
8. 合法性/绕过矩阵是否诚实；是否错误声称“零 ARCH 影响”或“纯合法”。
9. 验收标准是否可行：agy 要求全量 unittest discover 全绿，但 B74 已有大量基线红；督导改为专项全绿 + 全量失败集合差分无新增失败 + HostReview P0/P1=0。请判断是否足够，是否还需哪些门。
10. 与 OP-00–OP-09 的对照应如何修正；哪些包被吸收、保留、延期或否决。

## 输出格式

中文，结论先行。包含：

1. 总体结论：推荐 / 有条件推荐 / 反对；
2. 已证实事实与 agy/督导报告中的错误；
3. 必须修改项（按严重度）；
4. 建议修改项；
5. 可接受项；
6. 最终推荐架构与分批顺序；
7. 仍需操作员拍板的事项（最多三项，给推荐）；
8. 不可绕过的安全底线；
9. 任何尚未验证、需要督导复跑的命令或测试。

不要只复述两份报告；必须给出独立判断、反例和文件级落点。
