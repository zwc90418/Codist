# M7B T1 草稿报告（r1 退修后更新）：搭便车解耦

- **状态**：已按 `dispatch/M7B/T1/review/codex-r1.md`（P0=0 / P1=5 / P2=3）逐条修复并通过全部定向回归；待督导安排 `astra` r2 复审、授权 `tests/test_arch_v4_gates.py` 两处存量整数夹具同步与 T0 契约注册。未写 `report.md`，未调用 `codex`，未改动 Git、T2 文件及任何禁区文件。
- **依据**：`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §2.3 / §3 T1 / §4 / §5、`drawings/DRW-0022.md` T01（REQ-156 / REQ-157；AC-182 / AC-183）、`dispatch/M7B/T1/review/codex-r1.md`。

---

## 1. r1 评审问题逐条落点（T1-FIX）

| 编号 | 评审问题 | 修复落点（file:line） | 验证收据 |
|---|---|---|---|
| **P1-1** | 父版本可冒报 | `src/codist/drawing_registry.py:395-441`（`prior_revision` 经 `_registered_text_block` 从 hash 匹配的父 md/archive 取真实 `codist/drawing@<n>`，不取 artifact schema）；`src/codist/declarations.py:336-342`（父 schema 缺失或不符一律 `E_LEGACY_TASK_MODIFIED` 并返回 `top_version`）；`src/codist/drawing_checks.py:133-138`（注入真实父快照） | `tests/test_gate_decoupling.py` `LegacyAndPlanned.test_c2`（缺父 schema 拒、父 `@6` 冒报 `@2` 拒、只读探针返 7 不返 1，断言不落 `rev2.json`） |
| **P1-2** | 旧任务未按父版规则验 | `src/codist/drawing_checks.py:172-178`（`check_deliverable_trace` 按 `t_versions[position]` 对 `< 3` 历史任务豁免 `@3` 交付物追溯，同时保留图级 `@7` 与新增任务严格校验） | `tests/test_gate_decoupling.py` `LegacyAndPlanned.test_c1`（`@2` 历史任务无 `req_refs`/`infrastructure` + 新增 `@7` 任务同图：旧任务不报 `E_DELIVERABLE_NO_REQ`，新增任务必报；补齐后 CLI 退 0 并落 `rev2.json`） |
| **P1-3** | 收口拿未注册 ARCH 草稿 | `src/codist/plan_inputs.py:103-177`（`load_registered_arch` / `load_arch` 改为从已验证账本 `arch.registered` 取最新 rev + 核对 `arch/<id>.rev<n>.md` 字节与内容哈希，不读工作区草稿）；`src/codist/closure.py:820-832`（存在 `src/codist` 时 ARCH 缺失/不可核必阻断，不静默跳过） | `tests/test_gate_decoupling.py` `LegacyAndPlanned.test_c3`（草稿 rev26 改 `existing` 无法洗白已注册 rev25；快照篡改报 `E_ARCH_SNAPSHOT_HASH`；缺注册报 `E_ARCH_SNAPSHOT_MISSING`；一致即退 0）；真仓 `plan_inputs.load_arch(".")` 实测返回 `rev25` |
| **P1-4** | 整数 `due` 身份判错 | `src/codist/debt_due.py:25-106`（移除 `DUAL_ANCHOR_SINCE_REV`；新增冻结显式身份 `FROZEN_LEGACY_DUES` 空集 + `entry_identity`，未命中一律 `E_DEBT_DUE_BINDS_REV`）；`src/codist/arch_clock.py:82-119`、`src/codist/arch_layers.py:337-373`、`src/codist/arch_review.py:278-308`、`src/codist/closure.py:806-888`（三表与收口共用同一显式身份判据）；同步允许写集旧测试 `tests/test_arch_clock_shape.py`、`tests/test_arch_layer_imports.py`、`tests/test_arch_review.py` | `tests/test_gate_decoupling.py` `DebtDue.test_c1`（ARCH rev25 下新增 `due: 25` 三表与收口全报 `E_DEBT_DUE_BINDS_REV`；显式 `legacy_identities` 四处同口径） |
| **P1-5** | 写集与全量收据计数 | `tests/test_capability_claim_binding.py:55-58` 由督导授权更新 `399 → 402`（本轮保留未回退）；修正 r1 全量计数为 `39 failures + 19 errors = 58 总计`（扣除 `test_capability_claim_binding` 后 **57**，非"其余 58"），并在最终写集重取全套收据 | `dispatch/M7B/T1-FIX/run/01..06`（`test_capability_claim_binding` 已通过） |
| **P2-1** | 畸形 ratchet 行 | `src/codist/arch_register.py:222-238`（表键为唯一路径，先验行形状，禁止行内 `path` 覆盖表键，避免 `TypeError`）；`src/codist/arch_review.py:292-301`、`src/codist/closure.py:863-888`（仅缺 `due` 免检，显式 `due: null` / 非法值返回 `E_ARCH_RATCHET`） | `tests/test_gate_decoupling.py` `DebtDue.test_c3`（两条临时根反例：行内 `"path": ["bad"]` 与显式 `"due": null`，`arch check` CLI 与 `closure check` CLI 均退 2 且报 `E_ARCH_RATCHET`） |
| **P2-2** | 旧图测试 CLI 接缝 | `tests/test_gate_decoupling.py:92-99`（`_run_drawing` 经 `drawing.main` CLI 入口）、`LegacyAndPlanned.test_c1` & `test_c2`（正例、`@2/@7` 混图、篡改、缺父 schema、冒报 schema、`rev1` 禁用全部走 `drawing` CLI，断言退出码、finding code/path 及是否落盘新 revision） | `dispatch/M7B/T1-FIX/run/01-test-gate-decoupling.out`（8/8 OK） |
| **P2-3** | 迁移测试防旧码丢失 | `tests/test_gate_decoupling.py:66-76`、`LegacyAndPlanned.test_c4`（固定迁移前 `KNOWN_REJECT_CODES` 275 码与 `OTHER_CODES` 51 码的排序 SHA-256 摘要，断言当前仅增加合同 3 个新码，删任一旧码必红） | `dispatch/M7B/T1-FIX/run/01-test-gate-decoupling.out` |

---

## 2. 余量表对照（改前 / T1-FIX 改后行数）

| 文件 | 改前 | T1-FIX 改后 | 净变化 | 上限（§2.3 / ratchet） | 判定 |
|---|---:|---:|---:|---:|---|
| `src/codist/debt_due.py` | 0 | 187 | +187 | 200 | OK |
| `src/codist/codes.py` | 104 | 208 | +104 | 400 | OK |
| `src/codist/drawing_codes.py` | 808 | 725 | **-83** | 808（净增 ≤ 0） | OK |
| `src/codist/arch_model.py` | 87 | 99 | +12 | 400 | OK |
| `src/codist/arch.py` | 110 | 112 | +2 | 400 | OK |
| `src/codist/arch_register.py` | 476 | 489 | +13 | 493 | OK |
| `src/codist/arch_layers.py` | 400 | 397 | **-3** | 400（净增 ≤ 0） | OK |
| `src/codist/arch_clock.py` | 121 | 144 | +23 | 400 | OK |
| `src/codist/arch_review.py` | 295 | 321 | +26 | 400 | OK |
| `src/codist/closure.py` | 1218 | 1324 | +106 | 1440 | OK |
| `src/codist/plan_inputs.py` | 74 | 177 | +103 | 400 | OK |
| `src/codist/declarations.py` | 302 | 395 | +93 | 400 | OK |
| `src/codist/drawing_schema.py` | 1011 | 1011 | **0** | 1011（只同行改） | OK |
| `src/codist/drawing_checks.py` | 2362 | 2354 | **-8** | 2362（净增 ≤ 0） | OK |
| `src/codist/drawing_registry.py` | 537 | 524 | **-13** | 537（净增 ≤ 0） | OK |

---

## 3. 证据与测试结果（T1-FIX 最终写集）

| 序号 | 命令 | 证据文件 | Exit | 结果摘要 |
|---|---|---|---:|---|
| 01 | `py -3.12 -m unittest tests.test_gate_decoupling -v` | `dispatch/M7B/T1-FIX/run/01-test-gate-decoupling.out` | **0** | 8/8 OK |
| 02 | 定向 11 模块（含合同要求的 6 模块 + `test_layers` / `test_code_capability_trace` / `test_drawing_codes_have_fix` / `test_arch_models_declared` / `test_capability_claim_binding`） | `dispatch/M7B/T1-FIX/run/02-targeted.out` | **0** | 149 tests OK（2 skipped：Windows 非特权符号链接） |
| 03 | `py -3.12 -m codist.arch check arch/ARCH-0001.md` | `dispatch/M7B/T1-FIX/run/03-arch-check.out` | 2 | **T0 未注册前置**：唯一输出 `E_ARCH_PRD_MISMATCH /prd/rev: prd/REGISTRY.json 没有 PRD-0001 rev35 的登记` |
| 04 | `py -3.12 -m codist.doctor` | `dispatch/M7B/T1-FIX/run/04-doctor.out` | **0** | `interpreter/package/repository/credentials/host` 全 ok |
| 05 | 行数表与真仓 `plan_inputs.load_arch(".")` 探针 | `dispatch/M7B/T1-FIX/run/05-lines-and-probes.out` | **0** | 15 个生产文件全部在上限内；真仓 `load_arch(".")` 返回已注册 **rev25**（非草稿 rev26） |
| 06 | `py -3.12 -m unittest discover -s tests -t .` | `dispatch/M7B/T1-FIX/run/06-unittest-discover.out` | 1 | Ran 3399 tests（**45 failures + 19 errors = 64 总计**，3 skipped）；逐条归因见 §4 |

---

## 4. 未决项与全量失败精确归因

1. **r1 遗留计数更正与授权记录**：
   - `tests/test_capability_claim_binding.py:55-58` 已由督导授权将基线计数 `399 → 402`，本轮保留未回退，现已通过。
   - r1 报告的原始全量失败为 `39 failures + 19 errors = 58 总计`，扣除 `test_capability_claim_binding` 后为 **57**（非此前误写的"其余 58"）。
2. **T1-FIX 全量 `unittest discover` 64 条（45 failures + 19 errors）精确分解**：
   - **57 条（38 failures + 19 errors）为 T0 未注册草稿 + 仓内既有红测**（与 r1 扣除此项后一致）：
     - `prd/PRD-0001.md` rev35 未签字未落账、`arch/ARCH-0001.md` rev26 草稿与账本 rev25 差一版、`drawings/DRW-0022.md` 未进 `REVIEW-DEBT.json`、`docs/PROGRESS.md` 停在 rev34；
     - 1 条仓内既有登记红测 `test_t12fix2_write_isolation.py:460`。
   - **5 条 failures 为共享工作树中并行运行的 T2 worker 改动所致**（`drawing_arch_pin.py` / `prd_revision.py` / `slice_digest.py`，T1-FIX 未碰）：
     - `test_arch_impact_gate.UpgradedDrawingTest.test_old_pin_on_a_new_revision_still_hits_the_current_hold`
     - `test_arch_rollback.RollbackStaleTest.test_changed_content_does_report_stale`
     - `test_prd_revision_impact.FixtureScanTest.test_scan_impact_reports_pending_version`
     - `test_prd_revision_impact.SevenCategoriesTest.test_out_of_scope_change_is_prd_level`
     - `test_skill_tutorial_matches_tool.ArchStaleTutorialTest.test_semantic_content_exemption_is_taught`（`drawing_arch_pin.py` 的 `_same_content` 已被 T2 替换为 `slice_digest`）
   - **2 条 failures 为写集外既有旧测试仍使用整数 `due` 夹具（待督导授权同步）**：
     - `tests/test_arch_v4_gates.py:112,205`（`test_clock_known_added_expired_and_fixed`：`due=block["revision"]` / `rows[0]["due"] = 1`）
     - `tests/test_arch_v4_gates.py:285`（`test_ratchet_legacy_due_does_not_block_until_source_grows`：`due=20`）
     - 因严格执行 P1-4（生产 `FROZEN_LEGACY_DUES` 为空、不再按版本号 `< 26` 猜存量）且 `tests/test_arch_v4_gates.py` 不在 T1-FIX 允许写集内，本轮未擅改；建议督导授权将该文件两处夹具改为双锚（或显式 patch `debt_due.FROZEN_LEGACY_DUES`），与本轮已同步的 3 个旧测试口径一致。
3. **既有备注（`arch_ratchet.py` 不在 T1 写集）**：`arch_ratchet.py` 调 `arch_review.check_ratchet` 未传 `closed_milestones`/`today`；`arch_register.check_block` 与 `closure.check_debt_tables` 均已注入并覆核 `ratchet.json` 行内 `due`。
