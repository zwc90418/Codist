# DRW-0007：AC-95 / AC-96 分句对账

审计依据：PRD-0001 rev33 的 REQ-76/77、AC-95/96；授权为账本 seq 282。图纸仍为 `@5` rev3。原有定向测试通过 45 项，见 `run/02-target-tests.out`；下表的探针是一次性只读取证，见 `run/04-audit-probe.out`，不是新增回归测试。确认生产缺口后停止迁移和补测。

## AC-95（REQ-76）

| 分句 | 既有测试 / 缺口 | 实测与裁定 |
|---|---|---|
| ① 漏一条列表项 | `tests/test_claims_backfill.py::BackfillTest.test_partial_backfill_still_reports_the_rest` 断言未判条款 `E_CLAIM_UNDECIDED`，已认领 REQ 不被误报；文档夹具为手工组装。 | 临时 Markdown 中两个真实列表项，仅判第一条；只对第二条返回 `E_CLAIM_UNDECIDED`。 |
| ② 只判节不判条 | 无直接断言；`tests/test_claims_gate.py::GateTest.test_gate_findings_is_the_registration_entry` 覆盖未判条款的注册接线，不是仅判节场景。 | 仅在锚点写 `prd`，返回两条 `E_CLAIM_UNDECIDED` 和锚点 `E_CLAIM_SHAPE`。生产行为已实测，定点回归未补。 |
| ③ REQ 无条款认领且来源不在原子节 | `tests/test_claims_check.py::CheckTest.test_missing_claim_is_undecided_and_leaves_req_unclaimed` 断言 `E_REQ_NO_CLAIM`；`tests/test_claims_backfill.py::BackfillTest.test_atomic_section_covers_clauses_and_requirements` 锁定有效原子节放行。 | 只判节的临时夹具也点名 `REQ-1` 并返回 `E_REQ_NO_CLAIM`。 |
| ④ 正文改而标题不改 | `tests/test_claims_check.py::CheckTest.test_digest_drift_invalidates_the_verdict` 只测摘要漂移。 | 同标题、同条款 ID 真改正文：逐条判定从 `[]` 变为 `E_CLAIM_STALE`、`E_REQ_NO_CLAIM`；合法原子豁免在编辑前后均仍返回 `[]`。逐条路径已实现，原子节编辑失效缺失。 |
| ⑤ 原子节豁免缺 owner 或到期里程碑 | `tests/test_claims_backfill.py::BackfillTest.test_waiver_without_due_is_not_a_valid_atomic_section` 锁定缺到期里程碑；无独立缺 owner 断言。 | 缺 owner 和缺到期分别触发 `E_CLAIM_ATOMIC`，均未取得覆盖。缺 owner 回归未补。 |
| ⑥ 同输入两次切分与判定逐字节一致 | `tests/test_anchor_claims.py::ClaimTest.test_split_is_stable_and_covers_items` 仅比较切分对象；无直接双跑判定字节断言。 | 两次从同一 Markdown 切分，分别执行条款判定并序列化；两组 UTF-8 字节均相等，回归未补。 |
| ⑦ 存量回填清单可由当前 PRD 与讨论复算 | `tests/test_claims_backfill.py::RepositoryClaimsTest.test_every_clause_has_a_claim_and_no_orphans`、`tests/test_claims_backfill.py::RepositoryClaimsTest.test_every_claim_digest_matches_the_current_text`、`tests/test_claims_backfill.py::RepositoryClaimsTest.test_gate_is_clean` 核对已保存账本，不复算棘轮清单。 | 不读已保存的 claims，复算出 1,335 个条款骨架及 152 条未认领 REQ；未找到按回填阈值区分高密度节和可豁免节的生产输出。见 `blocked.md`。 |

## AC-96（REQ-77）

| 分句 | 既有测试 / 缺口 | 实测与裁定 |
|---|---|---|
| ① 结构重复被拒 | `tests/test_duplicate_req.py::DuplicateTest.test_structural_duplicate` 只断言归一化正文重复的 helper 结果。 | helper 返回 `E_REQ_DUPLICATE`，PRD 机器块 list 判定却没有 finding；生产注册链未接该 helper。不同正文、同锚点及同验收命令的第二条结构判据也未实现。 |
| ② 近似重复只入待处置，不直接拒 | `tests/test_duplicate_req.py::DuplicateTest.test_near_duplicate_is_warning` 断言 `warn`；`tests/test_evaluate.py::PendingReviewTest.test_mergeable_duplicate_is_pending_while_machine_is_green` 断言待处置与机器绿并存，但现有夹具本身是等价正文、不同锚点。 | 另用文本相似但不等价、共享锚点、不同验收命令的夹具：出现 `merge_decision`，list 机器门无 finding。 |
| ③ 待处置无结论时拒绝注册 | 无对应断言；② 的评估待处置不是注册拒绝。 | 共享锚点候选出现在 `review.pending`；源码追踪显示实际 PRD 注册路径不核 `merge_decision`，`合并/保留` 的结论及依据也不被消费。未执行注册。 |
| ④ 不同锚点、不同验收的相似 REQ 不误拒 | 无直接 PRD 门测试；现有评估夹具未同时区分正文和验收命令。 | 不同锚点、不同验收命令的相似对在 list 不误拒，但仍被误排入 `merge_decision`。狭义不误拒已观察到，REQ-77 要求的共享锚点约束未实现。 |
| ⑤ 同输入两次判定逐字节一致 | `tests/test_evaluate.py::DeterminismTest.test_same_input_twice_is_byte_identical` 比较整份评估报告的 UTF-8 字节；没有直接的结构拒绝双跑断言。 | 结构 helper 与共享锚点近似待办分别真跑两次，UTF-8 字节均相同；不等于注册判定可复现，定点回归未补。 |
