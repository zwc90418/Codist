# DRW-0056/T02 R32 报告：拆模块 + 单读会话 + 上游字节受信

- 图纸：`DRW-0056` rev2（`drawing_hash=50811bae…`），本轮按 `dispatch/M10/T02-decision-a.md` 方案 A 施工。
- verdict：**代码与测试全部完成；`arch check` 因 ARCH 未登记新模块被合同前置卡住**，详见 `blocked-r32.md`。
- 时间：2026-12-03（America/New_York）。

## 0. 结论先行

1. `doc_snapshot.py`（400 行）与 `doc_delta.py`（392 行）已新建；`doc_review.py` 495→364；`review_checks.py` 1933→1549；`review_store.py` 1202→1219（锚 1293）；`review_model.py` 616→607。全部在硬顶内，未压行。
2. 单读会话、宿主 `exec.upstream_materials` 整件字节绑定、`.raw` 前三方身份对账、同版前驱双源归并、冻结计划完整性、入口失败码闭集、两处潜伏缺陷，均已落地并有测试。
3. `tests.test_doc_review_run` **29 项全绿**（27 项中 2 项 legacy 按裁定删除，新增 4 项）；6 组关联回归 **159 项全绿**；`git diff --check` 退出 0。
4. 唯一未过门：`codist.arch check arch/ARCH-0001.md --root .` 退出 2，新增 `E_ARCH_LAYER_IMPORT_INPUT` 指向 `doc_snapshot` / `doc_delta` “模块未在 ARCH 归层”。该写集不允许改 `arch/**`、`ledger/**`，且 `arch check` 只认 ARCH 已登记模块（`src/codist/arch_layers.py:381-385`），provisional 事件不能覆盖此判据。需要督导先把两个模块登记进 ARCH（见 `blocked-r32.md` 的可执行下一步），代码无需再改。

## 1. 两段时间线

### 第一段：纯搬迁（先证明搬家没改行为）

- 新建 `doc_snapshot.py`：`VerifiedSnapshot`、`SnapshotSession`（原 `_SnapStore`）、`load_snapshot`、注册绑定/上游摘录/里程碑确认、`shard_text` / `assign_pending_buckets` / `shard_line_maps`、`_slice_spans` / `_text_info`。
- 新建 `doc_delta.py`：`build_window_span`、`_validated_inherited`、`_doc_scope_pins` / `_item_digests` / `_verified_pin_map`、前驱节点验证与 S4 逐跳证明、`_pins_status` / `_verify_prior_identity`。
- `doc_review.py` 删除 `shard_char_windows` / `replay_shard_plan` / `build_window_span` 与 `_validated_inherited`；`review_checks.py` 删除上述被迁出代码。
- **测试文件一行未改**，`$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run` 得 **27/27 OK**。证据：`dispatch/DRW-0056/T02/evidence-r32-phase-a.txt`。

### 第二段：改语义 + 加测试

按下方 9 项 + 2 处潜伏缺陷 + 口径① 删 legacy 完成；测试改造/新增见 §5。

## 2. 关闭项对照

| 要求 | 落地 | 证据 |
|---|---|---|
| 1 机器事实绕过快照 | `document_receipt_inputs` 先建 `SnapshotSession` 并 `remember(raw)`，`candidate_axes` 接收已验 `content_hash`/`plan_milestones`，不再二次读盘；PRD 遗漏/影响面、ARCH 候选、里程碑 `to_state`、上游摘录全部走会话；`_latest_drawings` 在会话路径经 `review_store.verify_registered_bytes` 强校账本 `drawing_hash/json_hash`，只改排版也拦 | `test_pin_snapshot_read_once`（含四类 + 坏 `json_hash` 投影） |
| 2 上游整件字节未绑定 | `doc-review-exec@1` 新增必填 `upstream_materials`（按 `(kind,id,rev,path)` 排序，含 `sha256/bytes_len/content_hash`）；重放校验 pin 集合、`report.input.materials` 精确映射与磁盘快照受信字节；等价转义换字节 → stale | `test_exec_binds_upstream_material_raw_sha256` |
| 3 缺 `.raw` 掩盖冲突 | 顺序改为 ①形状 ②收据/exec 哈希 ③`.raw` 前核 `exec.artifact == receipt.artifact == p_art`、snapshot 摘要/长度、显式 raw 哈希 ④最后读 `.raw`；仅 `FileNotFoundError/KeyError` 记 missing，其它 `OSError` 阻断 | `test_missing_raw_does_not_mask_exec_conflict_or_io_error` |
| 4 同版前驱双源 | `prior_report` 与 `prior_chain[rev]` 先经 `_same_rev_prior_conflict` 归并；报告 canonical、`trusted_exec_sha256`、作者通道、双方显式 raw/facts 任一冲突 → stale 零派发 | `test_conflicting_same_rev_prior_bindings_rejected` |
| 5 冻结计划不完整 | `_plan_matches` 强制存在 `body_shards`（list）与 `pair_shard`（Mapping）并与本轮重算完全一致；只要提交了计划，不一致即 `/input/shard_plan` stale 零传输 | `test_incomplete_shard_plan_and_fallback_error_code` |
| 6 `doc_review` 回落 | 窗口残留全部迁出/删除；`plan_content_shards` 就地保留；495→**364** | 行数表 §3 |
| 7 `review_store` 回归 | `sha256` 只对原始字节；仅 ARCH 解析视图把 `\r\n`/`\r` 归一为 `\n`（`_verify_content_bytes` 与 `registered_upstream_pins` 两处）；恢复损坏 PRD JSON 的 `detail` 文案；`:738`/`:988` 的 `read_text` 改单读字节 | `test_incomplete_shard_plan_and_fallback_error_code`（裸 CR ARCH）+ 回归 159 |
| 8 `_SnapStore` 状态 | `load_snapshot` 入口 `_is_int(rev) and rev >= 1`（拒 `True/1.9/"1"`）；缓存命中缺 `tinfo` 且新调用 `raw_sha256` 匹配时用同字节补建并升 `raw_trusted=True` | `test_pin_snapshot_read_once` 的 3b |
| 9 失败码闭集 | 入口兜底码不在 `review_schema.CODES` 时回退 `E_FIELD_MISSING`，未知码不抛 `ValueError` | `test_incomplete_shard_plan_and_fallback_error_code` |
| 潜伏 A：`read_once` 吞 `OSError` | 返回 `('ok', raw, '') / ('missing', None, '') / ('io_error', None, detail)`；I/O 故障在 plan、已注册快照、图纸投影/归档处立即转阻断 finding | 同上（plan PermissionError） |
| 潜伏 B：`role="doc"` 吞 stale | milestones 分支 `StoreError`/坏 JSON → stale；prd 分支传播内层 findings（真缺件才记 missing） | 回归 159 + `test_scope_is_local_and_missing_one_ac_fails` |
| 口径① 删 legacy | 删除 `strict_ex` / `has_exec_pf` / `has_psrc` / `is_s4` / `use_sort` / `legacy_ms`；`@1` 内缺必填受信字段一律 `E_REVIEW_RECORD_STALE` | 全仓 grep 0；测试 §5 |

## 3. 行数复量

| 文件 | 上限 | 实测 | 结论 |
|---|---:|---:|---|
| `src/codist/doc_snapshot.py`（新） | ≤400 | **400** | 达标 |
| `src/codist/doc_delta.py`（新） | ≤400 | **392** | 达标 |
| `src/codist/doc_review.py` | ≤400 | **364** | 达标（495→364） |
| `src/codist/review_checks.py` | ≤1817 | **1549** | 达标（1933→1549） |
| `src/codist/review_store.py` | ≤1293（净增 ≤0） | **1219** | 达标（1202→1219，仍远低于锚） |
| `src/codist/review_model.py` | ≤616（净增 ≤0） | **607** | 达标（616→607） |

## 4. 门禁输出

- 文档执行：`$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v`
  → `Ran 29 tests ... OK`（全量输出 `evidence-r32-tests.txt`）。
- 关联回归：`tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`
  → `Ran 159 tests ... OK`（`evidence-r32-regression.txt`）。
- `git diff --check` → 退出 **0**；仅 Git 的 CRLF 提示（`evidence-r32-diff-check.txt`）。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`：本机无 `py` 启动器，改用 `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → **退出 2**。新增 block finding：
  - `E_ARCH_LAYER_IMPORT_INPUT doc_snapshot → …：模块未在 ARCH 归层：doc_snapshot`
  - `E_ARCH_LAYER_IMPORT_INPUT doc_delta → …：模块未在 ARCH 归层：doc_delta`
  - `doc_review/review_checks → doc_snapshot/doc_delta` 同类。
  既有 `W_ARCH_PLANNED_MATERIALIZED`（0058 遗留）与 `W_ARCH_BUDGET_UNCALIBRATED` 仍在；无新增环/越层（`doc_delta → doc_snapshot → review_store` 单向）。完整输出 `evidence-r32-arch.txt`。

## 5. 删除的 legacy 测试与替换

按督导口径①只删除“仅覆盖已删 legacy 路径”的用例：

| 删除 | 原职责 | 替换 |
|---|---|---|
| `test_legacy_current_receipt_replays` | `93d35d70` 旧 `current` 包重放 + 下一版继承 | `test_exec_binds_upstream_material_raw_sha256`（真受信上游字节绑定） |
| `test_legacy_inherited_receipt_replays` | `93d35d70` 旧 `inherited` 包重放 | `test_conflicting_same_rev_prior_bindings_rejected` + 现有 S4 继承正例 |
| `_build_legacy_93d35d70_bundle` | 现场改写旧包/重算受信 SHA 的专用 helper | 无（不再需要伪历史包） |

同时把散布在 S4 用例里的“旧包兼容通过”断言**改判**为契约要求的拒绝（未删任何 S4 正反例语义）：

- `test_delta_confirmed_milestone_round_trip`：R11 旧里程碑包、旧 facts 包 → `E_REVIEW_RECORD_STALE`；
- `test_delta_prior_replay_requires_historical_facts`：无 `prompt_format` 的 R13/R7/P7/ARCH 冻结旧包 → `E_REVIEW_RECORD_STALE`；
- `test_delta_object_equivalence_is_budget_independent`：R27 旧 `delta_policy` 缺失包 → `E_REVIEW_RECORD_STALE`。

保留并继续覆盖：等价转义、代理对、数组重数、宽引文、`alpha"},` 跨对象逗号、任务 pin `2.0`、无 `schema` 旧投影、上游 REQ→AC/术语展开、预算无关继承、AC-234/c1–c4、AC-235/c1–c4。

## 6. 偏差、风险与说明

1. **结构偏差（受 400 行硬顶约束）**：`_slice_spans`/`_text_info` 放在 `doc_snapshot`（`load_snapshot` 建 `tinfo` 需要，避免 `doc_snapshot → doc_delta` 反向环）；`_latest_drawings` / PRD 影响面 / ARCH 候选 / 里程碑事实仍留在 `review_checks`，但全部接收同一个 `SnapshotSession`，不再有独立读盘。若强行把这些函数搬进 `doc_snapshot`，需要突破 400 行或新增第三个文件，均违反本轮写集。
2. `replay_shard_plan` / `shard_char_windows` 从 `doc_review` 迁到 `review_checks`（消费方就在 `verify_document_receipt`）；`build_window_span` 在 `doc_delta`。`doc_review` 已无窗口残留。
3. `review_store` 新增 `registered_content_hash_from_facts`（只查账本/注册投影、不读制品字节），用于 `candidate_axes` 的“已注册版本重评”判定；`review_model` 净减 9 行以容纳可选参数。
4. 新测试用 `Path.open/read_bytes/read_text` 三路拦截；注意 `Path.read_bytes` 内部会走 `Path.open`，测试用 depth 标记避免重复计数。
5. `arch check` 是本轮唯一红门，属**前置治理缺口**而非代码缺陷；未改 ARCH/账本/drawings/reviews，未 commit。

## 7. 下一步（督导）

1. 在 ARCH 新版本中把 `doc_snapshot`、`doc_delta` 登记为 `component: review` / `layer: service` / `status: existing`（并列入 `target_state`），完成 ARCH 注册与图纸 repin。
2. 重跑 `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`；预期只剩 0058 的 `W_ARCH_PLANNED_MATERIALIZED`/`W_ARCH_BUDGET_UNCALIBRATED`。
3. 代码侧无需再改；可直接进入 R32 独立只读复审（`gpt-6.2-astra` high）。
