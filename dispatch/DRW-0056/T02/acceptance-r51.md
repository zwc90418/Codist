# DRW-0056/T02 受理记录（review = astra-r51，pass）

写于 2026-12-03T19:35-05:00。

## 1. 结论

`dispatch/DRW-0056/T02/astra-r51.md` 首行 `pass`，**P0=0 / P1=0 / P2=0**，且给出了四项明确结论：
上轮 2 条 fail-open 关闭、`F1`–`F10` 全 10/10、两种正例均通过（无误杀）、预算净减未见压行。
本任务受理。

## 2. 督导独立复跑（不采信回执）

| 门 | 实测 |
|---|---|
| `tests.test_doc_review_run` | **69 OK**（22.4s） |
| `tests.test_m6_review` | **66 OK**（2.4s） |
| 五组回归（review_channel / review_run_path / milestones / review_model / milestones_confirm） | **93 OK**（1.9s） |
| `codist.arch check arch/ARCH-0001.md --root .` | exit 0（仅 `W_ARCH_PLANNED_MATERIALIZED`（`doc_receipt_binding`）与 `W_ARCH_BUDGET_UNCALIBRATED` 两条预期告警） |
| `codist.drawing check drawings/DRW-0056.md --stage full` | **pass** |
| `git diff --check -- src/codist tests` | exit 0 |

## 3. 八文件行数（硬顶内，且相对 R49 净减）

| 文件 | 行数 | 硬顶 |
|---|---:|---:|
| `doc_receipt_binding.py` | 394 | 400 |
| `review_checks.py` | 1805 | 1817 |
| `doc_delta.py` | 399 | 400 |
| `doc_materials.py` | 398 | 400 |
| `doc_snapshot.py` | 393 | 400 |
| `doc_facts.py` | 396 | 400 |
| `doc_review.py` | 400 | 400 |
| `tests/test_doc_review_run.py` | 8482 | 无硬顶 |

## 4. 交付对照（图纸 rev5 T02）

| 图纸要求 | 落点 |
|---|---|
| 一次读入候选、登记快照身份、按类型/mode 分片送 rubric、从同次执行取回答 | `doc_review.run_document_review` + `doc_snapshot` |
| 候选身份、scope/pins 与注册端共用（ARCH 变化范围、PRD 全量、图纸任务/traces、里程碑并集） | `doc_facts` + `doc_materials`，与 `arch_register._review_scope` 同构 |
| 逐项记 covered/missing/原因，四个顶层数组只投影 covered | `doc_review` + `review_checks._replay_document_receipt` |
| 未知/重复/漏答/伪造位置/任一应审项缺片一律拒 | F1/F7/F9 + 三组负例 |
| delta 只继承与自身快照匹配的前版独立收据 + 保留来源 | 历史多代继承用例（含四代链、里程碑确认） |
| 版本化执行收据逐次记序号/通道/请求哈希/终态/退出码/答卷哈希 | `doc_receipt_binding._answer_manifest`（F7） |
| 主报告仅绑摘要与哈希且 ≤64 KB | `review_schema` + F1 |
| **rev5：签发判定权收归 `doc_receipt_binding` 一处，两入口只适配事实与错误路径** | `seal_prior_bytes` 单一构造点（`doc_receipt_binding.py:393`）+ 单一 `.raw` 读点（`review_checks.py:811`） |

## 5. 遗留与承接

1. `review_schema.py` 的 3 行改动（带 `doc_receipt` 的报告不排序 pins）在 rev5 的 T02 写集之外，记 **A11**，收口前一次性 amend 补登。
2. `doc_receipt_binding` 仍是 ARCH `planned`，需 **ARCH rev71** 转正（否则 `W_ARCH_PLANNED_MATERIALIZED` 阻断收口）。
3. 全量范围里 25 行历史多语句（`doc_review` 6、`review_checks` 19，R44–R49 累积）记 **C3 债**，不阻塞受理。
4. R48 采用的有界判据（F1–F10）写入 `adjudication-r48.md`，后续 T03 与复审沿用。

## 6. 账本

- `task.completed` DRW-0056/T02，commit `f1684a96`
- `task.accepted` DRW-0056/T02，review = `astra:dispatch/DRW-0056/T02/astra-r51.md`
