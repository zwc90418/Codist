STATUS: done

# DRW-0056/T02 · R47 修复轮报告（按 astra-r45：4 P1 + 3 P2）

- 基线 HEAD：`5962221e`（紧跟 `f8bb8ac9`，为 `astra-r45.md` 与 R47 修复合同文档提交；工作树原干净，本轮未做任何 Git 操作、未跑评审、未开宿主 Goal）
- 改动文件：`src/codist/doc_receipt_binding.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`
- 未碰目录与红线：`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/**`、`reviews/**`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`、`doc_materials.py`、`doc_facts.py`、`doc_delta.py`、`doc_snapshot.py`、`doc_review.py`；未跑 `arch register`；**没 Git**。

---

## 1. 七项修复逐条对照（4 P1 + 3 P2）

### P1-1 · 跨版本 ARCH 前报被误拒（真 bug）

- **旧行为**：`document_receipt_inputs` 按最近已注册前版（`max(prev_revs)`，如 rev1）生成 rev3（rev2 未注册）的 delta scope（仅 `REQ-02`）；但 `_history_materials`（旧 `:1390`）、`_verify_prior_node`（旧 `:1597`）、`_load_mid_node`（旧 `:1002`）、`_replay_upstream_lines`（旧 `:1317`）、`_check_prior_inputs`（旧 `:1667`）均固定按 `rev - 1` 读取 rev2，读不到后前者关闭权威行比较、后者用空前版重算 scope 把未变 `REQ-01` 当应审项，导致合法 rev3 前报在下一代重放时因覆盖缺失与题面不匹配被误拒。
- **修法**：
  - 在 `src/codist/review_checks.py:986-988` 新增唯一前版取值函数 `_prev_revision(prev_revs, rev)`（从 `prev_revs` 取小于目标版本的最大非布尔正整数）。
  - `_verify_prior_node`（`review_checks.py:1598-1602, 1625, 1646-1648`）只计算一次 `prev_rev = _prev_revision(prev_revs, rev)` 与 `prev_block`，签发前传给 `_history_materials(prev_rev=prev_rev, prev_block=prev_block)`（`review_checks.py:1373, 1425`），读后重放分支（`review_checks.py:1625`）与 delta 直接前驱校验（`review_checks.py:1646-1648`）直接复用同一 `prev_rev` / `prev_block`，不再各自计算或二次取块。
  - `_load_mid_node`（`:1006`）、`_replay_upstream_lines`（`:1325`）、`_check_prior_inputs`（`:1683, :1694`）、`document_receipt_inputs`（`:1767`）统一改调 `_prev_revision`。
- **新增用例**：`test_r47_p11_cross_revision_arch_prior_and_missing_rev1`（`tests/test_doc_review_run.py:7501-7618`）——覆盖 `rev1 / rev3（rev2 未注册）` 下 rev3 仅派发 `REQ-02`、非执行重建与 rev4 重放 rev3（含直传 `raw` / 无 `raw` / 注册正文差异走读后重放分支）全过；外加 rev1 文件缺失对照（rev4 拒前报不继承、rev3 候选未变项落 `delta_missing="prior_evidence_unverifiable"` 不误判变化）。
- **目标 finding 路径**：正例通过（零 finding）；rev1 缺失时 rev4 前报拒因为 `/input/prior`，rev3 候选 `delta_current == []` 且 `delta_missing` 标记 `prior_evidence_unverifiable`。
- **红证据**：`run/r47/10-red-p11.out`（`FAILED (failures=3)`，复现旧代码在 `with_raw` / `no_raw` / `fallback` 均误报 `重建收据缺少应审项 REQ-01` 与题面摘要不匹配）。

### P1-2 · 零片证据仍能取得读取凭据

- **旧行为**：`check_evidence_shards`（旧 `doc_receipt_binding.py:167`）只核 `len(shards) == count`，允许 `evidence_shards=[]` + `shard_count=0` + 空列表 `shards_sha256` 通过签发前校验；若规范 `.raw` 同时缺失，历史入口返回可降级 `missing_snapshot`。
- **修法**：`doc_receipt_binding.check_evidence_shards`（`src/codist/doc_receipt_binding.py:161-164`）新增 `count < 1` 拒绝条件，签发前即返回 `Rejected("/input/doc_receipt/evidence_shards", ...)`（生产端即使无应审项也至少产出 1 片，见 `doc_review.py:120`）。
- **新增用例**：`test_r47_p12_zero_evidence_shards_rejected_before_raw`（`tests/test_doc_review_run.py:7620-7667`），锁零签发（`seals=0`）、零 `.raw` 读（`raw_reads=0`）、零派发（`calls=0`）与 `missing_snapshot=False`。
- **目标 finding 路径**：`["/input/doc_receipt/evidence_shards"]`（码 `E_REVIEW_RECORD_STALE`）。
- **红证据**：`run/r47/11-red-p12.out`（`FAILED (failures=1)`，旧代码未报 `E_REVIEW_RECORD_STALE` 且走入 `missing_snapshot`）。

### P1-3 · 非执行重建接受布尔展示行

- **旧行为**：`_replay_upstream_lines` 的会话分支与仅摘录分支均用 Python 容器相等 `dict(up_decl) != exp_decl` 比较，放过 `[True]`（`True == 1`）与 `[1.0]`（`1.0 == 1`）；仅摘录分支还对调用方行号做 `int()` 强转掩盖类型错误。
- **修法**：
  - 将签发器侧 `_check_upstream_lines` 导出并统一为 `doc_receipt_binding.check_upstream_lines`（`src/codist/doc_receipt_binding.py:248-269`），先逐项校验非布尔正整数（`is_int` + `>= 1`）与严格递增，再与校验过类型的权威行号逐项比较，且在 `_check_materials`（`:306`）复用。
  - `_replay_upstream_lines`（`src/codist/review_checks.py:1338-1344`）两条分支（会话分支与仅摘录分支）及 `_replay_document_receipt`（`:1500-1501`）全部复用 `check_upstream_lines`，删掉 `int()` 强转。
- **新增用例**：`test_r47_p13_non_execution_rejects_bool_str_float_upstream_lines`（`tests/test_doc_review_run.py:7669-7713`），覆盖 `[true]` / `["1"]` / `[1.0]` × `{session, excerpts_only}` 全部 6 种组合。
- **目标 finding 路径**：`[f"/input/doc_receipt/upstream_lines/{mat_path}"]`（码 `E_REVIEW_RECORD_STALE`）。
- **红证据**：`run/r47/12-red-p13.out`（`FAILED (failures=6)`，旧代码 6 组合全部未达目标断言，其中 `bool_true` 与 `float_one` 在双分支直接放行）。

### P1-4 · 三条既有负例在目标检查失效时仍绿灯

- **旧行为**：`test_sharded_receipts_rebuild_coverage_within_size` 中“正文分片 SHA 错误”（旧 `:2064`）、“缺中间分片执行”（旧 `:2069`）、“成功退出却标失败”（旧 `:2106`）只改收据未重绑 exec 与宿主摘要，均提前命中 `/input/doc_receipt/exec`，且只断言通用 `E_REVIEW_RECORD_STALE`。
- **修法**：在 `tests/test_doc_review_run.py:2048-2060` 扩展 `_rebind_execution` 同步 `content_shards` 与 `ref["attempt_count"]`，分别为三条负例（`:2069-2083`、`:2117-2123`）重绑 exec 与宿主摘要，使目标矛盾成为唯一拒因，并保留原有 `E_REVIEW_RECORD_STALE` 断言再追加精确 finding 路径断言。
- **重绑用例**：`test_sharded_receipts_rebuild_coverage_within_size`（`tests/test_doc_review_run.py:1959-2263`）。
- **目标 finding 路径**：
  - 正文分片 SHA 错误：`["/input/doc_receipt/content_shards"]`
  - 缺中间分片执行：`["/input/doc_receipt/answers/2"]`
  - 成功退出却标失败：`["/input/doc_receipt/exits/0"]`
- **红证据**：`run/r47/13-red-p14.out`（`FAILED (failures=1)`，未重绑前直接命中 `['/input/doc_receipt/exec'] != ['/input/doc_receipt/content_shards']`）。

### P2-1 · 带 `prior_artifact_raw` 的历史里程碑重复派生材料

- **旧行为**：`_history_materials`（旧 `review_checks.py:1359-1370`）解析 `prior_artifact_raw` 得到 `hist_scope` 后，立即用确认事件 pins 覆盖 `block` 且始终不设 `source_sha`；`_verify_prior_node`（`:1616`）与 `_replay_document_receipt`（`:1493`）因此再次解析原文、重算 scope 与摘录。
- **修法**：`_history_materials`（`src/codist/review_checks.py:1376-1398`）分别保留已核原文块 `raw_block`（同步校验里程碑身份、`MILESTONES_SCHEMA`、`_check_milestones_shape` 与 `milestone_confirmation`）和确认事件 `event_block`，核对 `milestone_upstream_pins(raw_block) == milestone_upstream_pins(event_block)` 一致后保留 `block = raw_block` 并设置 `source_sha = sha256_hex(raw)`；下游 `_verify_prior_node:1616` 与 `_replay_document_receipt:1493` 直接复用摘要、scope 与摘录。
- **扩展用例**：`test_r45_single_material_derivation_and_explicit_prior_status`（`tests/test_doc_review_run.py:7418-7459`），纳入带 `prior_artifact_raw` 的历史里程碑并锁定 `{"rm": 1, "sp": 2, "ue": 2, "nu": 0, "seal": 1, "rp": 1, "vpi": 0}`。
- **目标 finding 路径**：正例通过（零 finding）；若原文 pins 与确认事件不一致，签发前拒因 `/input/prior/pins`。
- **红证据**：`run/r47/14-red-p21.out`（`FAILED (failures=1)`，旧代码实测 `rm=2, sp=3, ue=3, vpi=1`）。

### P2-2 · 跨图取证丢失 `StoreError` 原因与路径

- **旧行为**：`resolve_cross_drawing_pins`（旧 `doc_receipt_binding.py:150, 155-156`）对已声明版本取哈希失败直接 `except StoreError: pass` 吞错并降级改试最新版；对显式版本取哈希抛 `StoreError` 固定写成 `E_FIELD_MISSING` + `"/input/pins"`；`_replay_upstream_lines`（旧 `review_checks.py:1319`）仅在 `ev.error_path != "/input/pins"` 时提前返回，进一步丢掉原始故障详情。
- **修法**：
  - `doc_receipt_binding.resolve_cross_drawing_pins`（`src/codist/doc_receipt_binding.py:125-153`）先经会话 `registered_revisions`（及显式版本未入投影时的 `ledger_hash_from_events`）区分“该版本不存在”（`E_FIELD_MISSING` + `/input/pins` 或无版本声明回退最新版）与“注册事实不可核”（统一单处 `except review_store.StoreError as exc:`，原样输出 `E_REVIEW_RECORD_STALE`、`exc.path`、`exc.detail`，不再吞错降级）。
  - `_replay_upstream_lines`（`src/codist/review_checks.py:1331-1333`）去掉 `ev.error_path != "/input/pins"` 过滤，只要 `ev.pins is None and ev.error` 即原样送出 `ev.error_path` 与 `ev.error` 并返回。
- **新增用例**：`test_r47_p22_cross_drawing_store_error_preserves_path_and_detail`（`tests/test_doc_review_run.py:7715-7801`）——覆盖显式版本跨图依赖遇损坏 `drawings/REGISTRY.json`（执行与非执行双模式同报 `/registry` + `REGISTRY.json`）及无版本已声明 rev1 遇注册表/账本哈希矛盾（不降级 rev2，直接报 `E_REVIEW_RECORD_STALE` + `注册事实矛盾`，且非执行重建完整保留 `/input/pins` 与 `注册事实矛盾`）。
- **目标 finding 路径**：损坏注册表为 `["/registry"]`；注册表与账本哈希矛盾为 `["/input/pins"]`（均保留 `exc.detail`）。
- **红证据**：`run/r47/15-red-p22.out`（`FAILED (failures=3)`，旧代码显式依赖丢失 `/registry` 且已声明版本矛盾时吞错回退到 `rev: 2`）。

### P2-3 · `_replay_upstream_lines` 一行多语句

- **旧行为**：`review_checks.py` 旧 `:1319` 把条件、`_stale(...)` 与 `return` 写在同一物理行。
- **修法**：展开为普通三行 `if` 块（`src/codist/review_checks.py:1331-1333`）。
- **新增用例**：`test_r47_p23_no_single_line_multi_statement_in_replay_upstream_lines`（`tests/test_doc_review_run.py:7803-7815`），AST 校验 `_replay_upstream_lines` 内无同行多语句。
- **目标 finding 路径**：AST 约束断言（`multi_line_stmts == []`）。
- **红证据**：`run/r47/16-red-p23.out`（`FAILED (failures=1)`，旧代码命中 `[(1319, [1319, 1319])]`）。

---

## 2. P1-1 前版取值唯一出口证据

全仓 `src/codist/review_checks.py` 现仅保留一处前版取值实现：`_prev_revision(prev_revs, rev)`（`src/codist/review_checks.py:986-988`），已清零全部 `rev - 1` / `revision - 1` / `base_rev - 1` / `max(prev_revs)` 重复计算：

| 调用方 | 位置 | 用途 |
|---|---|---|
| `_load_mid_node` | `src/codist/review_checks.py:1006` | 中间跳 ARCH 节点取直接前版 |
| `_replay_upstream_lines` | `src/codist/review_checks.py:1325` | 非执行重建会话分支取 ARCH 前版 |
| `_verify_prior_node` | `src/codist/review_checks.py:1598` | 一次算得 `prev_rev` 与 `prev_block`（`:1601`），共用给签发前 `_history_materials`（`:1602`）、读后重放 `_scope_and_pins`（`:1625`）与 delta 直接前驱 `_load_mid_node`（`:1646-1647`） |
| `_check_prior_inputs` | `src/codist/review_checks.py:1683, :1694` | 候选基线版本 `base_rev` 与基线 ARCH 的前版 `base_prev` |
| `document_receipt_inputs` | `src/codist/review_checks.py:1767` | 生产端取最近已注册前版 `base_rev` |

---

## 3. 八文件行数预算（C-6，`run/r47/06-budgets.out`）

| 文件 | 变更前 | 变更后 | Δ | 硬顶 | 状态 |
|---|---:|---:|---:|---:|---|
| `src/codist/doc_receipt_binding.py` | 392 | **395** | +3 | 400 | OK（余 5） |
| `src/codist/review_checks.py` | 1784 | **1811** | +27 | 1817 | OK（余 6） |
| `src/codist/doc_materials.py` | 391 | **391** | 0 | 400 | OK（余 9） |
| `src/codist/doc_review.py` | 400 | **400** | 0 | 400 | OK（Δ0） |
| `src/codist/doc_delta.py` | 369 | **369** | 0 | 400 | OK（Δ0） |
| `src/codist/doc_snapshot.py` | 370 | **370** | 0 | 400 | OK（Δ0） |
| `src/codist/doc_facts.py` | 396 | **396** | 0 | 400 | OK（Δ0） |
| `tests/test_doc_review_run.py` | 7450 | **7819** | +369 | — | OK（+5 新用例 + P1-4/P2-1 扩充） |

---

## 4. 验收证据清单与 C-1…C-6 尾部输出

### 绿证据（C-1…C-6）与红证据（10…16）索引

| 编号 | 阶段 | 命令 / 说明 | 退出码 | 证据文件 | sha256 |
|---|---|---|---:|---|---|
| C-1 | green | `python -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r47/01-doc.out` | `f1b0503d517be9759ae5eb8b443b57857875faa183f160777e454a680208295a` |
| C-2 | green | `python -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r47/02-m6.out` | `6575fef2bf511dd41850de75be6f03d0e4eda671301172d92f7fa581f0aeb7e5` |
| C-3 | green | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r47/03-regression.out` | `4ce36a0dc713398eb9aa8a77347fae7a55092a844cf7243a49c0528648ac5286` |
| C-4 | green | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r47/04-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r47/05-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| C-6 | green | 八文件行数统计 | 0 | `run/r47/06-budgets.out` | `16a184b3af530df191d7afe610e8d66bfe2240bfc76f5060d549d5cc7de177bf` |
| R-P1-1 | red | `test_r47_p11_cross_revision_arch_prior_and_missing_rev1` | 1 | `run/r47/10-red-p11.out` | `9a1402ac37756e1a1c5ce4b30372e3776e63c1adf4b0358d0874b17ea950324d` |
| R-P1-2 | red | `test_r47_p12_zero_evidence_shards_rejected_before_raw` | 1 | `run/r47/11-red-p12.out` | `80007f3249356e49abe8eb9ec3ba120b31c095f6eaaad348c060d59475224e3d` |
| R-P1-3 | red | `test_r47_p13_non_execution_rejects_bool_str_float_upstream_lines` | 1 | `run/r47/12-red-p13.out` | `50c2cf301cfcd39e2b4ef7286fc28cbe6ac024e5462dfc774eef70312ed0451d` |
| R-P1-4 | red | `test_sharded_receipts_rebuild_coverage_within_size` | 1 | `run/r47/13-red-p14.out` | `be287c0fffda321427f65092aed4fa362e15c1c3dbf9de1af7ec25685e5d3e59` |
| R-P2-1 | red | `test_r45_single_material_derivation_and_explicit_prior_status` | 1 | `run/r47/14-red-p21.out` | `f2a8ae9e3fb28894ccf782547b4d53868ef2dc3d52fb3b7e09c77171527a0740` |
| R-P2-2 | red | `test_r47_p22_cross_drawing_store_error_preserves_path_and_detail` | 1 | `run/r47/15-red-p22.out` | `7b068e3002bc83dafe630ce94b08c21a5b0ebc9a5d7ff6df697c521e37087ae0` |
| R-P2-3 | red | `test_r47_p23_no_single_line_multi_statement_in_replay_upstream_lines` | 1 | `run/r47/16-red-p23.out` | `17c884d12452e45480eb684c66232a8cc7a56dbe2f3ef97d653c802e09ccf777` |

（额外复跑 `tests.test_slice_digest`：`Ran 11 tests in 1.657s OK`。）

### C-1…C-6 尾部输出摘录

- **C-1（`run/r47/01-doc.out`）**：
  ```text
  Ran 53 tests in 21.425s

  OK
  ```
- **C-2（`run/r47/02-m6.out`）**：
  ```text
  Ran 66 tests in 2.447s

  OK
  ```
- **C-3（`run/r47/03-regression.out`）**：
  ```text
  Ran 93 tests in 1.867s

  OK
  ```
- **C-4（`run/r47/04-arch.out`）**：
  ```text
  arch.line_limit: 400
  W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/doc_receipt_binding.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）
    fix: 已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口
  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
  ```
- **C-5（`run/r47/05-diff-check.out`）**：空输出（exit 0）。
- **C-6（`run/r47/06-budgets.out`）**：
  ```text
  src/codist/doc_receipt_binding.py: 395
  src/codist/review_checks.py: 1811
  src/codist/doc_materials.py: 391
  src/codist/doc_review.py: 400
  src/codist/doc_delta.py: 369
  src/codist/doc_snapshot.py: 370
  src/codist/doc_facts.py: 396
  tests/test_doc_review_run.py: 7819
  ```
