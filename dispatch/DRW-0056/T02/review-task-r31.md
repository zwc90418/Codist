# DRW-0056 / T02 复审（R31：单读快照管线后）

只读评审（`gpt-6.2-astra`，high）。复核 R30 是否真正落实单一受信快照管线并关闭 R28 的入口旁路。

## 写集与行数

`review_checks.py` 1933/1937、`doc_review.py` 495/500、`review_store.py` 1202/≤1293（净减）、`tests/test_doc_review_run.py`（23 项）。督导侧：23/23、159/159、diff check 0。

## R30 声称

1. `review_store` 新增 `verify_registered_bytes` / `read_registered_bytes`，复用唯一注册规则，旧接口 100% 兼容，合并重复校验且不放宽。
2. `review_checks` 新增 `VerifiedSnapshot` + `_SnapStore` + `load_snapshot` 唯一读入口；展示/归属/切片/摘要/pin/机器事实全部派生；同身份冲突 `stale`。
3. `document_receipt_inputs` 先验前驱再定 `baseline_block`/三态；缺归档复用已验前驱或 `missing`；无 raw SHA 的历史归档不索引。
4. `_hops_preserve_item` 拆预备/核验；历史 `current`/`inherited` 均先验 `trusted_exec_sha256` 再按 `exec.delta_policy`；`.raw` 单读并分 `missing_snapshot`/`stale`。
5. `doc_review` 入口 `ok=False` 零派题/零传输/零 `ASSIGNED_KEYS`；计划冲突独立于继承数量，只报 `/input/shard_plan`。

## 重点追问

1. 单读不变量：一次操作内是否还有第二次读盘（含 `read_registered`/`registered_content_hash` 内部、pin 展开、上游摘录、`_replay_upstream_lines`）？`_SnapStore` 缓存键是否会被同身份不同绑定串用？
2. `review_store` 合并是否真的等价：是否有校验被删、被短路或错误信息变了；旧接口调用方是否仍拿到原语义。
3. 前驱复用：复用已验节点需要哪些绑定（原文 SHA/执行 SHA）；缺绑定时是否稳定 `missing`，不会误 `current`。
4. 历史策略：旧包无 `exec.delta_policy` 时的默认分支；旧 `inherited` 边是否仍可能被 S4 误判 `stale`；固定旧收据正例是否真走重放而非手改。
5. 入口门：`ok=False` 时 `ASSIGNED_KEYS`/传输/`_execute_shards` 是否都为零；计划冲突且继承集合为空时是否仍零派。
6. S4 判据与改判表是否仍一致；`alpha"},`、上游 AC、任务 pin `2.0`、旧投影四条是否保持关闭。

## 输出

`verdict: pass`/`fail`；P0–P3 列问题（行号、反例、最小修法）；给 R28 九项逐条对照。
