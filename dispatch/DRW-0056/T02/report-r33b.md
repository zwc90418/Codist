# DRW-0056/T02 R33b 报告：rev4 预算裁定后的第二轮

- 图纸：`DRW-0056` rev4（`drawing_hash=309720e6…`），含新增 `src/codist/doc_materials.py`（≤400）
  与 `review_checks` 硬锚 1817 的裁定。
- **状态：仍被合同卡住，已写 `dispatch/DRW-0056/T02/blocked-r33b.md`。** 第一轮报告与过程记录
  保持原样：`report-r33.md`、`blocked-r33.md`。
- 时间：2026-12-03（America/New_York）。

## 0. 结论先行

1. rev4 的拆分方案**可执行且已量化**（见 blocked-r33b §2）：`doc_materials` ≈395、
   `doc_snapshot` ≈339、`doc_delta` 339、`review_checks` ≈1779（≤1817）。
2. 该搬运**尚未执行**：需搬约 600 行，本轮在完成前耗尽执行余量。
3. `tests.test_doc_review_run` 当前 **38 项 13 红（无 error）**；13 项的根因已定位到
   继承祖先节点与第二处 `verified_events()`（见 blocked-r33b §3）。
4. 第一轮已转绿的 3 项新红灯保持绿：`test_snapshot_outcomes_and_binding_order`、
   `test_failed_binding_does_not_escalate_cache`、`test_standalone_replay_checks_exec_materials_before_raw`。

## 1. 行数实测 vs rev4 上限

| 文件 | 上限 | 实测 | 差 |
|---|---:|---:|---:|
| `doc_facts.py` | 400 | **389** | 余 11 |
| `doc_snapshot.py` | 400 | **642** | **超 242** |
| `doc_delta.py` | 400 | **378**（含压缩索引器 112） | 余 22 |
| `doc_materials.py`（新） | 400 | **未创建** | 待写约 400 |
| `doc_review.py` | 400 | **367** | 余 33 |
| `review_checks.py` | 1817 | **1672** | 余 145 |
| `review_store.py` | 1202 | **1148** | 余 54 |
| `review_model.py` | 616 | **613** | 余 3 |
| `milestones.py` | 948 | **874** | 余 74 |

## 2. rev4 切法（按函数实测，供下一轮照做）

- `doc_delta`：移出索引器 112（展开约 274）→ 搬入分片纯工具 73 → **339、0 分号**。
- `doc_materials`：索引器 274 + `VerifiedSnapshot` 13 + `_load_drawing` 55 + 上游摘录 25 +
  跨图 pin 30 + 头 15 ≈ **416**；并掉重复错误分支后 ~395。
- `doc_snapshot`：642 − 196 = 446；再把 `latest_drawings`/`coverage_documents`/
  `verify_milestone_confirmed`（约 107）搬去 `review_checks` → **339**；`review_checks` 1779。
- 依赖：`doc_snapshot → doc_materials`（索引器、`VerifiedSnapshot`、`load_drawing`）；
  `doc_delta` 不 import 快照模块；无环。

## 3. 13 项行为红灯（按 blocked-r33b §3 分组）

| 组 | 数量 | 根因 / 修法 |
|---|---:|---|
| 前驱/继承 | 7 | `_verify_edge` 的 `_ensure_anc` 只查富节点缓存；祖先在 `mid_cache` 里缺 `report/ref/verified/origin_by_pair` → 继承行被判「来源元数据残缺」。修法：归并后为直接前报的祖先构造富节点（复用 `verify_node` + `_remember_node`），`pins_status` 传祖先 `upstream`，恢复 R32 的 `prior_pins_unverifiable` 词表 |
| 操作视图 | 3 | 仍有第二处 `verified_events()`（provisional 夹具 ARCH 完整性读 4 次，目标 2 次）；节点失败结果缓存未完全收口 |
| 结构/预算 | 2 | AST 口径收窄到 `review_store.*`；行数按 §2 搬运后绿 |
| 事实入口 | 1 | ARCH 哈希篡改已阻断，但错误码需从 `E_RUBRIC_FACTS_UNREADABLE` 收敛到 `E_REVIEW_RECORD_STALE` |

## 4. 收尾门禁

- `tests.test_doc_review_run`：**未过**（38 项 13 红）。
- 6 组关联回归 159 项、`git diff --check`：**未执行**（文档测试未全绿）。
- `arch check`：按已知边界预期红（ARCH rev70 未登记），不计入本轮。

## 5. 下一步

1. 按 §2 完成 `doc_materials` 拆分（纯搬运 + 展开），先让两个预算测试转绿。
2. 按 §3 修 7 个继承用例与第二处事件视图；再收敛事实入口错误码。
3. 全绿后跑 159 项关联回归与 `git diff --check`，把 `report-r33b.md` 更新为完成态。

本轮未改账本/ARCH/图纸/`reviews/`，未 commit，未自发评审。
