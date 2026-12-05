# DRW-0008 REQ/AC 逐条对账

以 PRD rev33 的四条 `criterion` 原文按分号、逗号分句；同一分句中的斜线、或条件单列判定。下列都是现有测试或本轮只读探针，没有新增回归测试。原测试实跑见 `run/02-target-tests.out`，补充观察见 `run/04-audit-probe.out`。

## AC-101 / REQ-82

- **分句 1：无 ARCH/无 minimal 不得确认里程碑/出图** → `tests/test_milestone_arch_gate.py::GateTest.test_missing_arch_block_is_rejected`、`tests/test_milestone_arch_gate.py::GateTest.test_unregistered_arch_is_rejected`；出图 pin 门对应 `tests/test_drawing_arch_pin.py::SchemaGateTest.test_at6_requires_arch`、`tests/test_drawing_arch_pin.py::PinGateTest.test_unregistered_arch_is_unknown`。历史 `@5` 不追溯判 pin。
- **分句 2：ARCH 钉版本** → `tests/test_drawing_arch_pin.py::PinGateTest.test_unregistered_revision_is_unknown`、`tests/test_drawing_arch_pin.py::PinGateTest.test_wrong_pin_hash_is_refused`；ARCH 钉 PRD 由 `tests/test_arch_register.py::RegisterTest.test_register_then_idempotent` 验证事件 payload，`tests/test_arch_register.py::RegisterTest.test_stale_prd_pin_is_rejected` 拒旧版本。
- **分句 3：变更使图纸失效** → `tests/test_drawing_arch_pin.py::PinGateTest.test_stale_pin_is_blocked`（旧 pin 拒绝）、`tests/test_drawing_arch_pin.py::ArchStaleScanTest.test_scan_reports_stale_arch_pin_without_writing`（只读标失效）、`tests/test_arch_impact_gate.py::GateTest.test_minor_blocks_only_the_affected_set`、`tests/test_arch_impact_gate.py::GateTest.test_reverify_debt_is_required_for_exempted_drawings`（影响集合与复验债务）。
- **分句 4：minimal 无豁免理由或组件数超限被拒** → `tests/test_arch_novice.py::MinimalModeTest.test_missing_waiver_reason_is_rejected`、`tests/test_arch_novice.py::MinimalModeTest.test_more_than_three_components_is_rejected`，锁 `minimal_mode` 判定，不是里程碑或出图的集成证据。
- **分句 5：同一输入两次校验逐字节相同** → 未找到现成的 ARCH CLI 双跑字节断言。`tests/test_arch_register.py::RegisterTest.test_reregister_does_not_rewrite_the_snapshot` 是相邻的快照断言，不能替代。本轮探针实测相同夹具两次 ARCH CLI 都退出 0，UTF-8 输出同为 `b'[]\n'`；待补回归测试。

## AC-102 / REQ-83

- **分句 1：缺证据/假路径/无差距/无退役日期各自拒** → `tests/test_arch_evidence.py::EvidenceTest.test_missing_evidence_and_fake_path` 分别命中 `E_ARCH_EVIDENCE_MISSING` / `E_ARCH_EVIDENCE_UNKNOWN`；`tests/test_arch_register.py::RegisterTest.test_missing_evidence_is_rejected` 锁注册拒绝。差距及退役日期无对应断言，隔离夹具实测均被放行，见 `blocked.md`。
- **分句 2：引用可复算** → `tests/test_arch_evidence.py::EvidenceTest.test_existing_path_and_line_pass` 检验真实路径与行号从文件复核；`tests/test_arch_evidence.py::EvidenceTest.test_evidence_requires_line` 锁必须带行号。这不是对所引用内容语义的证明。
- **分句 3：只读计划写出的现状被拒** → 无对应测试；`plan_only` 探针退出 0，见 `blocked.md`。
- **分句 4：证据指向不存在文件或行号越界被拒** → `tests/test_arch_evidence.py::EvidenceTest.test_missing_evidence_and_fake_path`（不存在）、`tests/test_arch_evidence.py::EvidenceTest.test_line_out_of_range`（越界）；本轮 CLI 对照实测越界返回 `E_ARCH_EVIDENCE_LINE`。

## AC-103 / REQ-84

- **分句 1：同一输入（含固定时钟）双跑字节一致** → `tests/test_arch_drivers.py::DriverTest.test_same_clock_same_bytes`：固定日期下 `stable_view` 字符串严格相等，同一 UTF-8 编码对应同一字节序列；只证明该纯函数，不证明统一 ctx 已接线。
- **分句 2：无优先级/冲突规则拒** → `tests/test_arch_drivers.py::DriverTest.test_duplicate_priority_and_missing_budget` 锁重复优先级，不锁缺优先级；`tests/test_arch_drivers.py::DriverTest.test_missing_conflict_rule` 锁直接调用的拒绝。探针看到两个直接拒绝码，但共享 ARCH 检查入口均放行，见 `blocked.md`。
- **分句 3：预算只告警** → 无对应断言；`tests/test_arch_drivers.py::DriverTest.test_duplicate_priority_and_missing_budget` 的 `E_ARCH_BUDGET` 是空预算格式拒绝。未校准输入没有告警，见 `blocked.md`。
- **分句 4：检查器调用系统时钟被拒** → 无对应断言；带 `date.today()` 的检查器未被拦下，见 `blocked.md`。

## AC-104 / REQ-85

- **分句 1：42/42 映射** → `tests/test_arch_schema.py::SchemaTest.test_mapping_ok_and_violations`、`tests/test_arch_layers.py::LayerTest.test_unknown_layer_and_duplicate` 锁已声明行的组件、层及重复映射。不是冻结 42 项清单的完整性测试；空映射探针被放行，见 `blocked.md`。
- **分句 2：层闭集** → `tests/test_arch_layers_declared.py::DeclaredLayersTest.test_module_in_undeclared_layer_is_rejected`、`tests/test_arch_layers_declared.py::DeclaredLayersTest.test_depends_on_must_point_at_declared_layers`：按项目声明集拒未知层和依赖（`arch@3` / REQ-94）。
- **分句 3：检查器拿 ctx** → `tests/test_arch_layers.py::LayerTest.test_context_has_no_root` 只锁 builder 结果 `root is None`，没有证明调用方注入，见 `blocked.md`。
- **分句 4：allowlist 外新增违反拒** → `tests/test_arch_layers.py::LayerTest.test_violation_needs_owner_and_due` 只锁 owner/due 必填；有效形状但未获允许的新违反未拒，见 `blocked.md`。
- **分句 5：缺反例拒** → `tests/test_arch_layers_declared.py::DeclaredLayersTest.test_extension_layer_needs_definition_rejects_and_role` 锁缺失或空的层 `rejects`；逐组件边界缺反例仍放行，见 `blocked.md`。
