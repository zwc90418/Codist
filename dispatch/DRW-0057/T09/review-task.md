# DRW-0057 rev5 / T09 独立代码评审请求（只读，禁止运行测试套件）

> **硬约束**：本评审只读，**禁止运行任何 unittest / pytest / 测试套件或写命令**。直接读取下面列出的源码与测试文件进行逐项审查，按 P0 / P1 / P2 / P3 给出结论（`verdict: pass` 或 `fail`）。

## 1. 任务与契约范围

- 图纸：`drawings/DRW-0057.md`（rev5）T09 段（C-20…C-25、C-33…C-35、D-40…D-50、W-06、W-09）
- PRD：`prd/PRD-0001.md` 的 **REQ-185** 与 **AC-211 c1–c6**
- 禁止触碰：`review.waived` 到期必填语义、`finding.adjudicated` v1 解释、真实账本、图纸、ARCH、`reviews/`、`docs/`、写集外文件。

## 2. 本轮改动文件清单与行数（全在写集与棘轮上限内）

| 文件 | 改动前 | 改动后 | 上限 | 关键变更位置 |
|---|---:|---:|---:|---|
| `src/codist/ledger_shapes.py` | 580 | 619 | 620 | `EVIDENCE_WAIVED`、`WAIVER_CONCLUSIONS`/`WAIVER_STAGES`/`WAIVER_OBJECT_KINDS`、`SHAPES["evidence.waived"]`、`GRANT_SCOPE_FIELDS["evidence_waiver@1"]` 可选 `stage`、`_evidence_waived_violations`、`partition_violations` 显式拒绝 `expires_at` |
| `src/codist/ledger_core.py` | 1104 | 1163 | 1170 | `EVENT_TYPES` / `_CAPABILITIES`（仅 `supervisor`）、`validate_payload` 对 `evidence.waived` 统一出 `E_LEDGER_SCHEMA`、`_validate_payload_deep` 拒 `NON_WAIVABLE_CODES`、`verify_chain` 角色校验、`NON_WAIVABLE_CODES`、`WAIVER_HARD_CHECKS`（8 类硬清单）、`waiver_artifact_ref`、`verify_evidence_waiver` 单权威验真 |
| `src/codist/closure_model.py` | 899 | 922 | 930 | `summary_entries` 白名单扩充豁免字段（不吞原 finding）、`finding_hash`、`_is_verified_entry`、`three_column_report`（verified / waived / ratchet_exceptions 三栏分立） |
| `src/codist/closure.py` | 1469 | 1499 | 1500 | `_r1_exceptions`、`_apply_waivers`（仅在 `l1_green` 为真且签名/授权/哈希均未漂移时解除纪律缺口、保留原 finding）、`_collect`/`_public`/`_print_text` 输出三栏并联动 `evidence_digest` |
| `src/codist/drawing.py` | 1648 | 1671 | 1680 | `record_evidence_waiver`（锁内复核）、`_verify_drawing_waiver`、`close_drawing` 与 `check_file(register=True)` 锁内复核绑定哈希/授权/绿门 |
| `src/codist/closure_debt.py` | 389 | 398 | 400 | 新增 `waive_decision()` 单一入口消费核验过的 `evidence.waived`；`_disposition` 的 `waived` 分支改调它；保留 `review.waived` 占位拒绝提示不变 |
| `tests/test_m10_waiver.py` | 新建 | — | 无上限 | `Waiver` 类 6 个方法逐字对应 C-20…C-25（c1–c6），断言具体拒绝码与零副作用 |
| `tests/test_event_payload_shapes.py` | — | — | 仅增量 | `GOOD["evidence.waived"]`、`:378` 并列 `E_LEDGER_SCHEMA`、新增 `expires_at`/缺绑定/`affects_project` 反例 |
| `tests/test_ledger_core_closure.py` | — | — | 仅增量 | 增量差集追加 `"evidence.waived"`，`LEGACY_EVENT_TYPES` 未动 |
| `tests/test_arch_schema_versions.py` | — | — | 仅增量 | 计数 `46 → 47` + `assertIn("evidence.waived", EVENT_TYPES)` |
| `tests/test_m10_debt.py` | — | — | 仅增量 | 未登记反例改 `evidence.unknown_waiver`（`E_SEGMENT_TAMPERED`）+ 新增已登记畸形反例（`E_LEDGER_SCHEMA`） |

## 3. 请重点审查（三遍评审）

1. **Pass 1（契约与正确性 — AC-211 c1–c6 + D-44）**：
   - c1：性质评审授权（`stage="nature_review"`）能否绕过或冒充独立豁免授权（`stage="waiver"`）？顺序颠倒、缺独立 `review.received`、同主体自审、未带 `stage` 的 grant 是否一律拒绝且零副作用？
   - c2：`affects_project` 以及 8 类硬清单是否逐一不可豁免？是否有代码路径可绕过？
   - c3：即使 `discipline_only`，当前树绿门红时 `drawing.close_drawing`、`drawing.record_evidence_waiver`、`closure.check`/`closure.confirm` 是否均拒绝？
   - c4：制品哈希、finding_hash、评审摘要、宿主复跑摘要、授权撤销/过期在锁内复核是否有 TOCTOU 或绕过漏洞？
   - c5：`closure` 报告三栏分立是否彻底（豁免不计 verified、保留原 finding、与 R1 限期例外分离），`evidence_digest` 是否稳定且随豁免决定变化？
   - c6：`evidence.waived` 角色闭集、拒 `expires_at`/多余键、`review.waived` 到期必填语义未被破坏？
2. **Pass 2（回归与测试质量）**：
   - 四个契约测试是否最小同步、未改历史基线、未弱化既有断言？
   - `tests/test_m10_waiver.py` 是否 100% 隔离（不碰真账本/真图纸）、断言具体错误码和零副作用、能杀死对应变异？
3. **Pass 3（架构纪律 R1–R22）**：
   - R1 棘轮行数、R2 层级依赖、R3/R4 单一权威、R6 错误分类（尤其 `LedgerError` 允许的码集）、R18 锁内复核、R22 确定性（无墙钟读）。

请输出清晰的 findings（若有 P0/P1/P2/P3，请点名精确文件路径、行号与修复建议）和最终 `verdict`。
