# DRW-0064/T01 Batch 2 独立只读复审

你是独立 reviewer。仓库根为当前工作树。只读：不改任何文件、不写账本、不跑测试套件、不做 Git 写操作、不请求其它 agent。你必须自行读代码与证据，不能把 worker 或督导的结论当事实。

## 复审对象与权威

- 当前批次：`dispatch/DRW-0064/T01/adjudication-root-convergence-batch2.md` 的九项契约裁决。
- 上位方案：`dispatch/M10/root-convergence-final-plan.md`。
- 已完成前置：`dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-verified.md`；Batch 1 R1–R3 不得回归。
- 本轮实施收据：`dispatch/DRW-0064/T01/receipt.md` 第十八节。
- 本轮 worker 阻塞说明：`run/workers/992e419e00c345b1859b192bab07edef/blocked.md`。
- 操作员授权：`dispatch/M10/operator-authorizations.md` 的 2026-12-10T02:34:56、07:26:13、07:34:03 三节。
- C-01 历史红证仍缺，按已批准一次性例外保持 `missing/open + operator-waived`；不得要求伪造历史证据，也不得把当前绿输出冒充历史红证。

## 实际写集

生产 21 文件：`ledger_write_tx.py`、`ledger_store.py`、`registration_transaction.py`、`prd.py`、`arch.py`、`arch_register.py`、`arch_snapshot.py`、`milestones.py`、`drawing.py`、`drawing_rituals.py`、`prd_registry.py`、`drawing_archive.py`、`ownership.py`、`plan_inputs.py`、`review_record_gate.py`、`review_checks.py`、`review_store.py`、`doc_snapshot.py`、`arch_evidence.py`、`arch_ratchet.py`、`drawing_relations.py`。

测试 14 文件：新增 `tests/test_registration_write_tx.py`，更新 `tests/test_ledger_write_tx.py`、`tests/test_ledger_time_view.py`、`tests/test_registration_transaction.py`、`tests/test_arch_ratchet_anchor.py`、`tests/test_document_registration_cutover.py`、`tests/test_drawing_archive.py`、`tests/test_milestones_confirm.py`、`tests/test_ledger_view.py`、`tests/test_arch_snapshot.py`、`tests/test_prd_register.py`、`tests/test_prd_register_review_gate.py`、`tests/test_drawing_amend.py`、`tests/test_m10_waiver.py`。

`ledger_core.py` 与 `drawing_registry.py` 本轮零改动。额外 `arch.py` 只为 ARCH 注册隐藏/延期 CLI 返回 4。

## 必查问题

1. 中央事务是否真正由事件唯一提交；业务回调是否只消费不可变 `WriteView.visible`，物理尾是否仅用于 CAS/后缀冲突。
2. 五类入口（PRD register/resign、ARCH、milestones、drawing）的可见首写、可见重放、隐藏同写、隐藏异义、相关后缀冲突、CAS 竞争是否分别正确；隐藏/延期是否绝不发布投影或返回假成功。
3. PRD/ARCH/milestones/drawing 的事件前不可变快照、事件可见后确定性投影、崩溃恢复、快照丢失/篡改 fail-closed、同字节复用/异字节拒绝是否成立；孤儿是否不会被覆盖或自动删除。
4. Phase A/B/C 是否遵守锁外准备、锁内仅验链/读钟/CAS/纯前件/有界快照 hash、锁外投影；是否存在普通文件 IO、全树扫描、子进程或投影应用进入账本锁。
5. `semantic_match` 是否逐字段符合裁决 §2.8；PRD/ARCH 重放是否错误覆盖首注册快照。
6. N-01 隐藏 grant 是否不能批准 ratchet/provisional/waiver；N-04 PRD 重签是否用 `view.stamp_at` 且隐藏不写正文；N-05 是否按精确 `finding_hash` 豁免而非放宽为同 code。
7. 低层 `record_grant/record_waiver` 是否真的迁入中央入口；高层 `GrantCli.record` 是否按裁决留到 Batch 3。
8. 已迁移事件的公共 `append/append_planned` 是否拒写；AST 登记集、写边集、真实触发集是否一致。
9. 测试是否真正覆盖合同场景，是否存在弱化/删除既有断言、用夹具错误冒充红测、隐藏事实泄漏、锁内 IO 漏检或测试只验证实现自身循环。
10. 额外 `arch.py` 与测试写集扩张是否合理且不触碰禁写集；是否存在本批范围外的生命周期迁移。

## 输出格式

结论先行，中文。首行给 `VERDICT: pass` 或 `VERDICT: fail`，并给 `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`。

- 若无 P0/P1/P2，明确写“未发现 P0/P1/P2”。
- 每个 finding 必须给：级别、`file:line`、可复核触发路径/反例、为何违反上述哪条契约、最小修复方向。
- 不要把未运行的测试写成通过；不要仅因 C-01 历史原件缺失判 fail。
- 只输出评审报告，不修改仓库。
