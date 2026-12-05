STATUS: done

# DRW-0057 / T14 施工回执：AC-214 同哈希门禁裁决（`@2` 形状 + 纯函数裁决 + 四处真实消费）

**结论：已完成并交付 AC-214（REQ-188）全部五条验收与 C-42；独立评审 `gpt-6.2-astra` 经 R1 → R2 → R3 收敛至 `verdict: pass`（P0=0 / P1=0 / P2=0）；未动写集外文件，未执行 Git 写操作。**

---

## 1. 改动映射（改在哪 → 满足 AC-214/cN → 哪条反例杀死哪个变异）

| 改动位置 | 满足条款 | 核心实现 | 反例杀死变异 |
|---|---|---|---|
| `src/codist/gate_adjudication.py`（新建，354 行，domain 纯函数） | AC-214/c1–c5、REQ-188 | 统一实现 `payload_violations`、`grant_scope_violations`、`unadjudicable_category`、`decide`、`decide_debt`、`fold_findings`、`fold_drawing_findings`、`verify_drawing_close`、`fold_milestone_findings`、`gate_wrong_todos`、`rubric_calibrations`、`brief_escalations`；零 I/O、零账本写入、零墙钟、不调 CLI | C-26 杀死「无 grant 放行 / 多条 grant 静默取第一条 / `review_wrong` 解除门禁 / 非 `reviewer` 落账」；C-27 杀死「改 1 字节仍放行」；C-28 杀死「换别名码 / 改文案 / 伪造 `fid` 绕过四类闭集」；C-29 杀死「重复回放双计 / `review_wrong` 进待办或升级」 |
| `src/codist/ledger_shapes.py`、`src/codist/ledger_core.py:427` | AC-214/c1、c3、c5 | `GATE_ADJUDICATION_SHAPE` 严格锁定 `@2` 六必填键（`schema`/`source`/`code`/`ruling`/`reason`/`artifact`），禁 `fid`/`verdict` 及额外键；`GRANT_SCOPE_FIELDS` 新增 `gate_adjudication@1`（`artifact`/`code`）；v1 形状保留于 `SHAPES["finding.adjudicated"]` 按 `schema` 显式分流；`ledger_core.py:427` 将 `finding.adjudicated` 形状拒绝码统一为 `E_LEDGER_SCHEMA` | `tests/test_event_payload_shapes.py:390` + `tests/test_m10_debt.py:381`（`test_malformed_gate_adjudication_fails_real_reader`）杀死「`@2` 缺键仍报 `E_SEGMENT_TAMPERED` 或报缺 `fid`/`verdict`」；C-30 杀死「`@2` 混入 `fid`/`verdict` 或 v1 混入 `@2` 键放行」 |
| `src/codist/drawing.py`（`check_file:397-412`、`close_drawing:1219-1226`） | AC-214/c1、c2 | 注册入口调用 `gate_adjudication.fold_drawing_findings`，放行时原 finding 标 `severity="adjudicated"` 且把 `kind="gate_adjudication"` 投影（含原始 `finding`）单列进返回结果，并做磁盘字节漂移防 TOCTOU；关图入口在 `with ledger.locked():` 锁内重读磁盘正本重算 `live_hash`（缺失/不可读/身份不符均不回退旧内存块），先经 `verify_drawing_close` 再比对 `live_hash == drawing_hash(block)` | C-26 真实 `drawing register --stage full` + `drawing close` 验证同哈希放行；C-27 1/2a/2b/2c 杀死「改 1 字节注册仍过 / 改 1 字节关图仍过 / 持旧内存块 TOCTOU 关图 / 删磁盘正本回退旧内存哈希关图」 |
| `src/codist/closure.py`（`_collect_fixed:1119-1130`、`_public:1170`）、`src/codist/closure_model.py`（`:889-923`） | AC-214/c1、c2 | 收口在 `findings` 形成后、`evidence_waiver.apply_milestone_waivers` 前调用 `gate_adjudication.fold_milestone_findings`，单列 `adjudicated` 投影并将原 finding 留在 `findings` 不删；`closure_model` 将 `gate_adjudication` 纳入 `summary_entries`/`decision_summary` 并从 `_is_verified_entry` 排除，同时保持 `three_column_report` 三栏结构兼容 | C-26 真实 `closure check` & `confirm` 验证单列 `adjudicated` 与 `evidence` 投影、不进 `verified` 栏；C-27 3 杀死「改 1 字节后收口仍放行」；`tests.test_m10_waiver` 10/10 锁定三栏结构无回归 |
| `src/codist/closure_debt.py`（`:232-246`、`:285-315`） | AC-214/c1、c2 | 删除独立裁决逻辑，统一调用 `gate_adjudication.decide_debt`；`_proof_file` 仅验凭证文件自身完整性，`_live_artifact_hash` 从磁盘正本重算制品哈希并经 domain `decide` 核验；通过后在 `target["adjudication"]` 写入带 `finding=dict(row)` 的 domain 投影 | C-26 真实 `closure_debt.main` 验证同哈希放行且 `proof_sha256 != artifact.hash`；C-27 4 杀死「proof 未变、制品改 1 字节时借 proof 哈希放行」 |
| `src/codist/supervisor_brief.py`（`:63-66`、`:193-201`、`:217-223`） | AC-214/c4 | `extract_context` 提取 `gate_wrong_todos`、`brief_escalations`、`rubric_calibrations`；`render_brief` 显式渲染 `gate.escalation`（同码第 3 次升级，置顶优先）、`gate.todo`（含 `owner` + `due`）与 `rubric.calibration`（`review_wrong` 校准，不生待办、不升级） | C-29 杀死「不足 3 次提前升级 / 满 3 次未升级 / `review_wrong` 进待办或升级 / 简报丢失校准条目 / 重复回放重计或写事件」 |
| `tests/test_m10_adjudication.py`（新建，557 行）、`tests/test_event_payload_shapes.py`、`tests/test_m10_debt.py` | AC-214/c1–c5、C-42 | 单一隔离 root、单一账本与同一 `E_RUN_DEBT_EXPIRED` 事件链端到端覆盖注册/关图/收口/债务四条真实 CLI 入口及全部负例与 golden v1 兼容断言 | C-26…C-30 与 C-42 全绿；`test_m10_debt` + `test_event_payload_shapes` 41/41 全绿 |

---

## 2. proof 哈希 vs 制品哈希处置说明

- **缺陷原状**：`src/codist/closure_debt.py:301` 旧实现将 `evidence["sha256"]`（凭证文件哈希）传给 `_gate_binding` 当作制品哈希，导致制品改字节而凭证文件不变时无法失效。
- **本轮处置**：
  1. `_proof_file(root, evidence)` 只用于核对凭证文件本身未被篡改，**绝不再把 `evidence["sha256"]` 传给 `_gate_binding` 或 `gate_adjudication.decide`**。
  2. 新增 `_live_artifact_hash(root, artifact)`，从磁盘正本（`drawings/<id>.md` / `prd/<id>.md`）重新解析并重算 `drawing_hash` / `prd_hash`，再交给 `gate_adjudication.decide_debt` → `gate_adjudication.decide` 与原债 `artifact.hash`、事件 `payload.artifact.hash` 及账本最新注册事件哈希做四方比对。
  3. 同步在 `tests/test_m10_adjudication.py` C-26（显式断言 `proof_ref["sha256"] != art["hash"]` 仍放行）与 C-27（proof 字节与 `sha256` 丝毫未变、仅改图纸正本 1 字节，完整 `closure_debt.main` CLI 报 `E_FIELD_MISSING` 阻断）双重锁死。

---

## 3. 七组自证命令与实测结果（最终版代码复跑）

所有测试均以 `$env:PYTHONPATH='src'`、`py -X utf8`（Python 3.12）实跑：

| # | 验收项 | 命令 | 退出码 | 关键输出 |
|---|---|---|---:|---|
| 1a | C-26（AC-214/c1） | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_unblocks_same_hash` | `0` | `Ran 1 test in 1.601s — OK` |
| 1b | C-27（AC-214/c2） | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_bound_to_hash` | `0` | `Ran 1 test in 1.177s — OK` |
| 1c | C-28（AC-214/c3） | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_unadjudicable_codes_rejected` | `0` | `Ran 1 test in 0.014s — OK` |
| 1d | C-29（AC-214/c4） | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_gate_wrong_creates_todo` | `0` | `Ran 1 test in 0.288s — OK` |
| 1e | C-30（AC-214/c5） | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_legacy_events_still_valid` | `0` | `Ran 1 test in 0.055s — OK` |
| 2 | C-42（整模块复跑） | `py -X utf8 -m unittest tests.test_m10_adjudication` | `0` | `Ran 5 tests in 3.330s — OK` |
| 3 | 债务 + 形状回归 | `py -X utf8 -m unittest tests.test_m10_debt tests.test_event_payload_shapes` | `0` | `Ran 41 tests in 26.308s — OK`（实证 `E_LEDGER_SCHEMA: ... finding.adjudicated payload 形状不合（E_PAYLOAD_SCHEMA）：缺必填键 ['artifact']`） |
| 4a | 性质豁免回归 | `py -X utf8 -m unittest tests.test_m10_waiver` | `0` | `Ran 10 tests in 49.351s — OK` |
| 4b | 评审债回归（存量红） | `py -X utf8 -m unittest tests.test_review_debt` | `1` | `FAIL: test_real_debt_enumerates_every_drawing ... AssertionError: 81 != 76`；`Ran 11 tests in 0.460s — FAILED (failures=1)`（存量红，由 T04/C-40 / T15 负责，按合同未动 `tests/support.py`） |
| 4c | 附加生命周期与简报回归 | `py -X utf8 -m unittest tests.test_m10_adjudication tests.test_drawing_lifecycle tests.test_drawing_lifecycle_e2e tests.test_drawing_reopen tests.test_m10_close_basis tests.test_m10_redispatch` 与 `tests.test_supervisor_briefs` | `0` | `Ran 65 tests in 9.329s — OK`；`Ran 52 tests in 8.834s — OK` |
| 5 | 图纸检查 | `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 6 | 架构检查 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `arch.line_limit: 400`；仅两条既有/预期告警（`W_ARCH_PLANNED_MATERIALIZED` 施工期告警、`W_ARCH_BUDGET_UNCALIBRATED`），零阻断 |
| 7 | 行数余量 | `py -X utf8 -m codist.arch headroom` | `0` | 第 1 节全部 8 个生产文件均未超限且无负剩余（详见下表） |

---

## 4. 写集与行数对照表

| 文件 | 本轮前 | 本轮后 | 净变化 | 合同上限 | `arch headroom` 剩余 |
|---|---:|---:|---:|---:|---:|
| `src/codist/gate_adjudication.py` | 0 | **354** | +354 | ≤ 400（目标 360） | 46（低于 400 基线） |
| `src/codist/ledger_shapes.py` | 597 | **605** | +8 | ≤ 660 | **15** |
| `src/codist/ledger_core.py` | 1102 | **1102** | 0 | 净增 ≤ 3 | **68** |
| `src/codist/drawing.py` | 1676 | **1676** | 0 | ≤ 1720 | **4** |
| `src/codist/closure.py` | 1497 | **1500** | +3 | ≤ 1560 | **0** |
| `src/codist/closure_model.py` | 930 | **930** | 0 | ≤ 950 | **0** |
| `src/codist/closure_debt.py` | 430 | **430** | 0 | ≤ 450 | **0** |
| `src/codist/supervisor_brief.py` | 400 | **414** | +14 | ≤ 420 | **6** |
| `tests/test_m10_adjudication.py` | 0 | **557** | +557 | ≤ 1200 | 不计 |
| `tests/test_event_payload_shapes.py` | 545 | **545** | 0 | 只改 @2 断言 | 不计 |
| `tests/test_m10_debt.py` | 466 | **468** | +2 | 只改那一条负例 | 不计 |

---

## 5. 独立评审记录（`gpt-6.2-astra`，`--effort high`，只读不跑测试）

| 轮次 | 委托书 | 评审结果文件 | 结论 | 发现与闭环 |
|---|---|---|---|---|
| R1 | `dispatch/DRW-0057/T14/review-task-r1.md` | `dispatch/DRW-0057/T14/astra-r1.md` | `fail` | P0=0、P1=3（`close_drawing` 锁内 TOCTOU、C-26/C-27 分裂 root 与未跑 `closure_debt.main`、`render_brief` 未渲染 `rubric_calibrations`）、P2=1（`gate_adjudication.py` 378 > 目标 360）；已全部修复 |
| R2 | `dispatch/DRW-0057/T14/review-task-r2.md` | `dispatch/DRW-0057/T14/astra-r2.md` | `fail` | P0=0、P1=1（`close_drawing` 锁内 `disk_raw is None` 时回退内存块哈希）、P2=0（R1 P1-2/P1-3/P2 全部关闭）；已修复并补 C-27 2c 删正本回归 |
| R3 | `dispatch/DRW-0057/T14/review-task-r3.md` | `dispatch/DRW-0057/T14/astra-r3.md` | **`pass`** | **P0=0、P1=0、P2=0**；全部发现彻底闭环 |
