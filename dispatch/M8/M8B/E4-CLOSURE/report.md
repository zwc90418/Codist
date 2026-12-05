**结论：申请 `propose(repair)`，E4 未达到全绿。** 全量实跑 3632 项，失败从 30 降到 10，0 errors、3 skips，无新增失败 ID。余下 10 项对应四组真实阻塞。12 道正式门禁全部退出 0，ARCH 单检退出 0；第五轮独立评审 P0/P1/P2 清零。

**红项清单**

原日志有 30 个失败块、27 个唯一测试 ID。下表按失败块列出，测试 ID 省略共同的 `tests.` 前缀。

| 测试 ID | 类 | 原断言摘要 | 改了什么 | 为什么不是放宽 |
|---|---|---|---|---|
| `test_arch_registry_complete.ArchRegistryCompleteTest.test_registry_matches_all_registered_revisions` | D | 注册表与实算投影逐项相同 | 未改 | 实际 26 项，实算 29 项；缺 rev29–31 |
| `test_arch_unblock.DrawingClockInjectionTest.test_bad_grant_shape_keeps_the_hold_and_its_code` | A | 坏授权须报 hold 和 shape 码 | 随 `1bd233c` 改用 major 夹具 | minor 已钉头按新规则直接放行；两个拒绝码仍原样断言 |
| `test_arch_unblock.DrawingClockInjectionTest.test_cli_list_and_full_branches_both_inject_the_clock` (`list`) | A | 有效放行、过期阻塞 | 同 `1bd233c`，用 major 隔离授权通道 | `list` 分支及有效、过期和诊断码断言全保留 |
| `test_arch_unblock.DrawingClockInjectionTest.test_cli_list_and_full_branches_both_inject_the_clock` (`full`) | A | 有效放行、过期阻塞 | 同 `1bd233c`，用 major 隔离授权通道 | `full` 分支及有效、过期和诊断码断言全保留 |
| `test_arch_unblock.DrawingClockInjectionTest.test_grant_removes_the_drawing_hold_until_it_expires` | A | 授权过期前解除 hold，之后恢复 | 同 `1bd233c`，用 major 隔离授权通道 | 仍精确检查过期码和 hold |
| `test_artifact_review.PrdOperatorConfirmationTest.test_current_prd_block_is_operator_signed` | D | 当前 PRD 由 operator 确认 | 未改 | rev37 的 `agent` 代签记录不能独立证明当版确认 |
| `test_artifact_review.PrdOperatorConfirmationTest.test_every_prd_revision_is_confirmed_by_the_operator` | D | 逐版核对账本签署者 | 未改 | 不给 rev37 增设无独立凭证的例外 |
| `test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable` | A | 合规 P2 报告可注册；未清 P1 拒绝 | 随 `ec9a6b7` 补三栏、五项护城河及 P1 证据 | 保留退出码、拒绝码及账本副作用断言 |
| `test_baseline_gate.BaselineGateTest.test_baseline_ids_are_present_and_pass` | A | 基线 ID 齐全且子套件通过 | 由 `99298ed` 对应的码数和契约文档修复带绿 | 不改 ID、子套件或聚合判据 |
| `test_capability_claim_binding.MigratedBaselineRatchetTest.test_injected_capabilities_each_report_no_req` | D | 恰好拒绝三个注入探针 | 未改 | 27 条发现含 24 条真实欠认领，不能滤掉 |
| `test_capability_claim_binding.MigratedBaselineRatchetTest.test_real_inventory_of_393_has_no_unclaimed_capability` | D | 冻结清单和实时清单计数一致、欠认领为零 | 未改 | 实际 459 对 428，且欠认领不为零 |
| `test_code_capability_trace.BaselineMatchesEnumerationTest.test_baseline_is_exactly_the_current_inventory` | D | 两个能力集合逐项相等 | 未改 | 不覆盖冻结基线或把集合比较改成计数比较 |
| `test_code_capability_trace.RepoLevelRatchetTest.test_new_code_without_a_real_claim_is_rejected` | D | 只报告注入的新码 | 未改 | 不屏蔽真实仓库发现 |
| `test_code_capability_trace.RepoLevelRatchetTest.test_real_claims_leave_the_frozen_baseline_green` | D | 真实未认领发现为零 | 未改 | 保留零发现门槛 |
| `test_code_capability_trace.RepoLevelRatchetTest.test_real_req_claim_makes_a_removed_baseline_item_pass` | D | 真实认领使移出基线的条目通过 | 未改 | 不把其他未认领能力排出断言 |
| `test_codes_have_fix.CodesHaveFixTest.test_count_matches_contract` | A | `CODES` 精确等于 32 | 随 `99298ed` 改为 35 | 仍做精确计数，新增三个预检阻断码 |
| `test_codes_have_fix.CodesHaveFixTest.test_every_code_is_in_the_contract_doc` (`E_PREFLIGHT_HEADER_MISSING`) | B | 契约包含该码 | 补触发条件与修复 | 测试不变 |
| `test_codes_have_fix.CodesHaveFixTest.test_every_code_is_in_the_contract_doc` (`E_PREFLIGHT_TEST_MISSING`) | B | 契约包含该码 | 补触发条件，区分拼写错误和指定文件缺失 | 测试不变 |
| `test_codes_have_fix.CodesHaveFixTest.test_every_code_is_in_the_contract_doc` (`E_PREFLIGHT_WRITE_UNAUTHORIZED`) | B | 契约包含该码 | 补触发条件，区分多余路径和授权依据无法核验 | 测试不变 |
| `test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint` | A | EP-02 输出 6 行、列出 4 张历史图 | 随 `prd.registered#325` 改为 8 行、6 张；新增 DRW-0011/0021 | 仍精确比对行数、标题和按序图纸 ID |
| `test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants` | B | 文档码、组、fix、owner 逐项匹配 | 从 `34af6eb` 码表投影补 18 行 | 原集合与逐字段断言不变 |
| `test_gate_decoupling.LegacyAndPlanned.test_c4` | A | 迁移前码表数量和摘要保持不变 | 单列 `34af6eb` 的 18 个评审码与 `054c3b9`/`99298ed` 的 4 个阻断码 | 只扣除逐项列明的增量，仍核原数量、原摘要和精确总量 |
| `test_gate_liveness.GateLiveness.test_c5` | D | AST 全码恰好被三类互斥覆盖 | 随 `34af6eb` 只登记有恢复实证的 JSONL 环境码；最终仍缺 33 码分类 | 候选清单、全集等式和零 override 判据不变；空文件反例保留 |
| `test_next_stage.StageBoundaryTest.test_real_root_enters_m8_drawing_after_m7b_closed` | C | M7B 刚关闭时进入 M8 首张出图 | 用 `a8957ae` 计划夹具与已验证账本前缀回放 `seq310` | 原阶段、动作、无当前图与阻塞理由断言均保留 |
| `test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist` | A | 无未登记的段名代码引用 | 随 `99298ed`/`c8e5558` 登记两处提示词负例引用与一处不存在性检查 | 只放行三个完整行，不放行文件或目录 |
| `test_prd_contract_baseline.RealPrdBaselineTest.test_baseline_items_match_findings_one_to_one` | A | 基线键与发现一一对应，57 键、117 发现 | 随 `ff16fae` 重冻为 53 键、109 发现 | 键集合相等与两个精确计数都保留 |
| `test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` | A | 覆盖所有图纸，26 条债、无未清 | 随 `drawing.validated#336/#381` 改为 28 条，明确两条 `placeholder` 的 ID 和 rev | 全图覆盖仍严格；未清集合现在逐项核 ID、rev、状态 |
| `test_review_debt_retro.RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics` | A | 补审门无发现、无未清 | 同 `#336/#381`，明确两条 M8 占位；另核 12 `superseded` 和 1 `verified` | 历史债仍不得未清，新债也不能超出精确清单 |
| `test_slice_digest_backfill.SliceDigestBackfill.test_c5` | A | 历史切片逐项相等，现存评审摘要相等，评审文件不被改写 | 随 PRD rev37、ARCH rev29–31 注册重算 golden | 保留全量字典等式、历史对照和读前读后哈希 |
| `test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | A | M6 副本收口为 0、无缺口、无重签副作用 | `ec9a6b7` 对应的 AC-132/c6 夹具修正带绿；该测试未改 | 原退出码、账本和 PRD 字节、30/35/84 计数均保留 |

**分类依据与另派**

- **A/B/C**：A 类按表内提交、事件或已注册枚举更新精确预期；B 类只补 `docs/PRD.draft.md:439` 和 `docs/DRAWING-CODES.md:588`；C 类计划夹具与 `a8957ae` 中的计划逐字节一致。M6 原日志的两条缺口是 AC-132/c6 和调用同一 `ReviewRecord` 用例组的 T02/C-01，两者随夹具修复消失。
- **D：ARCH 投影（1 项）**：`tests/test_arch_registry_complete.py:27`。只读 `py -X utf8 -m codist.arch rebuild --dry-run` 退出 0，得到 29 项、0 孤儿；现有 `arch/REGISTRY.json:1` 只有 26 项。请授权投影维护任务执行正式重建并逐项核对。
- **D：PRD 确认（2 项）**：`tests/test_artifact_review.py:239`、`tests/test_artifact_review.py:260`。`prd.registered#325` 和当前机器块均为 `agent`；未找到独立绑定 rev37 的操作员确认。请督导取得当版确认并按正式流程处理，不回写历史。
- **D：能力认领（6 项）**：`tests/test_code_capability_trace.py:75`、`src/codist/checklist.py:487`。459 项实时能力与 428 项冻结基线相差 31 项，其中 7 项已认领、24 项未认领。请逐项绑定真实 REQ、AC 或已注册图纸任务后，走批准流程更新基线。
- **D：门禁分类（1 项）**：`tests/test_gate_liveness.py:1982`。最终 33 个未分类码涵盖 17 个评审码、8 个架构评审码、3 个预检码、1 个告警、4 个 worker/配置/账本码。请从 `src/codist/review_report.py:213`、`src/codist/next.py:543`、`src/codist/worker.py:30` 等入口按实际触发对象和恢复权限分别补证，不能把持久化收据或缺失的必要输入归为可随手编辑的候选。

**Golden 重生成**

- `py -X utf8 -m tests.test_slice_digest_backfill --write-golden`：退出 0。完整重算 `tests/fixtures/slice-digest/history-golden.json:1`，Git 差异 `+12/-4` 行。评审 52→56，新增 ARCH rev29/30/31 与 PRD rev37；DRW-0022 rev2 的 ARCH rev28 pin 对当前 rev31 切片已不等价，从 pin 通过迁到拒绝。33 个 PRD 对、22 个 ARCH 对未变。
- `git show a8957ae:docs/plan.milestones.json`：用于提取一份历史计划夹具，已核对原字节。没有改动 `tests/fixtures/arch-history/**`。

**验证证据**

| 命令 | 退出码 | 实测 |
|---|---:|---|
| `py -X utf8 -m unittest discover -s tests -t .` | 1 | 3632 项，1346.344 秒，10 failures、0 errors、3 skips |
| `py -X utf8 dispatch/M8/tools/run_gates.py` | 0 | 12 行均为 `exit=0` |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | 0 errors；保留 `W_ARCH_BUDGET_UNCALIBRATED` |

完整运行在 R2 后启动，报告的是当时的 30 个未分类码；后续撤回试加分类，最终定向复跑确认 33 个，仍是同一个用例失败。最终预检文档与空/非空 JSONL 补强的 5 项定向回归均通过。没有把这组证据报成最终全量绿。

**自评审与未做**

- 用指定 `scripts/review.py`、`gpt-6.2-astra`、`high` 完成五轮。R1–R4 的签署、码分类与空文件覆盖问题均已处置；`dispatch/M8/M8B/E4-CLOSURE/review-r5.json:1` 为 `pass`，P0/P1/P2=`0/0/0`。
- 未修改生产源码、受保护制品、已注册历史夹具或 `docs/PROGRESS.md`；未提交 Git。四组阻塞留待督导裁决和另派。

STATUS: propose