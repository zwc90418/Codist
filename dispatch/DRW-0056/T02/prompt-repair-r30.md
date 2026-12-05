# DRW-0056/T02 修复 R30：单读快照管线（含 review_store 最小接口）

先读 `dispatch/DRW-0056/T02/blocked-r29.md` 与 `dispatch/M10/investigation-0056-snapshot-pipeline-result.md`。

## 写集（督导已批准扩展）

`review_store.py`（**净增 ≤0**，现 1293，预计净减 80–100）、`review_checks.py` ≤1937、`doc_review.py` ≤500、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。这是 repair，不改任何注册规则语义，只加“已读字节”接口并合并重复校验。

## review_store 最小接口（blocked-r29 §接口）

1. `verify_registered_bytes(root, kind, artifact_id, revision, raw, *, path=None) -> str`：复用唯一注册规则，校验调用方已读 `raw`，不再读制品文件。
2. `read_registered_bytes(root, kind, artifact_id, revision, *, verify_content=False) -> dict`：单次读盘返回 `{label, path, sha256, bytes_len, raw[, content_hash]}`；`verify_content=True` 时对同一缓冲区调 `verify_registered_bytes`。
3. 既有 `read_registered` / `registered_content_hash` 100% 向后兼容；合并 `review_store.py` 现有重复校验（L366–501 与 L733–814），不得放宽任何校验。

## 管线（R29 原要求不变）

- `load_snapshot` 唯一读入口 + `VerifiedSnapshot`（身份/投影类型/raw/解码文本/机器块/区间索引）；展示、归属、切片、摘要、机器事实全部派生。
- `document_receipt_inputs` 用同一批快照定前驱、分三态、冻结计划；`_hops_preserve_item` 接已备节点；执行器接同一结果，不再按路径补材料。
- 已验前驱存在但 `baseline_block is None` → 复用该节点或 `missing`；历史 `inherited` 边按 `exec.delta_policy` 分流，旧收据固定 `current`/`inherited` 两类正例。
- 入口 `ok=False` → 零派题、零传输、零 `ASSIGNED_KEYS`；计划冲突独立于继承数量，只报 `/input/shard_plan`。
- 保留 S4 判据与 `approval-s4.md` 改判表。

## 验收

19 项 + 新增（单读计数、pin 替换、stale 零派、前驱复用、历史两策略、空继承计划冲突）+ 159 回归全绿、`git diff --check` 0；`review_store.py` 行数 ≤1293。写 `report-r30.md`；若仍放不下写 `blocked-r30.md`。不 commit、不改图纸/账本/ARCH/reviews、不自发评审。
