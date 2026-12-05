# DRW-0057 rev6 / T10 独立代码复审请求（只读，禁止运行测试套件）

> **硬约束**：本评审只读，**禁止运行任何 unittest / pytest / 测试套件或写命令**。请直接读取下面列出的 9 个写集文件与 `dispatch/DRW-0057/T09/astra-r1.md`，逐条核验 r1 的 **6 条 P1 + 4 条 P2** 是否已彻底闭环，并按 P0 / P1 / P2 / P3 给出明确结论（`verdict: pass` 或 `fail`）。

## 1. 任务与契约范围

- 图纸：`drawings/DRW-0057.md`（rev6）T10 段（C-36…C-39、D-51…D-59、EP-10、W-10 `evidence_waiver#decide`）
- PRD：`prd/PRD-0001.md` 的 **REQ-185** 与 **AC-211 c1–c6**
- 上轮阻断评审：`dispatch/DRW-0057/T09/astra-r1.md`（P0=0 / P1=6 / P2=4）
- 禁止触碰：真实账本、图纸、ARCH、`reviews/`、`docs/`、`review.waived` 到期必填语义、`finding.adjudicated` v1 解释、写集外文件。

## 2. 本轮写集与实测行数（全部在 `codist.arch headroom` 与 T10 额度内，`arch check` exit 0）

| 文件 | T09 后 | 本轮后 | `arch headroom` 上限 | 剩余 | 关键变更 |
|---|---:|---:|---:|---:|---|
| `src/codist/evidence_waiver.py` | 新建 | **379** | 400 | 21 | `domain` 层单一验真权威：`decide`、`payload_violations`、`grant_scope_violations`、`latest_registrations`、`rerun_spec`、`build_rerun_receipt`、`derive_debt_binding`、`apply_milestone_waivers`（纯函数、无 I/O、无墙钟） |
| `src/codist/ledger_store.py` | 407 | **414** | 545（D-52 ≤ +8） | 131 | `Ledger.append` 锁内新增 `_approve_waiver`（`:62-69,246,267`），加载 `predecessors` 与评审原件并调 `evidence_waiver.decide` 复核两步授权、独立评审前件与封套 `object` |
| `src/codist/ledger_core.py` | 1163 | **1102** | 1170（D-40/D-53 相对 1104 ≤ +4） | 68 | 迁出全部验真函数，相对 1104 基线净变 **-2**，仅留 `EVENT_TYPES`/`_CAPABILITIES`/`validate_payload` 委托/`verify_chain` 角色校验 |
| `src/codist/ledger_shapes.py` | 619 | **597** | 620（T10 660） | 23 | 常量与深形状检验委托 `evidence_waiver`；`evidence_waiver@1` 增加 `review_id`/`review_digest`/`rerun_digest` 可选键，并在 `stage=="waiver"` 时强制三者必填、`stage=="nature_review"` 禁止预填 |
| `src/codist/closure.py` | 1499 | **1495** | 1500（T10 1560） | 5 | 新增 `read_repo_file`/`run_waiver_rerun`/`_input_snapshot`；委托 `evidence_waiver.apply_milestone_waivers`；三栏同源进 JSON/文本/`digest`（保留 `prior_digest` 与 `legacy_digest` 回放）；`confirm` 锁内重核账本头与输入快照，变化则重判 |
| `src/codist/drawing.py` | 1671 | **1676** | 1680（T10 1720） | 4 | `_waiver_run`/`host_rerun_receipt`/`record_evidence_waiver`/`_verify_drawing_waiver` 改由宿主在锁内实跑当前树并强读磁盘图纸与评审原件，移除调用方可伪造的 `rerun`/`review_doc` 参数；`check_file(register=True)` 与 `close_drawing` 均必填 `expected_finding_hash` 并按提交时刻 `check_at` 验授权 |
| `src/codist/closure_debt.py` | 398 | **425** | 430 | 5 | `waive_decision` 调 `evidence_waiver.derive_debt_binding` 从原债 `row`/`table` 强制派生完整制品与 `finding_code`；强读磁盘评审原件；图纸在盘时实跑当前树 `run_waiver_rerun`；按提交时刻 `check_at` 交同一 `evidence_waiver.decide` |
| `src/codist/closure_model.py` | 922 | **923** | 930（T10 950） | 7 | `evidence_entries`/`summary_entries` 保留 `isolation_violation` 及 R1 例外栏字段（`table`/`subject`/`due`）；`_is_verified_entry` 复用 `command_passed`；新增 `r1_exceptions`/`format_three_columns` 供文本/JSON/digest 同源消费 |
| `tests/test_m10_waiver.py` | 762 | **1163** | 无上限 | — | 保留全部 6 条 AC-211 方法名，补齐五类真实反例及 6 P1 + 4 P2 变异杀手 |

## 3. 对 r1 全部 6 条 P1 + 4 条 P2 的逐条回应

1. **P1-1 写边界（`ledger_store.py:62-69,246,267`、`evidence_waiver.py:164-243`）**：
   - `Ledger.append` 在 `with self.locked()` 内为 `evidence.waived` 加载 `verified_events()`、读取 `review.received` 指向的磁盘评审原件字节，并调 `evidence_waiver.decide(..., envelope_object=event["object"], review_raw=raw)` 复核两步授权、独立评审前件与封套 `object`。
   - 杀手用例：`Waiver.test_waiver_has_no_expiry`（无前件直接 `Ledger.append` 报 `E_LEDGER_SCHEMA` 零字节写；封套 `object` 不符报 `E_LEDGER_SCHEMA` 零字节写；建齐真实前件后正例落账通过 `verify`/`payload_report`）。
2. **P1-2 授权绑定（`ledger_shapes.py:397-400,457-458`、`evidence_waiver.py:72-86,184-224`）**：
   - 第二步 `grant.recorded`（`stage=="waiver"`）在形状层与 `decide` 双重强制绑定 `review_id`/`review_digest`/`rerun_digest`；`decision_by` 强制等于 `decider_from_grant(wgrant)`（即第二步授权的 `authorization` 全串，不再做 `"operator"` 前缀检查）；`_counts_p0_p1` 要求显式整型 `p0==0` 且 `p1==0`（缺失即拒）；`parse_review_original` 强制读取并校验评审原件字节哈希与 `conclusion=="discipline_only"`（不可省略 `review_doc`）。
   - 杀手用例：`Waiver.test_waiver_requires_nature_review`（缺绑定 grant 形状拒、绑定错 `review_id`/`rerun_digest` 拒、伪造 `"operator"` 前缀或他串 `decision_by` 拒、评审原件删除拒）与 `Waiver.test_affects_project_cannot_be_waived`（`counts={}`、`counts={"p0":0}`、`counts={"p0":1,"p1":0}` 均拒）。
3. **P1-3 图纸锁（`drawing.py:408,1146-1175,1255`、`closure.py:1042-1060`、`evidence_waiver.py:245-327`）**：
   - `record_evidence_waiver`、`check_file(register=True)`、`close_drawing` 均不再接受调用方传入的 `rerun`/`review_doc` 字典；锁内通过 `_waiver_run` 读磁盘图纸正本与评审原件、由宿主实跑当前树命令与 PRD AC 并生成 `codist/waiver-rerun@1` 收据（含 `tree_snapshot_sha256` 与 8 项硬清单），且注册/关图强制要求显式 `expected_finding_hash`。
   - 杀手用例：`Waiver.test_green_gate_still_required`（真实绿门失败时连 `record_evidence_waiver` 自身即报 `E_FIELD_OUT_OF_RANGE`；先绿后红的旧绿收据在关图与 `closure.confirm` 均被拒）与 `Waiver.test_waiver_bound_to_finding_hash`（真实修改 `prd/PRD-0001.md` / `tests/test_demo.py` / 图纸文件后重用旧参数在关图与 `check_file(register=True)` 均被拒）。
4. **P1-4 跨版本与 R1 禁区（`evidence_waiver.py:19-30,111-125,180-187,346-379`）**：
   - `latest_registrations` 仅保留每个 `(kind, id)` 的最新 `revision`（同版本多哈希冲突则标 `_CONFLICT`）；`require_registered=True` 对未注册或历史版本一律 fail-closed；`apply_milestone_waivers` 按**当前制品完整身份 + 当前 finding + 已核验证据（实时 `run_waiver_rerun` + 磁盘评审原件）**匹配；`WAIVABLE_DISCIPLINE_CODES` 显式闭集仅允许纪律缺口，R1 限期债码（`E_ARCH_RATCHET`/`E_ARCH_RATCHET_GROWTH`/`E_ARCH_LAYER_IMPORT_OVERDUE`/`E_ARCH_CLOCK_READ` 等）列入 `NON_WAIVABLE_CODES` 禁止永久豁免。
   - 杀手用例：`Waiver.test_affects_project_cannot_be_waived`（逐一拒 10 个底层/R1 硬码）与 `Waiver.test_waiver_bound_to_finding_hash`（未注册 fail-closed）与 `Waiver.test_report_has_three_columns`（`DRW-0091` 升 rev2 后旧 rev1 豁免在 `closure.check` 失效）。
5. **P1-5 竞态与提交时刻授权有效期（`closure.py:1395-1425`、`evidence_waiver.py:177,225-231`、`drawing.py:408,1255`、`closure_debt.py:243-273,365`）**：
   - `closure.confirm` 锁内重读 `verified_events()` 的 `(seq, hash)` 头与 `_input_snapshot(root, locked_events)`，任一变化即跳回重收重判（有界重试 2 次，持续变化则退 2 零写入）；`evidence_waiver.decide` 强制以提交/核验时刻 `check_at`（同时核 `ev["at"]`）校验授权有效期，不给 `evidence.waived` 新增 `expires_at`。
   - 杀手用例：`Waiver.test_waiver_bound_to_finding_hash` §7（拦截 `Ledger.locked` 在收集后、加锁前撤销授权，`confirm` 重判退 2、零 `milestone.closed`）与 §3（授权过期后 `close_drawing` 与 `closure_debt.waive_decision` 按 `check_at` 均拒）。
6. **P1-6 债务码（`closure_debt.py:243-273`、`evidence_waiver.py:329-344`）**：
   - `closure_debt.waive_decision` 调 `evidence_waiver.derive_debt_binding(table, row, events)` 从原债 `row`/`table` 强制派生完整 `{kind,id,rev,hash}` 与 `finding_code` 后交给 `evidence_waiver.decide`；缺码、码属禁区、制品字段残缺一律拒。
   - 杀手用例：`Waiver.test_affects_project_cannot_be_waived` §4（6 组反例覆盖禁区 `row.code`、禁区 `table="ratchet"`、缺 `code`、残缺 `artifact`、缺 `artifact`）。
7. **P2-1 报告与摘要同源（`closure.py:1107-1126,1217`、`closure_model.py:883-923`）**：
   - `columns`（verified / waived / ratchet_exceptions）同一数据源驱动 JSON、`format_three_columns` 文本报告（打印原 finding、`review_id`、`decision_by`、`auth_seq` 及 R1 例外明细）与 `evidence_digest`（含 R1 例外栏），同时在 `_matches` 保留 `prior_digest` 与 `legacy_digest` 回放口径。
   - 杀手用例：`Waiver.test_report_has_three_columns`（验证文本报告含明细、改 R1 例外 `owner`/`due` 必改 `digest`）。
8. **P2-2 `verified` 判据复用（`closure_model.py:791-792,828-829,886,896-901`）**：
   - `evidence_entries`/`summary_entries` 保留 `isolation_violation`，`_is_verified_entry` 直接复用 `command_passed` 并显式拒 `isolation_violation`。
   - 杀手用例：`Waiver.test_report_has_three_columns` 末尾（`expect_exit=2, actual_exit=2, isolation_violation=True` 入 gap 且 `counts["verified"] == 0`）。
9. **P2-3 五类真实反例与审计留痕区分（`tests/test_m10_waiver.py`）**：
   - 五类反例全部落地：真实文件变化后重用旧参数（`prd/PRD-0001.md`、`tests/test_demo.py`、`drawings/DRW-0093.md`）、注册入口（`drawing.check_file(register=True)` 含正反例）、旧绿收据（`marker.txt`/`m_marker.txt` 先绿后红）、评审原件消失（`record_evidence_waiver`/`close_drawing`/`check_file`/`closure_debt`）、提交竞态（`closure.confirm` 收集后撤销授权）；c6 明确区分“零 `evidence.waived` 业务写入”与“保留 4 条 `capability.denied` 审计留痕”。
10. **P2-4 预算合规**：`ledger_core.py` **1102 行**（相对 1104 净变 **-2**，满足 D-40/D-53 的 ≤ +4）；其余 7 个源码文件全部在 `arch headroom` 与 T10 双上限内。

请严格复核并给出清晰的 findings 与最终 `verdict`。
