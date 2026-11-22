# M7B T1-FIX 修复报告（对应 `codex-r1.md` P1=5 / P2=3）

## 结论

- **状态**：`T1FIX_DONE`。`dispatch/M7B/T1/review/codex-r1.md` 的 **5 项 P1 与 3 项 P2 全部修复并验证**；全部 15 个生产文件均在余量上限内；6 个合同定向模块（及扩展 11 模块共 149 用例）全绿（exit 0，2 skipped）；`codist.doctor` exit 0；未碰 Git、T2 文件及任何禁区文件，未写 `report.md`，未调用 `codex`。
- **需督导知悉的 1 处写集外旧测试**：严格落实 P1-4（取消 `current_rev < 26` 猜存量、生产 `FROZEN_LEGACY_DUES = frozenset()`）后，写集外既有测试 `tests/test_arch_v4_gates.py`（L112/L205 `due=1`、L285 `due=20`）出现 2 条预期失败（`E_DEBT_DUE_BINDS_REV`），因不在本轮允许写集故未擅改，请督导授权按同口径改为双锚或显式 legacy identity。

---

## 1. P1 / P2 逐条修复落点

| 编号 | 修复内容 | 文件与行号 |
|---|---|---|
| **P1-1** | `prior_revision` 从 hash 匹配的父正文/归档提取真实 `codist/drawing@<n>`；`effective_task_schema` 在父 schema 缺失或不符时一律报 `E_LEGACY_TASK_MODIFIED` 并返回 `top_version`；补真实 `drawing amend` CLI 反例（缺父 schema、父 `@6` 冒报 `@2`）及只读探针断言 | `src/codist/drawing_registry.py:395-441`、`src/codist/declarations.py:336-342`、`src/codist/drawing_checks.py:133-138`、`tests/test_gate_decoupling.py:617-670` |
| **P1-2** | `check_deliverable_trace` 消费 `t_versions[position]`，对 `< 3` 历史任务豁免 `@3` 交付物追溯，保留图级 `@7` 与新增任务严格校验；补 `@2` 历史任务（无 `req_refs`/`infrastructure`）+ 新增 `@7` 任务同图正反 CLI 用例 | `src/codist/drawing_checks.py:172-178`、`tests/test_gate_decoupling.py:553-595` |
| **P1-3** | `plan_inputs.load_registered_arch` / `load_arch` 改为只认已验证账本最新 `arch.registered` + 核对 `arch/<id>.rev<n>.md` 字节与内容哈希，绝不读未注册草稿；`closure.py` 在存在 `src/codist` 且 ARCH 缺失/不可核时必阻断；补草稿 rev26 vs 账本 rev25 / 哈希篡改 / 缺注册 / 一致通过 4 态 CLI 用例 | `src/codist/plan_inputs.py:103-177`、`src/codist/closure.py:820-832`、`tests/test_gate_decoupling.py:729-805` |
| **P1-4** | 移除 `DUAL_ANCHOR_SINCE_REV`；`debt_due` 引入显式冻结身份 `FROZEN_LEGACY_DUES`（空集）与 `entry_identity`，三表与 `closure.check_debt_tables` 共用判据；补 ARCH rev25 下新增 `due: 25` 全报 `E_DEBT_DUE_BINDS_REV` 及显式 `legacy_identities` 一致性用例；同步 3 个允许写集旧测试 | `src/codist/debt_due.py:25-106`、`src/codist/arch_clock.py:82-119`、`src/codist/arch_layers.py:337-373`、`src/codist/arch_review.py:278-308`、`src/codist/closure.py:806-888`、`tests/test_arch_clock_shape.py`、`tests/test_arch_layer_imports.py`、`tests/test_arch_review.py` |
| **P1-5** | 保留督导对 `tests/test_capability_claim_binding.py` 的 `402` 更新；修正 `dispatch/M7B/T1/draft-report.md` 的 r1 计数（39+19=58，扣除此条为 57）并在最终写集重取全套收据 | `dispatch/M7B/T1/draft-report.md`、`dispatch/M7B/T1-FIX/run/01..06` |
| **P2-1** | `arch_register.py` 以表键为唯一路径、先验行形状、禁行内 `path` 覆盖表键；`arch_review.py` 与 `closure.py` 仅缺 `due` 免检，显式 `due: null` / 非法值返回 `E_ARCH_RATCHET`；补两条临时根 CLI 反例 | `src/codist/arch_register.py:222-238`、`src/codist/arch_review.py:292-301`、`src/codist/closure.py:863-888`、`tests/test_gate_decoupling.py:468-493` |
| **P2-2** | `tests/test_gate_decoupling.py` 旧图正例、篡改/冒报/缺父 schema 反例及 `rev1` 禁用反例全部经 `drawing.main` CLI 进入，断言退出码、finding code/path 及是否生成新 revision | `tests/test_gate_decoupling.py:92-99,525-705` |
| **P2-3** | 固定迁移前 `KNOWN_REJECT_CODES`（275 码）与 `OTHER_CODES`（51 码）的排序 SHA-256 摘要，断言当前集合仅新增合同 3 码，删任一旧码必红 | `tests/test_gate_decoupling.py:66-76,838-856` |

---

## 2. 规模余量复核（均合规）

| 文件 | 改前 | 改后 | 净变化 | 上限 | 判定 |
|---|---:|---:|---:|---:|---|
| `debt_due.py` | 0 | 187 | +187 | 200 | OK |
| `codes.py` | 104 | 208 | +104 | 400 | OK |
| `drawing_codes.py` | 808 | 725 | **-83** | 808 | OK |
| `arch_model.py` | 87 | 99 | +12 | 400 | OK |
| `arch.py` | 110 | 112 | +2 | 400 | OK |
| `arch_register.py` | 476 | 489 | +13 | 493 | OK |
| `arch_layers.py` | 400 | 397 | **-3** | 400 | OK |
| `arch_clock.py` | 121 | 144 | +23 | 400 | OK |
| `arch_review.py` | 295 | 321 | +26 | 400 | OK |
| `closure.py` | 1218 | 1324 | +106 | 1440 | OK |
| `plan_inputs.py` | 74 | 177 | +103 | 400 | OK |
| `declarations.py` | 302 | 395 | +93 | 400 | OK |
| `drawing_schema.py` | 1011 | 1011 | **0** | 1011 | OK |
| `drawing_checks.py` | 2362 | 2354 | **-8** | 2362 | OK |
| `drawing_registry.py` | 537 | 524 | **-13** | 537 | OK |

---

## 3. 测试与收据

| 证据文件 | Exit | 结果 |
|---|---:|---|
| `dispatch/M7B/T1-FIX/run/01-test-gate-decoupling.out` | **0** | 8/8 OK |
| `dispatch/M7B/T1-FIX/run/02-targeted.out` | **0** | 149 OK, 2 skipped（含合同要求的 6 模块 + 5 个回归模块） |
| `dispatch/M7B/T1-FIX/run/03-arch-check.out` | 2 | 仅 T0 未注册 PRD rev35（`E_ARCH_PRD_MISMATCH`） |
| `dispatch/M7B/T1-FIX/run/04-doctor.out` | **0** | 全项 ok |
| `dispatch/M7B/T1-FIX/run/05-lines-and-probes.out` | **0** | 15 文件行数合规；真仓 `plan_inputs.load_arch(".")` 返回已注册 `rev25` |
| `dispatch/M7B/T1-FIX/run/06-unittest-discover.out` | 1 | Ran 3399 tests（45 failures + 19 errors = 64 总计，3 skipped）：**57** 条 T0 未注册草稿 + 既有 `test_t12fix2_write_isolation`；**5** 条为并行 T2 worker 改动（`drawing_arch_pin.py` / `prd_revision.py`）；**2** 条为写集外 `tests/test_arch_v4_gates.py` 存量整数 `due` 夹具（L112/L205/L285） |
