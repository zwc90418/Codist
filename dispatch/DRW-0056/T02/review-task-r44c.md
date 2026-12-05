# DRW-0056/T02 R44c 只读复评

本班职责是独立复核 R44c 六项变更。对照 astra-r44.md、当前差分、run/r44/21-red-p11.out 至 26-red-p21.out 和收口证据。请只读，不运行测试套件。图纸为 rev5，ARCH 为 rev70。

## 六项变更与目标判据

- **P1-1**。前驱缺少规范快照时，展示清单遗漏、证据分片计数或总摘要冲突曾被降为缺件。签发器现用已验证材料路径及主报告和收据元数据提前拒绝。实现见 src/codist/doc_receipt_binding.py:109、:219、:300。test_prior_metadata_conflicts_outrank_missing_snapshot（tests/test_doc_review_run.py:6513）先重放完整 baseline ARCH 包，再逐项叠加缺快照。目标为 /input/doc_receipt/upstream_lines、/input/doc_receipt/evidence_shards、/input/doc_receipt/shards_sha256，均要求零签发、零 .raw 读、零派发。
- **P1-2**。首读可能把可变缓冲区直接传入凭据。收据和 exec 的解析、摘要与封存现在使用同一份不可变字节。实现见 src/codist/doc_review.py:370、src/codist/doc_receipt_binding.py:306。test_replay_preserves_sealed_json_when_reader_reuses_bytearray（tests/test_doc_review_run.py:6616）在已签发后的 .raw 读取中覆写两个缓冲区。目标是重放成功、无 finding，凭据持有原来的两个 bytes。
- **P1-3**。索引比较曾忽略 pins 顺序，通用报告序列化还会重排文档报告 pins。签发时按权威序列逐项比较报告、收据和显式 pins，带收据的报告序列化保留题面顺序。实现见 src/codist/doc_receipt_binding.py:215、src/codist/review_schema.py:350。test_replay_rejects_pin_order_changes（tests/test_doc_review_run.py:6649）以序列化完整包为通过对照，逐一只换序。三个目标路径均为 /input/pins。
- **P1-4**。未定版跨图依赖查找遇不可解析注册表时，StoreError 曾逸出独立入口。取证适配把原始路径和细节传给签发器，入口稳定返回 E_REVIEW_RECORD_STALE。实现见 src/codist/doc_materials.py:381、src/codist/review_checks.py:1377。test_replay_reports_unreadable_cross_drawing_registry（tests/test_doc_review_run.py:6674）先重放正常包，只损坏注册表后复跑，目标 /registry。
- **P1-5**。三个旧负例分别提前卡在缺上游整件、exec 与收据不匹配、宿主锚缺失。补会话、重新绑定重复退出的 exec、为 current 分流提供真实宿主执行摘要和作者，并断言目标路径。复核 test_scope_is_local_and_missing_one_ac_fails 的 /input/materials（tests/test_doc_review_run.py:1439），test_sharded_receipts_rebuild_coverage_within_size 的 /input/doc_receipt/exits/{追加位置}（tests/test_doc_review_run.py:2115），以及 test_delta_missing_prior_keeps_unchanged_rows_missing 的 /evidence_shards/1 与两种分流诊断（tests/test_doc_review_run.py:2369）。
- **P2-1**。签发拒绝曾把 expected_missing 投影成未经重放证实的覆盖 finding。签发失败现在只返回具体绑定拒因。实现见 src/codist/review_checks.py:1465。test_binding_rejection_does_not_claim_rebuilt_coverage（tests/test_doc_review_run.py:6685）传 scope 内预期缺项并省略宿主 SHA，锁定只读收据和 exec、唯一 finding 为 /input/doc_receipt/exec。S4 原断言与签发拒绝契约的冲突见 blocked-r44c.md。

请核对是否还留有可绕过的第二条路径，以及每个负例是否真的到达目标分支。检查完整包、两入口、非执行摘录和多代继承的既有行为，核对四条结构断言均保留。按 P0、P1、P2 分列发现、触发条件和 file:line，并给出各级计数。

## R44d 裁定补充

- S4 3b 原先要求从执行重放的 stale 响应中查到 T01 的缺覆盖 finding。现在保留 stale、零派发及 T01/T02 覆盖为空，再要求整个 findings 数组恰好有一条 `E_REVIEW_RECORD_STALE`，路径以 `/input/doc_receipt/independence/reviewers` 结尾。对同一个报告及同一批文件另调用 `require_execution=False`，核验分片中 T01 的 `missing` 记录和对应的 `E_FIELD_MISSING`、`/coverage/tasks`、消息中的 `T01`。这样既锁定拒签原因，也把缺项核验建立在实际读取的分片上。
- `review_schema.py` 的授权改动共三行，两行更新 `normalize_report` 的说明，一行让 pins 排序只适用于不带 `input.doc_receipt` 的报告。执行收据把题面顺序作为绑定事实，必须在序列化时保留，否则仅换序的输入差异会被排序抹平。普通报告仍使用同一排序逻辑。
- 请检查两条新断言各自是否到达目标分支，以及显式重建是否锁定零签发、零 `.raw` 读。3c 的原断言依裁定保留。
