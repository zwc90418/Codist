## 总结

**P0：0，P1：2，P2：1**（按审计结论的问题归组）。**继续阻塞有依据，但“10 条都是已证实、可直接补到 ARCH 的生产门禁”不成立。**逐条复核：**成立 6 条，探针构造错 4 条，不成立（已有等价门）0 条**。最确定的生产缺口是：同一个缺优先级或冲突规则的块，`arch_drivers.check` 拒绝，而 `arch check` 放行；注册也没有接这个检查器。

两个 P1 分别是：把未定义字段或未执行的源码当作门禁输入（#1、#2、#5、#6）；把历史 42 项当作当前修复基线（#7）。一个 P2 是：组件反例用例没有改变基线，不能当作单变量反例（#10）。这些问题不抵消已由生产代码独立证实的缺口。

图纸确为 `drawing@5` rev4，账本事件是 `drawing.validated` seq129，钉 PRD rev17；本次审计对照的则是 PRD rev33。`drawing check --stage list` 通过和 93 项测试通过均为**已有回执**，不是这 10 项都经过注册的证明。见 `drawings/DRW-0008.md:5`、`ledger/current.jsonl:129`、`dispatch/A2-DRW-0008/audit.md:3`、`dispatch/A2-DRW-0008/run/01-check-list.out:1`、`dispatch/A2-DRW-0008/run/02-target-tests.out:9`。本次只读，未写文件、未注册、未重跑会创建临时文件的探针或测试。

## 逐条判定

表中 `probe` 指 `dispatch/A2-DRW-0008/tools/probe_audit.py`。入口已分开核对：`arch check` 调 `check_file`，注册调 `register_file`，两者都调 `check_block`；默认注册**另有评审记录门**，所以 CLI 退出 0 不能改写成“注册成功”。见 `src/codist/arch.py:72`、`src/codist/arch_register.py:235`、`src/codist/arch_register.py:380`、`src/codist/arch_register.py:261`。

| # | `blocked.md` 原文要点 | 判定 | 文件:行号证据与结论 |
|---|---|---|---|
| 1 | AC-102.1 无差距未拒 | **探针构造错** | `probe:57` 加入 `target_state`、`migrations[].retire_at`，并未从有效契约中删去“现状到目标的差距”。`src/codist/arch_schema.py:32`、`src/codist/arch_schema.py:409` 不定义这组字段；真实差距在 `arch/ARCH-0001.md:625` 的正文。 |
| 2 | AC-102.1 无退役日期未拒 | **探针构造错** | `probe:58` 加入 `gaps` 和只有 `owner` 的 `migrations`；两者都不是这里的机器字段。真实退役表在 `arch/ARCH-0001.md:661`，而解析器只提取机器块，见 `src/codist/arch_schema.py:77`。退出 0 不能证明“已定义的日期校验漏接”。 |
| 3 | AC-102.3 仅凭计划也能写现状 | **成立，限机器门** | `probe:45` 写明尚未实现的计划，`probe:60` 把它设为唯一证据。`src/codist/arch_evidence.py:3` 明确把内容语义交给评审；实现只查文件和行号（`:35`、`:49`）。没有自动拒绝纯计划证据的判据；也没有证据说人工评审会放行。 |
| 4 | AC-103.2 驱动检查未接线 | **成立** | `src/codist/arch_drivers.py:18` 查冲突规则，`:25` 查必填字段；`src/codist/arch_register.py:222` 只调 model、layers、evidence。`dispatch/A2-DRW-0008/run/04-audit-probe.out:7` 起，两例均是直接调用拒、CLI 放。 |
| 5 | AC-103.3 未校准预算没有告警 | **探针构造错** | `probe:63` 同时把可测预算替换为 `unmeasured` 并添加不被读取的 `calibrated=False`，未隔离“预算可测但未校准”。**源码另证当前确无告警分支**：`src/codist/arch_drivers.py:34` 对非空文本放行，否则报格式错误。真实未实测预算见 `arch/ARCH-0001.rev19.md:1563`。 |
| 6 | AC-103.4 新检查器读墙钟未拒 | **探针构造错** | `probe:48` 虽写出 `date.today()`，但 `probe:64` 只换了 `modules[0].id`；没有加载或调用该检查器。`src/codist/arch_model.py:33` 遍历声明行，不解析源码。这个输入能测模块映射，不能测墙钟纪律。 |
| 7 | AC-104.1 映射漏项未拒 | **成立，不能写死 42** | `src/codist/arch_model.py:33` 只校验已列出的行，没有与应有模块清单做差集；`probe:78` 清空后仍通过。另有评审遗漏候选检查“组件无层”，但不查漏掉某个仍有同组件兄弟的模块，见 `src/codist/review_checks.py:1093`。 |
| 8 | AC-104.3 没有统一注入 ctx | **成立** | `src/codist/check_context.py:8` 只构造字典；真实调用方 `src/codist/drawing_checks.py:101` 收 `root`，`:157` 继续传 `root`；`src/codist/arch_register.py:224` 也向证据检查器传根路径。`arch/ARCH-0001.md:356` 明列 V12 例外，不能拿它证明其他检查器已迁移。 |
| 9 | AC-104.4 清单外新增违反未拒 | **成立** | `src/codist/arch_layers.py:49` 确实接了违反项检查，不是漏接；但 `src/codist/arch_layers.py:140` 只要求 `module/owner/due`，不读取旧清单、不比较增量。`tests/test_layers.py:32` 的特定 import 约束也不等价于 V1–V12 增量门。 |
| 10 | AC-104.5 缺组件边界反例未拒 | **成立，由代码证实** | `src/codist/arch_layers.py:106` 检查的是**每层** `rejects`。另有 `src/codist/arch_review.py:258` 检查**评审记录**里的边界，允许“无反对＋理由”，不按 ARCH 组件逐个核对；注册实际接的是 `src/codist/arch_register.py:261` 的记录门。三者都不是 REQ-85 的逐组件行为反例门。 |

**逐个探针的输入资格。**这里的“有效负例”指改在真实契约上、能检验目标判据，不是说坏输入本应通过。构造入口见 `dispatch/A2-DRW-0008/tools/probe_audit.py:15`，输出见 `dispatch/A2-DRW-0008/run/04-audit-probe.out:2`。

| 输出用例 | 输入是否合法、实际测到了什么 |
|---|---|
| `unchanged drawing`；`identical CLI bytes` | 前者是读取真实图纸的元数据，不是 ARCH 变形。后者用 `arch@3` 基线双跑，合法；比较的是同进程 `arch.main` 捕获文本再编码的 `b'[]\n'`，没有注入时钟，也不是两个 OS 进程的原始 stdout。见 `probe:15`、`:25`、`:36`。 |
| `no_gap`；`no_retirement_date` | 两例均不是有效的单字段负例：前者添加未定义的目标和迁移字段；后者再添加未定义的差距字段。两例生成的文档都没有真实 §12 正文。见 `probe:57`、`:58`、`tests/test_arch_register.py:62`。 |
| `plan_only`；`line_out_of_range` | 都有效。前者保留合法的 `evidence[].path/line`，只换证据来源；后者把一行文件的引用改为第 2 行，实际触发 `E_ARCH_EVIDENCE_LINE`。见 `probe:60`、`:69`、`tests/test_arch_register.py:63`。 |
| `no_priority`；`no_conflict_rule` | 都是有效负例：分别删除驱动检查器消费的字段；其余驱动仍在。直接拒绝与 CLI 放行可以比较。见 `probe:61`、`:62`、`src/codist/arch_drivers.py:18`、`:25`。 |
| `uncalibrated_budget`；`empty budget direct check` | 前者不是有效的校准状态探针；后者是有效的空预算格式负例，但只直调 helper，没有测 CLI，也没有测未校准。见 `probe:63`、`:82`。 |
| `system_clock_checker`；`new_violation_with_owner_due` | 前者是合法模块 ID 变形、无效墙钟探针。后者是检查器识别的合法违反项形状；证明有 owner/due 即可通过当前检查，不能单凭该输入证明源码里真的新增了违反。见 `probe:64`、`:65`、`src/codist/arch_layers.py:142`。 |
| `no_component_boundary_negative`；`empty_layer_rejects` | 前者是合法但**未改动**的基线，只在 `probe:52` 创建副本，没有删除动作。后者在 `probe:68` 真正清空某层 `rejects`，是有效层级负例，命中 `/layers/0/rejects`，不是组件负例。 |
| `empty mapping` | 有效空数组反例，证明已声明组件可以零映射；输入没有独立应有清单，不能凭它证明历史 42 项具体漏了哪一项。见 `probe:78`、`src/codist/arch_schema.py:444`。 |

## 现有测试是否经过生产入口

按 `dispatch/A2-DRW-0008/run/02-target-tests.out:1` **实际点名的类**核对：93 项中 **11 项经过 ARCH 检查或注册入口，82 项没有**。下表按同类同函数合并；方法名统一省略 `test_` 前缀。夹具直接写出 `arch.registered` 事件不算跑过注册，见 `tests/design_chain_support.py:74`、`tests/arch_support.py:82`。

| 测试类::方法（同一行按所列顺序对应） | 直接调用 | 经过 ARCH check / 注册？ |
|---|---|---|
| `SchemaTest::parse_and_validate_at3`；`missing_block`；`missing_field_and_bad_id`、`missing_prd_is_rejected`、`bad_prd_shape_is_rejected`；`arch1_and_arch2_are_read_only_compatible`、`unknown_schema_is_rejected`；`prd_pin_matches_registry`；`mapping_ok_and_violations` | 依次为 `arch_schema.parse+validate`；`parse`；`validate`；`validate+validate_read`；`check_prd`；`arch_model.check`。`tests/test_arch_schema.py:69` | 否，9 项 |
| `EvidenceTest::existing_path_and_line_pass`、`evidence_requires_line`、`missing_evidence_and_fake_path`、`line_out_of_range`、`prd_pin_matches_registry`、`prd_pin_hash_mismatch`、`prd_pin_missing_registry_entry`、`prd_pin_bad_registry_is_fail_closed`、`arch1_read_block_skips_prd_pin`、`arch2_read_block_skips_prd_pin` | `arch_evidence.check`。`tests/test_arch_evidence.py:33` | 否，10 项 |
| `DriverTest::valid`、`duplicate_priority_and_missing_budget`、`missing_conflict_rule`；`same_clock_same_bytes` | 前三项 `arch_drivers.check`；末项 `arch_drivers.stable_view`。`tests/test_arch_drivers.py:26` | 否，4 项 |
| 两个 `LayerTest` 各有 `valid`、`unknown_layer_and_duplicate`、`violation_needs_owner_and_due`；`context_has_no_root` | 每类前三项 `arch_layers.check`；末项 `check_context.build`。`tests/test_arch_drivers.py:48`、`tests/test_arch_layers.py:20` | 否，8 项；两个文件都计入了 93 |
| `DeclaredLayersTest::codist_six_layers_pass`、`module_in_undeclared_layer_is_rejected`；`extension_layer_needs_definition_rejects_and_role`、`missing_domain_or_delivery_role_is_rejected`、`bad_role_is_rejected`、`depends_on_must_point_at_declared_layers`、`legacy_arch2_layers_are_read_only_compatible`；`DeclaredLayersMutationTest::removing_the_checker_removes_the_code` | 前两项 `arch_layers.check` 和 `arch_model.check`；其余 `arch_layers.check`，末项替换 `_check_modules`。`tests/test_arch_layers_declared.py:29`、`:93` | 否，8 项 |
| `MinimalModeTest::valid_minimal_passes`、`more_than_three_components_is_rejected`、`concurrency_is_rejected`、`multiple_deployments_are_rejected`、`missing_concurrency_is_rejected`、`missing_deployments_is_rejected`、`no_concurrency_may_be_explicitly_named`、`invalid_types_are_rejected`、`missing_waiver_reason_is_rejected`、`standard_mode_is_not_judged_here` | `arch_review.minimal_mode`。`tests/test_arch_novice.py:135` | 否，10 项 |
| 里程碑 `GateTest::missing_arch_block_is_rejected`；`hash_mismatch_is_rejected`、`stale_arch_is_rejected`、`unsigned_arch_is_rejected`、`supervisor_signature_without_source_is_rejected`；`plan_v1_is_read_only_compatible` | 依次为 `milestones.check`；`milestones.arch_gate`；`milestones.plan_document`。`tests/test_milestone_arch_gate.py:68`、`:82`、`:160` | 否，6 项 |
| 同类 `confirm_passes_and_writes_plan_v2`、`unregistered_arch_is_rejected`、`unresolved_hold_blocks_confirmation`、`arch1_draft_can_be_checked_but_not_confirmed` | `milestones.main`；hold 用例还直调 `milestones.arch_gate`。`tests/test_milestone_arch_gate.py:58`、`:140` | 否，但确实经过**里程碑**生产入口，4 项 |
| `SchemaGateTest::at6_requires_arch`、`at5_rejects_arch_as_unknown_field`、`pin_shape_is_checked`；`artifact_keeps_the_arch_pin` | 前三项 `drawing_schema.check_structure`；末项 `drawing_registry.artifact_document`。`tests/test_drawing_arch_pin.py:118` | 否，4 项 |
| `PinGateTest::real_arch_three_way_passes`、`unregistered_arch_is_unknown`、`unregistered_revision_is_unknown`、`wrong_pin_hash_is_refused`、`tampered_arch_body_is_refused`、`event_without_arch_hash_is_refused`、`stale_pin_is_blocked`、`unknown_module_is_blocked`、`unknown_layer_is_blocked`、`at5_without_pin_is_not_judged` | `drawing_arch_pin.check_arch_pin`；无 hash 用例另断言账本拒绝。`tests/test_drawing_arch_pin.py:151`、`:199` | 否，10 项；同文件 `IntegrationTest` 未被本次命令选中 |
| `ArchStaleScanTest::scan_reports_stale_arch_pin_without_writing`、`scan_is_clean_when_pin_is_latest` | `prd_revision.scan_findings`。`tests/test_drawing_arch_pin.py:384` | 否，2 项；是真实扫描路径 |
| 影响面 `GateTest::none_never_blocks`、`minor_blocks_only_the_affected_set`、`major_blocks_all_four_points`、`missing_record_blocks_as_major`；`closed_drawing_is_exempt_and_reopened_restores`；`legacy_ledger_is_not_judged`；`reverify_debt_is_required_for_exempted_drawings` | 前四项经 `self.hold` 调 `arch_impact.check_hold`；随后分别为 `closed_drawings+check_hold`、`adoption_seq+check_hold`、`latest_record+exempted_drawings+debt_findings`。`tests/test_arch_impact_gate.py:37`、`:80`、`:108`、`:117` | 否，7 项 |
| `RegisterTest` 全部 11 项 | `unreadable_ledger_blocks_unregistered_arch` 调 `arch_register.check_file` 和 `arch.main(["check", …])`；其余 10 项调 `arch_register.register_file`，包括坏映射、缺证据、错误及过期 PRD pin。`tests/test_arch_register.py:75`、`:146`、`:158`、`:220`、`:228` | **是，11 项**；没有一项覆盖 #4 的两个驱动负例 |

## AC 表述与 schema 的关系

- **AC-102.1：要求有效，超出现行机器块。** REQ-83 明确规定无差距或退役日期不得注册（`prd/PRD-0001.md:1109`、`:2946`）。真实 ARCH 把它们放在正文 §12；`adrs[].gap` 是某个 ADR 的决策问题，不等于现状到目标的差距（`arch/ARCH-0001.rev19.md:1582`）。结论是**需求尚无机器表达或正文判据**，不是少调用了一个现成的 `@3` 字段校验器。
- **AC-103.4：是检查器源码及执行合同，不是 ARCH JSON 属性。** REQ-84 要求注入 `today`（`prd/PRD-0001.md:1120`）；`stable_view` 确实接收 `today`，但通用 `check_context.build` 连 `today` 都不接收（`src/codist/arch_drivers.py:40`、`src/codist/check_context.py:8`）。应在检查器执行或代码纪律门验收，不能把改模块 ID 当作执行证据。
- **AC-104.1：42 是历史分母，作为现行固定数量已过时。** 对 seq245 登记的 `ARCH-0001.rev19` 机器块解析计数：`modules` **97 行，97 个不同 ID**，不是 42 个，也不等于 97 个已落地源码模块。ARCH 已记载从 42 扩到 67 个现状模块加 5 个计划模块，并明确允许计划模块入表。见 `ledger/current.jsonl:245`、`arch/ARCH-0001.rev19.md:1029`、`arch/ARCH-0001.md:141`、`arch/ARCH-0001.md:277`。过时的是固定分母，不是“每个现有模块恰好映射一次”；已注册 AC 不应由修复者自行改写。

## 建议

1. **先修可独立验收的 #4。** 在 `arch_register.check_block` 接入 `arch_drivers.check`；用同一完整 `@3` 块分别删除 `priority`、`conflict_rule`，对 `check_file` 和 `register_file` 断言同码、注册不产生事件。先补齐现有正例夹具：`tests/test_arch_register.py:35` 的驱动只有 `id`，直接接线会使原有注册正例变红。
2. **差距、退役和纯计划证据分开验收。** 对 #1、#2，从真实完整 ARCH 正文各删一项，保留另一项和完全相同的机器块，交给负责 §12 的评审或正文检查入口；若决定机器强制，再版本化字段。对 #3，检查现状断言至少有一条可核对的实现证据，内容是否支撑断言仍由评审核对，不要按 `.md` 后缀一刀切。
3. **预算和墙钟各用正确输入。** #5 用真实 D8 这样的可测预算，保持阈值不变，只改变**获定义**的校准证据；验收“有 warning、退出 0”，不要用空预算代替。#6、#8 用同一新检查器做两版：一版消费注入的 `ctx.today`，一版直接读墙钟；经真实检查器调用链或源码纪律门验收，并单独保留 V5/V12 的既有例外。
4. **完整性、允许清单和反例都做成成对测试。** #7 比较版本化的应有模块集合，删除一个**仍有同组件兄弟**的模块应拒，不比较常数 42 或 97。#9 给 `_check_violations` 提供已确认的基线，同形状的旧例放、新例拒，owner/due 不授予豁免。#10 保持所有层的 `rejects` 有效，只删一个组件边界的反例，由能逐组件核对的入口报出该组件 ID。