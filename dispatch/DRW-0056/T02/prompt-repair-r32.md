# DRW-0056/T02 修复 R32：拆模块 + 单读会话 + 上游字节受信（R31 收口轮）

先读这四份，再动手：

1. `dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md`（独立调查；本轮就是它的方案 A）
2. `dispatch/M10/T02-decision-a.md`（督导裁定：三处便宜化 + 必做清单）
3. `dispatch/DRW-0056/T02/astra-r31.md`（本轮要关的 9 项）
4. `dispatch/M10/approval-s4.md`（S4 判据与改判表，**语义一条不许改**）

图纸已升 rev2（`drawings/DRW-0056.md`，`drawing_hash=50811bae…`），写集与上限已在机器块里。

## 写集（多一个文件都不行）

| 文件 | 上限 | 现状 |
|---|---|---|
| `src/codist/doc_snapshot.py`（新建） | ≤400 | 0 |
| `src/codist/doc_delta.py`（新建） | ≤400 | 0 |
| `src/codist/doc_review.py` | ≤400 | 495 |
| `src/codist/review_checks.py` | ≤1817 | 1933 |
| `src/codist/review_store.py` | ≤1293 | 1202（净增 ≤0） |
| `src/codist/review_model.py` | ≤616 | 616（净增 ≤0） |
| `tests/test_doc_review_run.py` | — | 5854 |
| `dispatch/DRW-0056/T02/**` | — | 报告与证据 |

不改图纸/账本/ARCH/`reviews/`；不 commit；不自发评审；不碰 `DRW-0058`、`DRW-0059` 的未提交改动。

## 两段纪律（先搬迁，后改语义）

**第一段（纯搬迁）**：把现有 S4 快照与证明逻辑**逐字**搬进 `doc_snapshot.py` / `doc_delta.py`，`doc_review.py` 的窗口残留按下面第 6 条处理；**测试一行不改**，跑
`$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run`
全绿，把命令与输出存成 `dispatch/DRW-0056/T02/evidence-r32-phase-a.txt`。这一步只证明「搬家没改行为」。

**第二段（改语义 + 加测试）**：再做下面 1–9 条。两段都写进 `report-r32.md` 的时间线。

## 结构

- `doc_snapshot.py`：唯一读盘入口 `SnapshotSession`。一次操作、一次读取、一份索引；所有机器事实（`_latest_drawings`、计划、PRD 遗漏/影响面、ARCH 候选、里程碑 `to_state`、上游摘录）都从会话派生。
- `doc_delta.py`：纯内存，不读盘。`_slice_spans` / `_text_info` / `_norm_evidence` / `_hop_objects_status` / 前驱多源对账 / 跨跳证明 / 三态分流（`inherited`、`delta_current`、`delta_missing`）。
- `doc_review.py`：分片规划与题面、传输、判答、冻结计划强校验、`doc-review-exec@1` 组装、入口失败闭集。
- `review_checks.py`：既有门禁 + `document_receipt_inputs` / `verify_document_receipt` 的薄编排（对上面两个模块的调用）。
- 依赖方向：`doc_delta → doc_snapshot → review_store`；`doc_review` **不得**反向导入 `review_checks`；不得新增跨层依赖或环。

## 必须关闭的 9 项

1. **机器事实绕过快照（R31 P1-1）**：`document_receipt_inputs` 构造会话**之前**不得调 `candidate_axes` 读盘；机器事实分支一律走会话。`_latest_drawings` 必须用账本 `drawing.validated` 的 `drawing_hash`/`json_hash` 经 `review_store.verify_registered_bytes` 核验投影，不符即阻断。
2. **上游整件字节未绑定（R31 P1-2）**：`doc-review-exec@1` 增必填 `upstream_materials`（按 `(kind,id,rev,path)` 排序，每项 `{kind,id,rev,path,sha256,bytes_len,content_hash}`），由 `trusted_exec_sha256` 保护。重放与前驱核验强制比对 pin 集合与 `report.input.materials`；磁盘上游被等价转义替换 → `E_REVIEW_RECORD_STALE`。
3. **缺 `.raw` 掩盖身份冲突（R31 P1-3）**：`_verify_prior_node` 顺序固定为 ①形状 ②收据/exec 哈希 ③**在碰 `.raw` 前**核三方身份与摘要（`exec.artifact == receipt.artifact == p_art`，`snapshot.sha256/bytes_len`，显式 `raw` 的哈希与长度）④最后读 `.raw`。只有 `FileNotFoundError`/`KeyError` 记为 `missing_snapshot`；`PermissionError` 等其它 `OSError` 直接阻断、零派发。
4. **同版前驱双源（R31 P1-4）**：`prior_report` 与 `prior_chain[rev]` 同时给出时先归并；摘要/通道/原文/facts 任一冲突 → `E_REVIEW_RECORD_STALE`，一致才共用。
5. **冻结计划不完整（R31 P2-1）**：`shard_plan` 存在时必须同时有 `body_shards`（list）与 `pair_shard`（Mapping），且等于本轮重算值；缺一即 `/input/shard_plan` 报 `E_REVIEW_RECORD_STALE` 且零传输。
6. **`doc_review.py` 回落 ≤400**：迁出/删除无消费者的窗口残留（`shard_char_windows`、`replay_shard_plan`、`build_window_span`）；`plan_content_shards` 随分片校验迁到 `doc_delta.py` 或就地保留但必须让文件回到 400 以内。**不允许压行**。
7. **`review_store.py` 回归（R31 P2-2）**：`sha256` 只对原始字节；仅 ARCH 机器块解析视图把 `\r\n`/`\r` 归一为 `\n`；恢复损坏 PRD JSON 的 `StoreError.detail` 文案；`:738`（`registered_upstream_pins` 里程碑）与 `:988`（`plan_binding`）两处 `read_text` 改走单读字节。
8. **`_SnapStore` 状态（R31 P2-3）**：`rev` 必须 `type is int and rev >= 1`（拒 `True`/`1.9`/`"1"`）；缓存命中但缺 `tinfo` 且新调用给出匹配 `raw_sha256` 时，用同字节补建并升为 `raw_trusted=True`，结果不依赖调用顺序。
9. **失败码闭集（R31 P3）**：`run_document_review` 入口兜底码必须在 `review_schema.CODES` 内，默认 `E_FIELD_MISSING`；未知码不得抛 `ValueError`。

## 两处潜伏缺陷（本轮一起修）

- `read_once` 不得再把 `OSError` 吞成「不存在」：返回三态（字节 / `missing` / `io_error`），`io_error` 立刻转阻断 finding。
- `role="doc"` 的 `milestones`/`prd` 分支不得丢弃内层 `StoreError`/stale findings；存在但身份冲突一律 `E_REVIEW_RECORD_STALE`，不得降级成 `(None, [])`。

## 旧双轨：按督导裁定删除（口径①）

全仓 `reviews/` 470 份 JSON 中 `doc_receipt`/`doc-review-exec` 为 **0**；`93d35d70` 是未受理停机快照。所以：删除 `strict_ex`/`has_exec_pf`/`has_psrc`/`is_s4`/`use_sort`/`legacy_ms` 这些兼容分支，`@1` 内缺必填受信字段一律 `E_REVIEW_RECORD_STALE`。

只许删「**仅**覆盖已删 legacy 路径」的测试（现为 `test_legacy_current_receipt_replays`、`test_legacy_inherited_receipt_replays` 及它们专用的 `_build_legacy_93d35d70_bundle`）；在 `report-r32.md` 列出删除清单与替换用例。**覆盖 S4 正反例的断言一条不许删**。

## 测试

改造/新增（名字必须逐字一致，图纸 T03 会复用）：

1. `test_pin_snapshot_read_once` 升级：同时拦截 `Path.read_bytes`、`Path.read_text`、`Path.open`，覆盖 `prd`（baseline + delta）、`arch`、`drawing`、`milestones` 四类；坏 `json_hash` 的图纸投影必须被拦。
2. `test_exec_binds_upstream_material_raw_sha256`：同 `prd_hash` 换成等价转义字节、只改 `report.input.materials` 而不改 `trusted_exec_sha256` → 必拒且零派发。
3. `test_missing_raw_does_not_mask_exec_conflict_or_io_error`：错版 `exec` + 缺 `.raw` 必 `stale` 零派发；`PermissionError` 必阻断零派发。
4. `test_conflicting_same_rev_prior_bindings_rejected`：`prior_report` 与 `prior_chain[rev]` 绑定冲突必 `stale` 零派发。
5. `test_incomplete_shard_plan_and_fallback_error_code`：删 `pair_shard` 必报 `/input/shard_plan` 零派发；裸 `\r` 换行的 ARCH 可解析；空 findings 的 `ok=False` 不抛 `ValueError`。

现有 27 项（含 4 项 AC-235 门级用例）必须继续全绿。

## 验收（写进 report）

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review
git diff --check
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
```

`arch check` 现在会报既有 `W_ARCH_PLANNED_MATERIALIZED`/`W_ARCH_BUDGET_UNCALIBRATED`（0058 遗留），**只要没有新增 block finding 就算通过**，把退出码与告警原文贴进报告。

行数复量后写进报告表格：`doc_snapshot`、`doc_delta`、`doc_review`、`review_checks`、`review_store`、`review_model`。

## 产物

- `dispatch/DRW-0056/T02/report-r32.md`：改了什么、两段时间线、行数表、门禁输出、删除的 legacy 测试清单、仍存在的风险。
- 若被合同卡住写 `blocked-r32.md`，写清「卡在哪个文件的哪条上限/哪条判据」，不要硬压行凑数。
