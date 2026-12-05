fail

评审范围为 `aae864a0..21bca2a0`。实际 HEAD 是 `f8bb8ac9`，已核对工作树的 `src/codist`、`tests` 与指定终点无差异。以下为只读静态评审，48/66/93 引用已有运行记录。

**P0**　无。

**P1**

1. **合法的跨版本 ARCH 前报会被误拒。** 设已注册 rev1、rev3，rev2 未注册。rev1 和 rev3 都引用 `REQ-01`，rev3 新增 `REQ-02`。`document_receipt_inputs` 依据最近的已注册前版 rev1 生成 rev3 的 delta scope；下一代重放 rev3 时，`_history_materials` 和 `_verify_prior_node` 却都固定取 `rev - 1`。读不到 rev2 后，前者关闭权威行比较，后者用空前版重算 scope，把未变的 `REQ-01` 也列为应审项，合法前报会因覆盖缺失或题面摘要不符而失去继承资格。建议从已有 `prev_revs` 统一取小于目标版本的最大值，并让签发和读后重放共用同一前版。 [review_checks.py:1390](F:/codist/src/codist/review_checks.py:1390) · [review_checks.py:1597](F:/codist/src/codist/review_checks.py:1597) · [生产端取前版](F:/codist/src/codist/review_checks.py:1740)

2. **零片证据仍可取得读取凭据。** 对有覆盖项的通过前报，将 `evidence_shards` 清空，把主报告的 `shard_count` 设为 `0`、`shards_sha256` 改为空列表摘要，并重绑收据。签发器的长度、逐项和汇总检查全部通过。若规范 `.raw` 同时缺失，历史入口直接返回 `missing_snapshot`，使这份已知缺少全部证据的前报进入可降级路径。生产端即使没有应审项也会生成一个空分片。建议在签发前要求 `shard_count >= 1`，并给这个组合锁定零签发、零读取、零派发。 [doc_receipt_binding.py:167](F:/codist/src/codist/doc_receipt_binding.py:167) · [doc_review.py:120](F:/codist/src/codist/doc_review.py:120) · [review_checks.py:1582](F:/codist/src/codist/review_checks.py:1582)

3. **非执行重建接受布尔展示行。** 在权威摘录含第 1 行的合法包中，只把收据对应的 `1` 换为 JSON `true` 并重绑收据。`_replay_upstream_lines` 的会话分支和仅摘录分支都用 Python 容器相等比较，`[True] == [1]`，因此这份非法行号表仍能通过重建。仅摘录分支还会对调用方行号执行 `int()`，进一步掩盖类型错误。建议让两条分支复用签发器的纯行号校验，先核非布尔正整数及严格递增，再与权威行逐项比较。 [review_checks.py:1323](F:/codist/src/codist/review_checks.py:1323) · [review_checks.py:1326](F:/codist/src/codist/review_checks.py:1326) · [现有严格校验](F:/codist/src/codist/doc_receipt_binding.py:252)

4. **已有负例会在目标检查失效时继续绿灯。** 例如“正文分片 SHA 错误”只改收据，沿用原 exec 和宿主摘要，因此先命中 `/input/doc_receipt/exec`。即使删除正文分片的实际字节哈希检查，该断言仍通过。“缺中间分片执行”和“成功退出却标失败”也只断言通用 stale 码。建议分别重绑相应 exec 事实和宿主摘要，使目标矛盾成为唯一拒因，并断言具体 finding 路径。 [test_doc_review_run.py:2064](F:/codist/tests/test_doc_review_run.py:2064) · [test_doc_review_run.py:2069](F:/codist/tests/test_doc_review_run.py:2069) · [test_doc_review_run.py:2106](F:/codist/tests/test_doc_review_run.py:2106) · [提前返回处](F:/codist/src/codist/doc_receipt_binding.py:361)

**P2**

1. **显式提供原文的历史里程碑仍重复派生材料。** `_history_materials` 已解析 `prior_artifact_raw`、核对计划投影并取得 scope，随后用确认事件的 pins 替换 `block`，这个分支始终没有设置 `source_sha`。规范 `.raw` 读回相同字节后，`_verify_prior_node` 再解析、核身份、派生 pins，重放又重算摘录。R45 新增的求值次数断言只覆盖图纸，无法发现这条路径。建议分别保留已核原文块和事件 pins，比较一致后复用原文摘要、scope 与摘录，并把带 `prior_artifact_raw` 的里程碑纳入计数用例。 [review_checks.py:1360](F:/codist/src/codist/review_checks.py:1360) · [review_checks.py:1588](F:/codist/src/codist/review_checks.py:1588) · [review_checks.py:1471](F:/codist/src/codist/review_checks.py:1471) · [test_doc_review_run.py:7396](F:/codist/tests/test_doc_review_run.py:7396)

2. **跨图取证仍有丢失 `StoreError` 原因和路径的分支。** 对显式版本跨图依赖，若 `registered_content_hash_for` 因注册事实损坏抛错，处理器把路径固定成 `/input/pins`。非执行重建随后可能只返回 pins 不一致和展示行不一致，丢掉原始对象路径及故障详情。对已选版本取哈希失败的另一分支还会吞掉异常并改试最新版。建议在会话取证边界区分“该版本不存在”和“注册事实不可核”，后者将 `exc.path`、`exc.detail` 原样送入共用拒因。 [doc_receipt_binding.py:150](F:/codist/src/codist/doc_receipt_binding.py:150) · [doc_receipt_binding.py:155](F:/codist/src/codist/doc_receipt_binding.py:155) · [review_checks.py:1319](F:/codist/src/codist/review_checks.py:1319)

3. **R45 新增了一行多语句。** `_replay_upstream_lines` 的新错误分支把条件、追加 finding 和 `return` 放在同一物理行。走该分支时，错误记录和提前返回是两个独立动作。文件总行数确有净减，但此处违反本轮明确的排版约束。建议展开为普通 `if` 块，现有预算足够。 [review_checks.py:1319](F:/codist/src/codist/review_checks.py:1319)

**计数：P0 0 项，P1 4 项，P2 3 项。**