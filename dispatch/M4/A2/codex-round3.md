**结论：不通过。发现 3 个 P0、1 个 P1、1 个 P2。** 已用 Python 3.12 跑通 70 条只读测试，并完成内存对抗复现；未改文件、写账本或提交。全量 2010 条本轮**未验证**；19 组演练日志均记录成功，真实账本读取为 170 条。

**P0**

1. **图纸能解析但模块声明非法时，minor 派工仍会误放行。**  
   [dispatch.py:388](F:/codist/src/codist/dispatch.py:388)、[arch_impact.py:981](F:/codist/src/codist/arch_impact.py:981)。  
   复现：`affected.modules=["core_rule"]`、`affected.drawings=[]`，目标机器块分别为 `{}`、`architecture.modules={}`、`architecture.modules=[{}]`，均得到 `modules=[]` 并放行；合法声明 `core_rule` 则阻塞。内存文件系统下，真实 `dispatch.once` 已执行假 worker。文件不存在、围栏坏的路径已修复，但字段缺失/类型错误仍被当成空集合。应将无法确认的模块声明按未知拒绝。

2. **PRD 回滚没有绑定正文的实际 revision 和注册哈希，伪回滚能解除 hold。**  
   [arch_impact.py:617](F:/codist/src/codist/arch_impact.py:617)、[arch_impact.py:637](F:/codist/src/codist/arch_impact.py:637)。  
   复现：账本存在 PRD rev19、rev20，记录绑定 rev20、`revert_of=19`；提供两份语义相同、但均不匹配注册哈希的正文，`verify_revert=[]`、`check_hold=[]`。再把当前正文的 revision 改成 **999**，仍通过。真实 `closure.confirm` 已越过 hold、进入证据收集。应先核对两侧正文身份与事件哈希，再比较去掉 revision/confirmation 的语义内容。

3. **最新影响面记录的 schema 损坏后被静默丢弃，旧 none 记录重新生效。**  
   [arch_impact.py:134](F:/codist/src/codist/arch_impact.py:134)、[arch_impact.py:167](F:/codist/src/codist/arch_impact.py:167)。  
   复现：同一对存在 r1=`none`、r2=`major`，正常时阻塞；仅把 r2 的 schema 改为 `codist/impact@2`，加载器忽略 r2，最终 `check_hold=[]`。本次复现包含与账本哈希一致的两版 ARCH 正文，未利用“首版跳过”。应对影响面记录的未知/缺失 schema 报错，不能回退旧记录。

**P1**

1. **空的 legacy 物化正文跳过核验，rebuild 错误成功。**  
   [arch_snapshot.py:161](F:/codist/src/codist/arch_snapshot.py:161)。  
   复现：legacy 事件对应的 `ARCH-0001.rev3.md` 存在，但内容为零字节；`registry_document` 返回空 findings，`rebuild(dry_run=True)["ok"] == True`。`if text:` 把空文件绕过了解析与 hash 检查。文件存在时应始终核验，空内容应报 `E_ARCH_SNAPSHOT_HASH`。

**P2**

1. **部分测试没有验证其声称的分支，不能据此认定全部闭环。**  
   [test_arch_unblock.py:62](F:/codist/tests/test_arch_unblock.py:62)、[test_impact_matrix.py:243](F:/codist/tests/test_impact_matrix.py:243)。  
   `test_channel_two_requires_the_same_content` 写的是 rev18 文件，记录却引用 rev19，实际因**缺文件**拒绝，没有锁住“内容不同”判据。坏账本收口测试只调用 `_impact_hold_findings`，没有调用 `closure.confirm`；坏账本派工的 `once` 断言又接受任意异常。上述 4 个新对抗，以及“记录绑定非最新 PRD revision”的拒绝分支，未找到针对性测试。

上一轮 8 条的复核结果：

| 条目 | 结论 |
|---|---|
| 1 minor 模块接线 | 正常模块命中已修；畸形声明仍漏挡，见 P0-1 |
| 2 坏账本拒派工/收口 | 实现已闭；收口入口测试证据不足 |
| 3 前版以账本为准 | 正常门禁路径已闭；缺正文会拒绝 |
| 4 同版本改写拒绝 | 已闭；拒绝发生在写快照、追加事件之前 |
| 5 双侧 hash 绑定 | `compute_diff` 已闭；legacy rebuild 尚有空文件例外 |
| 6 回滚注册关系 | 版本存在性、记录版本检查已加；实际正文绑定未闭 |
| 7 minor 真实接线 | 新用例确实走 `dispatch.once`；并非所有用例都走完整入口 |
| 8 来源链、对抗、旧 stale 口径 | 来源链基本补齐，对抗仍有缺口；§12.3 与旧 stale 实现一致 |

调用点已逐一核对，生产代码共 **4 处**：

- [arch_impact.py:535](F:/codist/src/codist/arch_impact.py:535)：`compute_diff(..., events=events)`。
- [arch_impact.py:766](F:/codist/src/codist/arch_impact.py:766)：`verify_content(root, record, events)`。
- [impact.py:144](F:/codist/src/codist/impact.py:144)：`verify_content(root, record, events)`。
- [impact.py:175](F:/codist/src/codist/impact.py:175)：`compute_diff(..., events=events)`。

测试中，[test_arch_impact_diff.py](F:/codist/tests/test_arch_impact_diff.py) 的 192、200、204 行传了事件；139、152、162、165、176、211、228 行未传。[design_chain_support.py:177](F:/codist/tests/design_chain_support.py:177) 也未传，共 **8 处省略**。

参数目前仍是可选的。`impact.py:139/168` 在读账本异常时还会赋 `None`；前者此前已经执行 `status`，后者属于记录生成。未发现正常阻塞入口因此退回“首版跳过”，但这些测试不能证明账本绑定分支。

另外核对结果：

- 第 40 码 `E_ARCH_REVISION_REWRITTEN` 已同步代码闭集、§8.19 文档、能力基线与冻结摘要；相关只读测试通过。
- 正常升版不会命中同 revision 查询；`test_rollback_registers_as_a_new_revision` 覆盖新版本注册，`test_register_then_idempotent` 覆盖同内容重放。
- legacy **没有物化文件**时不会判红；真正孤儿只报告、不删除。分别有 `test_legacy_events_without_snapshot_are_tolerated`、`test_orphan_snapshots_are_reported_not_deleted`。
- 当前 `WiringTest` 实际为 **7 例**：4 例触达 `dispatch.once`，1 例触达 `run_checks`，1 例触达 `closure.confirm`，剩余坏账本收口例只调用辅助函数。

40 个新码的正反例对应如下。这里是**源码覆盖核对**，不代表全部已在本轮执行；下列方法名统一省略 `test_` 前缀，`正`表示合法输入通过，`反`表示拒绝输入。

- `test_arch_selection.py`：共同正例 `all_eleven_points_pass`。  
  `E_ARCH_TECH_MISSING` 反 `missing_point_is_rejected`；`E_ARCH_TECH_SHAPE` 反 `na_without_reason_is_rejected`。

- `test_arch_build_buy.py`：共同正例 `complete_row_passes`。  
  `E_ARCH_BUILD_BUY_MISSING` 反 `empty_table_is_rejected`；`E_ARCH_BUILD_BUY_SHAPE` 反 `every_required_key_is_enforced`。

- `test_arch_confirmation.py`：`E_ARCH_CONFIRMATION_MISSING`、`E_ARCH_CONFIRMATION_BY_INVALID` 共同正例 `operator_signature_passes`，反例分别为 `missing_signature_is_rejected`、`bad_signer_is_rejected`。  
  `E_ARCH_CONFIRMATION_SOURCE` 的正反例均在 `supervisor_signature_needs_source_and_reason`。

- `test_arch_rollback.py`：`E_ARCH_ROLLBACK_SHAPE` 正 `valid_rollback_shape`，反 `rollback_must_point_at_an_earlier_revision`。

- `test_arch_layers_declared.py`：共同正例 `codist_six_layers_pass`。  
  `E_ARCH_LAYER_DEFINITION` 反 `extension_layer_needs_definition_rejects_and_role`；`E_ARCH_LAYER_ROLE` 反 `missing_domain_or_delivery_role_is_rejected`。

- `test_arch_snapshot.py`：共同正例 `rebuild_from_events_and_snapshot`。  
  `E_ARCH_SNAPSHOT_MISSING` 反 `missing_snapshot_refuses_to_rebuild`；`E_ARCH_SNAPSHOT_HASH` 反 `tampered_snapshot_refuses_to_rebuild`。**空 legacy 文件未覆盖。**

- `test_arch_register.py`：`E_ARCH_REVISION_REWRITTEN` 正 `register_then_idempotent`，反 `same_revision_with_a_different_hash_is_refused`；新版本正例另见上述 rollback 测试。

- `test_milestone_arch_gate.py`：共同正例 `confirm_passes_and_writes_plan_v2`。  
  `E_MS_ARCH_MISSING` 反 `missing_arch_block_is_rejected`；  
  `E_MS_ARCH_UNKNOWN` 反 `unregistered_arch_is_rejected`；  
  `E_MS_ARCH_HASH` 反 `hash_mismatch_is_rejected`；  
  `E_MS_ARCH_STALE` 反 `stale_arch_is_rejected`；  
  `E_MS_ARCH_HOLD` 反 `unresolved_hold_blocks_confirmation`；  
  `E_MS_SCHEMA_NOT_REGISTERABLE` 的码断言在 `test_cli_exit.py::confirm_on_current_draft_refuses_until_arch_is_pinned`。

- `test_milestone_scale.py`：共同正例 `percent_hint_that_matches_passes`。  
  `E_MS_SCALE_MISSING` 反 `missing_hint_is_rejected`；  
  `E_MS_SCALE_SHAPE` 反 `missing_rationale_is_rejected`；  
  `E_MS_SCALE_MISMATCH` 反 `derived_count_must_match_the_actual_count`。

- `test_arch_impact.py`：共同正例 `valid_record_passes`。  
  `E_IMPACT_SHAPE` 反 `missing_field_is_rejected`；  
  `E_IMPACT_LEVEL` 反 `level_is_a_closed_set`；  
  `E_IMPACT_AFFECTED_UNSORTED` 反 `affected_must_be_sorted_and_unique`。  
  `E_IMPACT_DUP_REVISION` 正 `latest_revision_wins_and_does_not_accumulate`，反 `duplicate_revision_is_rejected`；  
  `E_IMPACT_MISSING` 同一正例，反 `missing_record_is_major`。**加载器忽略最新非法 schema 的路径未覆盖。**

- `test_arch_impact_diff.py`：共同正例 `widened_affected_passes`。  
  `E_IMPACT_AFFECTED_NARROW` 反 `narrowed_affected_is_rejected`；  
  `E_IMPACT_EVIDENCE` 反 `tampered_diff_hash_is_rejected`，另有 `registered_history_without_body_is_refused` 和 `tampered_legacy_body_makes_the_diff_unverifiable`。

- `test_arch_impact_gate.py`：`E_IMPACT_HOLD` 正 `none_never_blocks`，反 `major_blocks_all_four_points`，minor 正反例在 `minor_blocks_only_the_affected_set`。  
  `E_IMPACT_DEBT_MISSING` 正反例均在 `reverify_debt_is_required_for_exempted_drawings`。**派工畸形模块声明未覆盖。**

- `test_arch_unblock.py`：共同正例 `channel_four_independent_task_only_opens_itself`。  
  `E_IMPACT_GRANT_SHAPE` 反 `incomplete_grant_is_rejected`；  
  `E_IMPACT_GRANT_EXPIRED` 反 `expired_grant_does_not_unblock`。**回滚正文身份/hash 未覆盖，内容不同比较的现有反例失焦。**

- `test_review_placeholder.py`：`E_PLACEHOLDER_MISSING` 正 `placeholder_satisfies_the_gate`，反 `neither_placeholder_nor_review_is_refused`。  
  `E_PLACEHOLDER_SHAPE`、`E_PLACEHOLDER_CREATOR` 共同正例 `round_trip`，反例分别为 `missing_field_is_rejected`、`creator_is_a_closed_set`。  
  `E_REVIEW_RECORD_STALE` 正 `review_record_satisfies_the_gate`，反 `stale_review_record_is_refused`。

- `test_review_debt.py`：共同正例 `real_debt_document_is_valid`。  
  `E_REVIEW_DEBT_SHAPE` 反 `missing_document_is_refused`；  
  `E_REVIEW_DEBT_UNKNOWN` 反 `unknown_artifact_is_refused`；  
  `E_REVIEW_DEBT_COVERAGE` 反 `empty_list_claims_clean_books_without_evidence`。

P0=3 P1=1 P2=1