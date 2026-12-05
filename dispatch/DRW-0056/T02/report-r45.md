STATUS: done

# DRW-0056/T02 · R45 施工报告（第 3 步：材料派生去重 + 调用方与历史迁移）

- 基线 HEAD：`fccd9b9f`（紧跟 `2ab9d3d6` 的 R46 预算更新提交；本轮未做任何 Git 操作，未跑评审）
- 改动文件：`src/codist/doc_facts.py`、`src/codist/doc_materials.py`、`src/codist/doc_receipt_binding.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`
- 未碰目录与红线：`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/**`、`reviews/**`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`；未跑 `arch register`、未 commit。

## 1. 五项目标逐条对照

### 迁移前/后求值计数对照（先红后绿实证）

迁移前探针已落盘 [`run/r45/00-before.out`](../../../run/r45/00-before.out)，迁移后由新用例 `test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7352`）精确锁定：

| 场景 | 指标 | 迁移前（`00-before.out`） | 迁移后 |
|---|---|---:|---:|
| 独立执行重放（`verify_document_receipt`） | `receipt_machine` / `upstream_material_excerpts` | 2 / 2 | **1 / 1** |
| 历史前驱带 `raw`（`document_receipt_inputs`） | `receipt_machine` / `_scope_and_pins` / `upstream_material_excerpts` / `_node_upstream` / `_verify_prior_identity` | 3 / 3 / 3 / 5 / 2 | **1 / 2 / 2 / 0 / 1** |
| 历史前驱无 `raw` 走同字节归档（`document_receipt_inputs`） | `receipt_machine` / `_scope_and_pins` / `upstream_material_excerpts` / `_node_upstream` / `_verify_prior_identity` | 4 / 3 / 3 / 5 / 2 | **1 / 2 / 2 / 0 / 1** |

---

### 目标 1：消除 `_replay_upstream_lines` 与 `_verify_prior_node` 中同一组上游的二次求值

- **旧行为**：
  1. 独立执行重放先在 `verify_document_receipt` 调 `receipt_machine` 与 `_binding_materials -> expected_upstream_lines -> upstream_material_excerpts`（丢弃展示文本仅留行号），进入 `_replay_document_receipt` 后又重新调一次 `receipt_machine`、重新调一次 `upstream_material_excerpts`，并重复比对 `receipt["upstream_lines"]`。
  2. `_verify_prior_node` 在 `_history_materials` 已用同字节 `raw` / `archive.raw` 解析 `block`、跑过 `_verify_prior_identity`、算出 `scope` / `pins` / `snapshots` / `upstream_excerpts` 后，读出 `.raw` 又无条件重复跑了一遍 `receipt_machine`、`_verify_prior_identity`、`_scope_and_pins`、`_make_node -> _node_upstream`，进入 `_replay_document_receipt` 再跑一遍 `receipt_machine` 和 `upstream_material_excerpts`。
  3. 非执行模式的 `_replay_upstream_lines` 独立维护了一套 `_scope_and_pins` + `upstream_material_excerpts` 派生，且返回的 5 元组在非执行模式下全部未被下游消费。
  4. `_check_prior_inputs` 对当前候选 `cur_map` 连续调用 3 次 `_node_upstream`（含 `_make_node`），且 `review_checks.py` 保留了与 `doc_delta.explicit_pin_problem`、`doc_receipt_binding.resolve_cross_drawing_pins` 完全重复的 `_explicit_pin_problem` / `_resolve_cross_drawing_pins`。
- **删了什么**：
  - `src/codist/doc_receipt_binding.py`：删 `expected_upstream_lines`（丢文本只留行号的薄包装）；升级为 `expected_upstream_excerpts`（`doc_receipt_binding.py:117-122`），由 `MaterialEvidence`（`doc_receipt_binding.py:63-71`）携带 `upstream_excerpts`、`block`、`scope`、`raw_sha256`。
  - `src/codist/review_checks.py`：删死函数 `_make_node`、删重复实现 `_explicit_pin_problem`（含 `_PIN_KINDS` / `_PIN_HASH`）与 `_resolve_cross_drawing_pins`；删 `_replay_upstream_lines` 内部重复的 `_scope_and_pins` + `upstream_material_excerpts` 分支和 5 元组死返回值；删 `_verify_prior_node` 对同字节已验原文的二次 `receipt_machine` / `_verify_prior_identity` / `_scope_and_pins` / `_node_upstream`；删 `_replay_document_receipt` 对已验 `materials.upstream_excerpts` 的二次重算与二次比较；删 `_check_prior_inputs` 对 `cur_map` / `bnode` 的重复 `_node_upstream`。
- **谁接手**：
  - `doc_receipt_binding.MaterialEvidence`（`63-71`）与 `expected_upstream_excerpts`（`117-122`）一次保存完整已验材料事实，`_check_upstream_lines`（`252-266`）直接消费 `evidence.upstream_excerpts`。
  - `doc_materials.upstream_index`（`doc_materials.py:383-388`）统一从已验快照构建上游视图，供 `_verify_prior_node`（`1558-1649`）与 `document_receipt_inputs`（`1694-1784`）共用。
  - `_binding_materials`（`review_checks.py:1332-1354`）与 `_history_materials`（`1356-1400`）成为唯一材料派生入口，`_replay_upstream_lines`（`1306-1330`）、`verify_document_receipt`（`1412-1443`）、`_replay_document_receipt`（`1451-1554`）直接复用其结果。
  - `_extra_drawing_pins`（`review_checks.py:337-348`）复用 `doc_receipt_binding.resolve_cross_drawing_pins`；`review_checks.py` 复用 `doc_delta.explicit_pin_problem`。
- **覆盖用例**：
  - `test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7352`，精确锁定调用计数）
  - `test_sharded_receipts_rebuild_coverage_within_size`（`:1959`，完整分片重放）
  - `test_delta_confirmed_milestone_round_trip`（`:2469`，四代确认里程碑）
  - `test_delta_drawing_projection_is_not_source`（`:4127`，图纸投影与无归档历史）
  - `test_delta_equivalent_repin_with_valid_task_traces`（`:4255`，等价换钉）
  - `test_delta_prior_replay_requires_historical_facts`（`:4516`，历史事实）
  - `test_pin_snapshot_read_once`（`:5785`，读取计数）
  - `test_merged_prior_outcomes_are_cached`（`:6890`，节点缓存）
  - `test_replay_unreadable_cross_drawing_registry_both_modes`（`:7295`，双模式损坏跨图注册表）

---

### 目标 2：`_verify_prior_node` 的字典 reader 回灌清零

- **旧行为**：R42 调查指出 `_verify_prior_node` 曾把首读 JSON/raw 回灌进字典 reader 重入签发入口。
- **核查与处置**：复核当前全仓 `src/codist/*.py`，R44 已删净字典 reader 回灌；本轮进一步收紧 `read_prior_bytes`（`review_checks.py:890-899`）返回显式三态 `("ok" | "missing" | "error", bytes | None, findings)`，仍为全仓唯一实际 `.raw` 读点，`_verify_prior_node`（`1580-1645`）直接把 `bound=sealed` 与 `cur_block=prior_block` 交给 `_replay_document_receipt`，零重入、零字典 reader 回灌。
- **覆盖用例**：
  - `test_document_fact_boundaries`（`tests/test_doc_review_run.py:6261`，AST 扫描全仓 `SealedBytes` 唯一构造点与 `read_prior_bytes` 唯一 `.raw` 读点）
  - `test_replay_preserves_sealed_json_when_reader_reuses_bytearray`（`:6664`）
  - `test_r45_single_material_derivation_and_explicit_prior_status`（`:7352`，`seal == 1`、`read_prior == 1`）

---

### 目标 3：`document_receipt_inputs` 与非执行路径中从收据兜底取 pins / 必需种类规则集中

- **旧行为**：
  1. `REQUIRED_PIN_KINDS` 原本定义在 `doc_receipt_binding.py`，生产端 `document_receipt_inputs` 自行做 `present_kinds` 集合差，校验端 `_check_materials` 又做一遍集合差。
  2. `_replay_upstream_lines` 无会话分支仍残留 `list(expected_pins or (receipt.get("pins") ...))` 从收据兜底取 pins 的死分支。
  3. `document_receipt_inputs` 自行手写 `upstream_materials` 构造列表，且未将 `up_snaps` 复用为 `cur_up`。
- **删了什么**：
  - `src/codist/doc_receipt_binding.py`：删重复常量 `REQUIRED_PIN_KINDS`，改为从 `doc_facts` 导入 `REQUIRED_PIN_KINDS` 与 `missing_pin_kinds`（`doc_receipt_binding.py:12, 276`）。
  - `src/codist/review_checks.py`：删 `_replay_upstream_lines` 中从 `receipt.get("pins")` 兜底取 pins 的死返回值；删 `document_receipt_inputs` 的手工 `present_kinds` 集合差与手写 `upstream_materials` 推导。
- **谁接手**：
  - `src/codist/doc_facts.py:317-321`：`REQUIRED_PIN_KINDS` 与 `missing_pin_kinds` 成为必需上游种类的唯一权威定义。
  - `src/codist/review_checks.py:1753, 1779-1782`：`document_receipt_inputs` 从同版机器块/注册事实/确认事件经 `_scope_and_pins` 派生一次，通过 `doc_facts.missing_pin_kinds` 校验必需种类，通过 `doc_materials.upstream_material_rows` 与 `doc_materials.upstream_index` 复用已验快照。
- **覆盖用例**：
  - `test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7352`，断言 `doc_receipt_binding.REQUIRED_PIN_KINDS is doc_facts.REQUIRED_PIN_KINDS`）
  - `test_four_document_types_execute_then_register`（`:286`）
  - `test_scope_is_local_and_missing_one_ac_fails`（`:1149`，含缺 PRD pin 的 ARCH 拒绝）
  - `test_document_fact_boundaries`（`:6261`）

---

### 目标 4：淘汰 `_check_prior_inputs` 的 `node is None and not findings` 缺件推断

- **旧行为**：`_verify_prior_node` 在 `read_prior_bytes` 读不到 `.raw` 时往旁路 `state["missing_snapshots"]` 写版本号，`_check_prior_inputs` 通过 `"missing_prior_report" if prior_report is None else ("prior_evidence_stale" if findings else ("prior_evidence_unverifiable" if node is None else "prior_item_not_clear"))` 靠“没 findings 且 `node is None`”推断真缺件。
- **删了什么**：
  - 删旁路集合 `state["missing_snapshots"]`；删 `_check_prior_inputs` 的 `node is None` 嵌套三元缺件推断。
- **谁接手**：
  - `read_prior_bytes`（`review_checks.py:890-899`）显式返回三态 `"ok" | "missing" | "error"`。
  - `_verify_prior_node`（`1558-1649`）显式返回 `(node, findings, status)`，其中 `status` 仅在已签发且规范键实读 `"missing"` 时为 `"missing_snapshot"`，其余失败一律 `"rejected"`，通过唯一写者 `_remember_node`（`839-841`）写入 `node_cache`。
  - `_check_prior_inputs`（`1655-1692`）按显式映射表 `_PRIOR_MISSING_REASON`（`1556`）分别映射：**未供前报（`unsupplied` → `missing_prior_report`）/ 前置拒绝（`rejected` → `prior_evidence_stale`）/ 真缺件（`missing_snapshot` → `prior_evidence_unverifiable`）/ 非 clear（`ok` → `prior_item_not_clear`）**，`missing_snapshot` 布尔值与 `receipt_verified` 均直接由显式状态派生。
- **覆盖用例**：
  - `test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7352`，逐一验证未供前报 / 前置拒绝 / 真缺件三态）
  - `test_missing_raw_does_not_mask_exec_conflict_or_io_error`（`:6020`）
  - `test_prior_metadata_conflicts_outrank_missing_snapshot`（`:6561`）
  - `test_prior_invalid_upstream_lines_rejected_before_raw`（`:7182`）
  - `test_prior_invalid_evidence_shard_entry_rejected_before_raw`（`:7239`）

---

### 目标 5：清理 `doc_delta` 自报清单建字典派生，并用权威快照应有行严格比较

- **旧行为**：`doc_delta.py` 的 `same_exec_artifact` / `preflight_exec_materials` 已于 R44 清除；但生产端 `document_receipt_inputs` 与校验端 `doc_receipt_binding._check_materials` 仍各自手工拼装/逐字段比对 `upstream_materials` 行（且校验端未拒绝多余键）。
- **删了什么**：
  - 核实 `doc_delta.py` 已零残留 `same_exec_artifact` / `preflight_exec_materials` 或其他自报字典代码。
  - `src/codist/doc_receipt_binding.py`：删 `_check_materials` 内手工逐字段拼装比较与 `len(order) != len(authority)` 冗余分支。
- **谁接手**：
  - `src/codist/doc_materials.py:374-381`：`upstream_material_rows(snapshots)` 统一由权威已验快照生成规范排序的应有 `upstream_materials` 行列表，生产端 `document_receipt_inputs`（`review_checks.py:1779`）与校验端 `doc_receipt_binding._check_materials`（`doc_receipt_binding.py:269-305`）共用。
  - `_check_materials` 先按逐项检查锁定坏类型（含 bool 冒充 int）、路径重复与排序错误的精确路径 `/input/doc_receipt/exec/upstream_materials/{pos}`，再与 `upstream_material_rows(evidence.snapshots)` 严格相等比较（多余字段亦拒绝）。
- **覆盖用例**：
  - `test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7352`，断言 `doc_delta` 无残留且 `upstream_materials` 多余键被拒）
  - `test_exec_binds_upstream_material_raw_sha256`（`:5979`）
  - `test_standalone_replay_checks_exec_materials_before_raw`（`:7034`）
  - `test_document_fact_boundaries`（`:6261`）

---

## 2. 八文件行数预算表（C-6）

| 文件 | 变更前 | 变更后 | Δ | 硬顶 | 本轮要求与状态 |
|---|---:|---:|---:|---:|---|
| `src/codist/review_checks.py` | 1814 | **1784** | **−30** | 1817 | PASS（净减 −30，优于目标 −5～−15，余 33 行） |
| `src/codist/doc_receipt_binding.py` | 392 | **392** | 0 | 400 | PASS（余 8 行，0 分号，无单行多语句） |
| `src/codist/doc_materials.py` | 375 | **391** | +16 | 400 | PASS（余 9 行，0 分号，承接共用辅助） |
| `src/codist/doc_facts.py` | 391 | **396** | +5 | 400 | PASS（+5 落入 +0～+5，必需种类唯一来源） |
| `src/codist/doc_delta.py` | 369 | **369** | 0 | 400 | PASS（Δ0，未改动，无自报字典残留） |
| `src/codist/doc_snapshot.py` | 370 | **370** | 0 | 400 | PASS（Δ0，未改动） |
| `src/codist/doc_review.py` | 400 | **400** | 0 | 400 | PASS（Δ0，未改动） |
| `tests/test_doc_review_run.py` | 7354 | **7450** | +96 | 无硬顶 | PASS（新增 1 项 R45 综合回归用例） |

## 3. 证据表与 C-1…C-6 尾部输出

| 编号 | 阶段 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| BEFORE | red/baseline | 重复求值计数探针（独立重放 + 带/无 raw 历史前驱） | 0 | `run/r45/00-before.out` | `df0fd19146059dfeaf65399ae76f55288e54e7d67205fe1851a4420c489ba7b9` |
| C-1 | green | `python -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r45/01-doc.out` | `7a60f2767f12e011f6ca16ae8083e3fdd3291069775eb133b0bd00823553ae18` |
| C-2 | green | `python -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r45/02-m6.out` | `adb6d59dc8aaf59c1817316904658314021fff4e2638378514b98115a867ddba` |
| C-3 | green | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r45/03-regression.out` | `eec0200cd2dfbf0ef122648f092efb2cde13819e4be0c941a9840953db44d3ac` |
| C-4 | green | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r45/04-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r45/05-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| C-6 | green | 八文件行数统计 | 0 | `run/r45/06-budgets.out` | `e30fb59df6b3f37ecbc65df702f81c1c25eecaa114c8039e6446d500e3455589` |

### C-1 … C-6 尾部输出

- **C-1 (`run/r45/01-doc.out`)**：
  ```text
  ----------------------------------------------------------------------
  Ran 48 tests in 21.312s

  OK
  ```
- **C-2 (`run/r45/02-m6.out`)**：
  ```text
  ----------------------------------------------------------------------
  Ran 66 tests in 2.565s

  OK
  ```
- **C-3 (`run/r45/03-regression.out`)**：
  ```text
  Ran 93 tests in 1.872s

  OK
  ```
- **C-4 (`run/r45/04-arch.out`)**：
  ```text
  arch.line_limit: 400
  W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/doc_receipt_binding.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）
    fix: 已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口
  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
  ```
- **C-5 (`run/r45/05-diff-check.out`)**：空输出，退出码 0。
- **C-6 (`run/r45/06-budgets.out`)**：
  ```text
  src/codist/doc_receipt_binding.py: 392
  src/codist/review_checks.py: 1784
  src/codist/doc_materials.py: 391
  src/codist/doc_review.py: 400
  src/codist/doc_delta.py: 369
  src/codist/doc_snapshot.py: 370
  src/codist/doc_facts.py: 396
  tests/test_doc_review_run.py: 7450
  ```

## 4. 未做清单（故意保留的派生边界）

1. **非执行摘录重建（`require_execution=False` 且无仓库会话）**：保留 `_replay_upstream_lines` 中对显式 `upstream_excerpts` 的展示行号与摘要校验，供离线摘录重建题面使用；不签发 `SealedBytes`、不产生执行或继承资格。
2. **签发前未持有同字节原文的历史前驱（未传 `raw` 的 `milestones`、无归档仅 `.json` 投影的历史 `drawing` / `prd` / `arch`、以及无 `prev_block` 的历史 `arch`）**：`MaterialEvidence.raw_sha256` 保持为 `None`，读出 `.raw` 后仍必须解析真实原文机器块、执行 `_verify_prior_identity`（校验 ID/revision/注册内容哈希或里程碑确认事件 `plan_digest`）、核对真草案派生的 pins 与签发 pins 一致，并在 `_replay_document_receipt` 按真实正文与 `prior_scope` 重算展示行并核对 `receipt["upstream_lines"]`。理由：注册投影或确认事件不能替代正文才揭示的完整草案语义与 `architecture.modules` 摘录词元。
3. **无前报节点的历史中间版（`_load_mid_node` 与 `_check_prior_inputs` 的回退 `base_pin_map`）**：未命中已验前驱节点缓存时，仍按需单次调用 `_scope_and_pins` / `_node_upstream`（底层经 `SnapshotSession` 缓存，单路径只读盘一次），用于逐跳等价性比对。
4. **生产端 `document_receipt_inputs` 的 `_verified_pin_map` 与 `upstream_material_excerpts` 分离调用**：两者共享同一 `SnapshotSession` 内存快照缓存（零重复磁盘读），分别负责 pin 集合闭集/重复/形状报错（`/input/pins`）与展示摘录切片生成（`E_RUBRIC_FACTS_UNREADABLE`），故意保留两者的既有错误码与路径边界。

## 自评审状态

P0/P1 待评（审计通道由督导在 codex 额度恢复后以 `gpt-6.2-astra` 发起）；本轮未跑评审。
