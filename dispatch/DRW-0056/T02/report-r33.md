# DRW-0056/T02 R33 报告：按模块图重切（doc_facts）+ 不变量红灯

- 图纸：`DRW-0056` rev3（`drawing_hash=1472479f…`），判定 `rewrite-module-map`。
- **状态：未完成，按合同转 `blocked-r33.md`。** 结构重切已落代码，但 `tests.test_doc_review_run`
  当前 38 项中 13 项失败，且 `doc_snapshot`/`review_checks` 超出硬顶。详见
  `dispatch/DRW-0056/T02/blocked-r33.md`。
- 时间：2026-12-03（America/New_York）。

## 0. 结论先行

1. 第 1 步的**红灯先落**已完成并留存：`evidence-r33-red.txt`（9 项在 R32 代码上全红）。
2. 第 2 步的模块图**主体已落地**：新建 `doc_facts`（389 行、0 分号）；`doc_snapshot` 成为唯一
   物理读点与操作会话；`doc_delta` 去掉 `Path`/会话/账本（仅保留压缩索引器）；`review_checks`
   收揽归并与节点验证编排；`milestones`/`review_model`/`review_store` 按预算收敛。
3. 第 3 步 11 项里，**P1-2（摘录提前返回）、P1-9（三态）、P2-7（绑定升级顺序）、P2-13（store 去重）、
   P2-14（依赖方向）、P3-6（坏 JSON 诊断）** 已落；P1-1/P1-4/P1-10/P2-5/P2-12 只有部分落，
   行为未收口（见 §4）。
4. 未执行验收命令中的关联回归与 `git diff --check`：文档测试未全绿前没有意义。

## 1. 红灯清单（第 1 步的证据）

`dispatch/DRW-0056/T02/evidence-r33-red.txt`（施工前，R32 代码）：

- `test_document_fact_boundaries`：`doc_facts` 不存在；R32 在 `review_checks.py:489/557/1533`
  一类位置仍有直接读盘与 `exists()`。
- `test_operation_reads_with_provisional_history`：ratchet 计数收到 **16** 次
  `_registered_arch_snapshot`（= 8 次 `verified_events()`），目标 2 次。
- `test_axes_and_registry_share_operation_view`：`verified_events()` **8** 次，目标 1 次。
- `test_verified_machine_facts_on_all_entries`：删组件 `req_refs` 后影响面仍可用（未核注册内容哈希）。
- `test_merged_prior_outcomes_are_cached`：链侧独有矛盾 raw 被跳过。
- `test_snapshot_outcomes_and_binding_order` / `test_failed_binding_does_not_escalate_cache`：
  R32 无 `open_operation`，且「正确 SHA + 错误 path」会把缓存升成 `raw_trusted=True`。
- `test_document_module_budgets_and_diagnostics`：`doc_facts` 缺失、`review_store=1219 > 1202`、
  新模块有 69 个语句分号。
- `test_standalone_replay_checks_exec_materials_before_raw`：缺 `upstream_materials` 时仍读了 `.raw`。

当前代码下已转绿：`test_snapshot_outcomes_and_binding_order`、`test_failed_binding_does_not_escalate_cache`、
`test_standalone_replay_checks_exec_materials_before_raw`（`.raw` 零读）。

## 2. 结构前后行数（`splitlines()` 实测）

| 文件 | R32 前 | R33 后 | 上限 | 结论 |
|---|---:|---:|---:|---|
| `doc_facts.py`（新建） | 0 | **389** | 400 | 达标，0 分号 |
| `doc_snapshot.py` | 400 | **642** | 400 | **超 242**，0 分号 |
| `doc_delta.py` | 392 | **378** | 400 | 行数达标；索引器 25 分号 |
| `doc_review.py` | 364 | **367** | 400 | 达标 |
| `review_checks.py` | 1549 | **1672** | 1460 | **超 212** |
| `review_store.py` | 1219 | **1148** | 1202 | 达标 |
| `review_model.py` | 607 | **613** | 616 | 达标 |
| `milestones.py` | 934 | **874** | 948 | 达标（目标 860–900） |
| `tests/test_doc_review_run.py` | 6029 | 约 6550 | — | 新增 9 项红灯 |

预算冲突的算术与可执行下一步见 `blocked-r33.md` §1A（拆 `doc_materials` 或重标定硬顶；
不接受继续压行）。

## 3. 三步顺序的执行情况

1. **先落红灯**：已完成；9 项新增 + 2 项 R34 风险断言在 R32 代码上全红并留存输出。
2. **按模块图重切**：已完成主体（见 §2 与 §5 的 file 级证据），但两个模块超顶。
3. **十一条修复**：见 §4；P1-1/P1-4/P1-10/P2-5/P2-12 未收口，因此本轮不宣称完成。

## 4. 十一项逐条状态（file:line + 对应测试）

| 项 | 状态 | 证据 / 缺口 |
|---|---|---|
| P1-1 事实只消费已验视图 | **部分** | `doc_facts` 全模块无 I/O（`doc_facts.py:1-389`）；`_latest_drawings`/`arch_candidates` 走 `operation`（`review_checks.py`「R33：机器事实适配入口」段）。缺口：`test_verified_machine_facts_on_all_entries` 的计划首读/错误码断言未收敛 |
| P1-2 删除摘录提前返回、逐件核整件 | **完成** | `_replay_upstream_lines` 先走会话分支（`review_checks.py:1270+`），`_check_exec_upstream_materials(require_bytes=…)` 不再用 `if up_snaps` 控制；`test_exec_binds_upstream_material_raw_sha256` 绿 |
| P1-4 归并放输入归一化层 | **部分** | `merge_prior_chain` 是 `prior_chain` 唯一入口、`_remember_node` 唯一写者（`test_document_fact_boundaries` 的 AST 断言）；缺口：同版双源/链侧独有字段的 3 个用例仍红 |
| P1-9 三态穷尽 | **完成** | `ReadResult(ok/missing/io_error)`、直接读、目录/权限→`io_error`（`doc_snapshot.py` `read_once`）；`test_snapshot_outcomes_and_binding_order` 绿 |
| P1-10 一次操作一份视图 | **部分** | `SnapshotSession.events()/registry()/plan()` 有缓存；缺口：仍有 2 次 `verified_events()`（4 次 ARCH 读），目标 2 次 |
| P2-5 冻结计划严格解码 | **未做** | `doc_review._plan_matches` 仍是相等比较，未加整数类型/范围预检 |
| P2-7 首读与命中同一升级路径 | **完成** | `SnapshotSession._admit`（先核全部 binding 再升级）；R34① 用例绿 |
| P2-12 错版 exec 夹具 | **未做** | 现有夹具未改成「合法 baseline + 只换另一版真实 exec」 |
| P2-13 store 去重 + 正常排版 | **部分** | `review_store` 1148（≤1202）、`registry_document` 一次解析；缺口：索引器仍未展开 |
| P2-14 切断 milestones 依赖 + SCC | **完成** | `doc_facts/doc_delta/doc_snapshot/review_checks` 不再 import `milestones`；AST SCC 断言已写（`test_document_fact_boundaries`） |
| P3-6 坏 JSON 诊断 | **完成** | `_verify_content_bytes` 用换行归一视图，`test_document_module_budgets_and_diagnostics` 的 `line 2 column 1` 断言（该测试仍因行数红） |

## 5. 账本读次归因

- 评审材料：目标每路径 1 次。provisional 夹具下当前 ARCH 总读 **4** 次 = 仍有 **2 次
  `verified_events()`**（每次 2 条 `arch.module.provisional` 各读一次）。
- 归因：这 4 次全部来自 `ratchet_inputs.provisional_arch_inputs`，不是 T02 代码直接读；但
  「一次操作一份事件视图」未做到，所以 `test_operation_reads_with_provisional_history` 仍红。
- 目标口径不变：材料 1 次；账本完整性读次单列（双 provisional 即 2 次），并断言全部来自
  `verified_events`。不得改 `ratchet_inputs`，也不得从计数器里删 ARCH。

## 6. 剩余风险

1. **预算**：两个模块超顶；若督导选择重标定，需要把 R33 的真实行数登记为新的 ratchet 基线，
   否则 R34 会重复同一冲突。
2. **行为**：7 个前驱/继承用例仍红，说明「归并 → 单次核验 → 缓存」的编排在继承行来源元数据、
   hop 状态词表与双源冲突三处尚未与 R32 语义对齐；在这些用例绿之前，不得把 `verify_document_receipt`
   当成可依赖的继承门。
3. **测试口径**：`test_document_fact_boundaries` 把 `operation.registered_revisions` 误判为读盘 helper，
   需要把规则收窄到 `review_store.*`；这属于测试口径，不是生产缺陷，但会挡住转绿。
4. **未跑**：关联回归 159 项、`git diff --check`、`arch check`（后者按已知边界预期红）。

## 7. 给督导的下一步

1. 按 `blocked-r33.md` §1A 裁定模块图（新增 `doc_materials` 或重标定硬顶）。
2. 指派 R34 继续修 §4 中 P1-1/P1-4/P1-10/P2-5/P2-12 与 §6 的 7 个继承用例；测试口径修正随行。
3. 本轮未 commit、未改图纸/账本/ARCH/`reviews/`，未碰 `DRW-0058`/`DRW-0059` 的未提交改动。
