# M7B GREEN1 回执

STATUS: partial

未放宽门禁。最终全量 3423 tests，5 failures / 0 errors（3 个原有 skip）。原 49 条中修复 44 条；剩余四条源于真实债表遗漏，一条源于 Git 索引旧路径（均不在授权写集）。保留早先 WIP；无提交、无暂存、未改真实 PRD/ARCH 正文、账本、图纸或影响面记录，没有发起独立评审。

## 原 49 条逐项判定

**A · 真回归（T3 夹具，5 errors）**

- `test_arch_unblock.test_channel_one_new_prd_and_new_arch`：用可核 PRD 历史和相符 ARCH pin，合法写 `impact@2` 后走通道①。
- `test_arch_unblock.test_channel_three_reversion_of_prd_only`：把 PRD 假 hash 换成可核变更历史，合法写 `impact@2` 后走通道③。
- `test_arch_unblock.test_channel_two_rejects_a_fake_body`：先合法写记录，再篡改 PRD 快照，保留伪回滚不可解锁断言。
- `test_arch_unblock.test_channel_two_requires_the_same_content`：无同内容的回滚记录改走 `@2` 写前验证，消费端仍必须拒绝解锁。
- `test_milestone_hold.test_channel_two_is_unavailable_when_the_content_did_not_return`：共享夹具写 `@2`，仍拒绝通道②和收口。`design_chain_support.write_impact` 实算账本 pin、锥和 defenses，并调用 `impact_cone.write_record`；生产 `@1` 拒写未改。

**B/I · 真回归及旧夹具缺事实（T2 评审、ARCH 订阅）**

- `test_arch_impact_gate.test_old_pin_on_a_new_revision_still_hits_the_current_hold`：原来只改标题；改夹具的消费组件定义，仍断言 `E_ARCH_STALE` 与当前对 `E_IMPACT_HOLD`。
- `test_arch_rollback.test_changed_content_does_report_stale`：改消费组件而非标题，保留原 stale 断言。
- `test_arch_progression.test_four_components`：保留消费模块所属组件再造第四组件，隔离 `E_ARCH_MINIMAL_LIMIT`。
- `test_arch_progression.test_missing_reason`：保留消费模块所属组件，隔离 `E_ARCH_MINIMAL_WAIVER`。
- `test_arch_progression.test_valid_minimal`：同一夹具使三组件图纸订阅可核，仍要求两条 CLI 实际放行。
- `test_drawing_arch_pin.test_unknown_module_is_blocked`：同版未知模块由精确的 `E_ARCH_MODULE_UNKNOWN` 拒绝，不再叠报 stale；不等价判据本身及跨版拒绝不变。
- `test_audit_fixes.test_c6_pass_with_notes_registrable`：在共享 `test_arch_register.PRD_BLOCK` 补完整真实 REQ/AC/source_refs，原评审放行、P1 拒绝和账本副作用断言不动。
- `test_drw0016_rev5_contracts.test_c1_sign_then_review_is_valid`：补齐真实绑定所需图纸 Markdown、PRD/ARCH 快照与注册 hash，先签后评仍通过。
- `test_drw0016_rev5_contracts.test_c2_confirmation_only_change_is_stale`：同一真实 hash 夹具；只改 confirmation 仍 stale。
- `test_drw0016_rev5_contracts.test_c3_body_change_is_stale`：同一真实 hash 夹具；正文改动仍 stale。
- `test_m6_review.test_c12_required_pins_cannot_be_omitted`：补齐离线图纸 entrypoints/depends_on 和可核 pin；不写必需 pin 仍拒，写全才通过。
- `test_m6_review.ReviewInput.test_c2`：注册事件用夹具真实 hash，原本的删 pin、制品/上游变动均拒。
- `test_m6_review.ReviewInput.test_c3`：同一完整 pin 基线，coverage 漏项隔离为范围失败，不误报 stale。
- `test_m6_review.ReviewInput.test_c4`：同一完整 pin 基线，仍逐项核对 coverage 与 scope。
- `test_review_record_gate.test_layer_change_requires_req94_coverage`：共享 PRD 夹具补 `source_refs`，原 REQ-94 门禁和放行断言不动。
- `test_review_record_gate.test_layer_change_without_req94_reports_unresolved_scope`：同一 PRD 夹具使失败准确落在 `/artifact/scope`。
- `test_review_record_gate.test_t12_review2_path_calls_the_single_gate_once`：同一 PRD 夹具，不变更单门调用次数断言。
- `test_review_record_gate.test_t1_review2_pass_registers_an_unregistered_revision`：同一 PRD 夹具，不变更注册事件断言。
- `test_review_record_gate.test_t1b_crlf_source_bytes_are_the_reviewed_bytes`：同一 PRD 夹具，不变更 CRLF 字节绑定断言。
- `test_review_record_gate.test_t8_review2_pass_opens_an_unregistered_drawing`：候选图补真实消费模块、entrypoints 与 depends_on，不绕开跨图依赖提取。
- `test_review_record_gate.test_repin_with_deleted_component_is_refused`：同一 PRD 夹具，保留删除组件后的逐条 scope 断言。

`review_checks._drawing_dependencies` 用已验证 ledger 与 `_event_kind_present` 区分离线无事件与注册制品：离线快照校验对象身份、已有内容 pin 与依赖形状；有注册事件时必须匹配其 `json_hash`，不从篡改投影恢复。没有该版事件时不把 JSON 投影当成注册事实；仍可从匹配正文核候选/历史订阅。T2 原有删 EP-09/EP-10、坏投影、正文恢复等定向反例仍通过。

**C–F/I · 过时事实与有据历史例外**

- `test_baseline_gate.test_baseline_ids_are_present_and_pass`、`test_drawing_codes_have_fix.test_count_matches_contract`、`test_document_is_a_projection_of_the_constants`：码表同步 172→176，未改常量或测试。
- `test_drawing_codes_have_fix.test_every_code_is_in_the_contract_doc` 四个子例：逐行补 `E_IMPACT_CONE_MISMATCH`、`E_IMPACT_CONE_UNANSWERED`、`E_ALIGNMENT_REQUIRED`、`E_ALIGN_RETIRE_REQUIRED`，group/fix/owner 与代码逐字一致。
- `test_arch_registry_complete.test_registry_matches_all_registered_revisions`：`arch rebuild` 重建了 rev26/27，23→25 条；没有手改 registry 或注册事件。
- `test_artifact_review.test_current_prd_block_is_operator_signed`、`test_every_prd_revision_is_confirmed_by_the_operator`：rev35/36 代理首签为不可变历史，依指令新增窄例外及授权出处；其它版本规定及时间戳断言不变。
- `test_capability_claim_binding.test_real_inventory_of_393_has_no_unclaimed_capability`：两个固定计数 402→428；仍要求未认领项为空。独立重算 `items` 长度及 `ratchet.total` 均为 428，摘要为 `f1d2e966b06bcc682527b9a92439c48b569b843a080928a0da1902b46ef6beb5`，与冻结测试一致，无需改基线。
- `test_contract_e2e.test_first_line_matches_entrypoint`：PRD36 下历史不追溯清单真值是四图（0007/0013/0016/0018），锁住完整计数、顺序和原首行格式。
- `test_gate_decoupling.LegacyAndPlanned.test_c4`：纳入 T0 明确新增的四码，仍核迁移前原集合计数和冻结摘要，不能删旧码。
- `test_next_stage.test_real_root_enters_m8_drawing_after_m7_closed`：真实根现在是 M7B 已出图、等待派 T01，更新用例名以及制品、阶段、动作、阻塞事件断言。
- `test_owner_handover.test_six_shared_modules_follow_the_handover_chain`：`drawing` 的自持承接方已是 `DRW-0022/T04`，仍核六模块及两图一致性。
- `test_prd_revision_impact.test_scan_impact_reports_pending_version`：T2 未被引用词条和 out-of-scope 只报告各自条目；保留版本及其它分类断言。
- `test_prd_revision_impact.test_out_of_scope_change_is_prd_level`：T2 段落变更用 `out_of_scope:<条目>`，断言不污染任一 REQ。
- `test_skill_tutorial_matches_tool.test_semantic_content_exemption_is_taught`：源码锚从已替换的 `_same_content` 改到唯一切片判定入口；教学措辞、方向、码三项断言不动。

**G/H · 仍阻塞（输入/授权边界）**

- `test_portability.test_all_is_clean_and_frozen_count_is_not_zero`：`--all` 直接读 Git 索引，不是还存在代码/证据引用。索引尚有已删除的 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json`，未跟踪替代的 `.r2.json`。真实 `--all` 退 3；只替换这条清单路径做独立诊断，退 0（清理 0 / 冻结 74），不冒充 `--all` 验收。
- `test_review_debt.test_real_debt_document_is_valid`：T0 登记遗漏 DRW-0022，实际 `E_REVIEW_DEBT_COVERAGE`。唯一真实清单是 `reviews/REVIEW-DEBT.json`，任务只授权 `drawings/REVIEW-DEBT.json`，未另建第二份账。
- `test_review_debt.test_real_debt_enumerates_every_drawing`：同一 T0 遗漏；保持与注册图全量精确比对。
- `test_review_debt_retro.test_historical_records_are_consumed_under_the_reviewed_semantics`：同一 T0 遗漏；不改历史消费口径。`review-debt-row.json` 经原 `review_debt.validate`（含 retro）实测追加后 findings 为 `[]`。
- `test_t12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger`：HEAD 基线也红；本轮在证据前被缺同一条债拦截，stderr 为 `E_REVIEW_DEBT_COVERAGE`，保持原退出码、账本与夹具断言，未短路 M6 门。只在临时副本补该债后实跑同一 `closure check --milestone M6 --json` 退 0，无 gaps、`prd.resigned` 增量 0、夹具原字节不变（`closure-with-debt.out`）。

并行诊断额外碰到 `test_contract_e2e.RealRepoE2ETest.test_two_drawings_pass` 两个子例的 `E_LEDGER_BUSY`（两个 CLI 都退 4，真实账本锁竞争）。这是验证环境的瞬态，不改测试、不放宽锁；以无其它验证会话并发的复跑结果复核。

## 实跑验收

从仓库根，`$env:PYTHONPATH='src'`、UTF-8；使用指令指定的 Python 3.12 绝对路径（以下简记 `$py`）。

- `& $py -m unittest @modules`（原始 UTF-16 日志错误头提取并去重的 25 个 `tests.*` 模块）：基准 469 tests，44 failures / 5 errors（退出 1，`targeted-before.out`）；最终串行 469 tests，5 failures / 0 errors（退出 1，188.280 秒，`targeted-serial.out`），逐条失败名与全量完全一致，无锁竞争失败。
- `& $py -m unittest discover -s tests -t .`：退出 1，3423 tests，5 failures / 0 errors / 3 个原有 skip，769.483 秒（`full-suite-final.out`）；用汇总行与逐条 `FAIL:` / `ERROR:` 复算一致，无锁竞争失败。
- `& $py -m codist.arch check arch/ARCH-0001.md`：0，无 `E_ARCH_RATCHET_GROWTH`，见 `arch.out`。
- `& $py -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`：0，见 `impact_cone.out`。
- `& $py -m codist.drawing audit DRW-0022`：0，0 findings，见 `drawing.out`。
- `& $py -m codist.portability check --all`：3，Git 索引路径不可读，见 `portability.out`。

补验：`& $py -m codist.arch rebuild` 退出 0；`& $py -m unittest tests.test_slice_digest tests.test_slice_digest_backfill tests.test_impact_cone` 24 tests 退出 0（`t2-t3.out`）；`& $py -m codist.portability check --paths-from dispatch/M7B/GREEN1/portability-after-index.paths` 退出 0，仅作索引替换诊断。

## 触及文件行数（施工前→后）

- `src/codist/review_checks.py` 1830→1825；`src/codist/drawing_arch_pin.py` 716→713。
- `arch/REGISTRY.json` 526→572（工具生成）；`docs/DRAWING-CODES.md` 584→588。
- `tests/design_chain_support.py` 572→593；`tests/test_arch_impact_gate.py` 226→228；`tests/test_arch_progression.py` 159→161；`tests/test_arch_register.py` 309→303；`tests/test_arch_rollback.py` 231→233；`tests/test_arch_unblock.py` 499→501。
- `tests/test_artifact_review.py` 418→424；`tests/test_capability_claim_binding.py` 90→90；`tests/test_contract_e2e.py` 464→466；`tests/test_drw0016_rev5_contracts.py` 129→128；`tests/test_gate_decoupling.py` 867→872；`tests/test_m6_review.py` 3938→3947。
- `tests/test_next_stage.py` 261→261；`tests/test_owner_handover.py` 243→243；`tests/test_prd_revision_impact.py` 186→186；`tests/test_review_record_gate.py` 1177→1178；`tests/test_skill_tutorial_matches_tool.py` 374→374。
- `dispatch/M7B/waivers/operator-signature-rev35-36.md` 0→7；`dispatch/M7B/GREEN1/review-debt-row.json` 0→13，另新增本回执与命令实跑证据。

## 未决 / 督导下一步

1. 授权或由督导把 `review-debt-row.json` 追加到真实 `reviews/REVIEW-DEBT.json` 的 `items`，不要在 `drawings/` 新建平行账表。保持待评审，T6 前真实补审并核销。
2. 由督导在索引登记旧 `.json` 删除与 `.r2.json` 新路径；没有额外改动影响面内容。随后重跑 `portability check --all` 与全量验收。
