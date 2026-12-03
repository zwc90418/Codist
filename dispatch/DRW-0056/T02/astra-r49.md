fail

**P0 0 项，P1 4 项，P2 0 项。F1–F10 成立 8/10，失败的是 F4、F8。R47 #2–#9 原列的 8 组反例全部关闭。** 另有两项独立失败：闭集外字段篡改可同时通过重放和注册判定，R49 单次提交也存在可由 diff 直接确认的压行。

本次仅做只读检查和纯内存调用，未运行测试套件，未修改文件、Git 或账本。PRD 对照包由生产组包函数生成，仅用内存答卷代替外部通道。未篡改时，`verify_document_receipt` 返回 `ok=True`，签发 1 次、读 `.raw` 1 次。下表的 **0/0** 均指缺 `.raw` 时实测零签发、零次尝试读取 `.raw`。

## P1 清单

1. **F4，当前执行重放跳过 `prior_source` 成员资格。** 构造当前 `rev3`、已注册前版仅 `{1}` 的内存操作，在 receipt 和 exec 中一致声明来源 `rev2`，两个摘要均为合法 hex64。当前入口构造的 `HostBinding.prev_revs` 实际为 `()`，`prev_revs and srev not in prev_revs` 因而跳过核验。结果是**签发 1 次、尝试读 `.raw` 1 次**，最终报 `/input/doc_receipt/snapshot`。同一来源交给带 `{1}` 的历史判据会在 `/input/prior/prior_source/artifact_rev` 被拒。应给当前入口传入已核版本集合，存在 `prior_source` 时必须证实成员资格。 [review_checks.py:1440](F:/codist/src/codist/review_checks.py:1440) · [doc_receipt_binding.py:235](F:/codist/src/codist/doc_receipt_binding.py:235)

2. **F8，历史里程碑的 `upstream_lines` 可以与权威摘录不一致。** 对照包中，生产端从 PRD 选出的展示行是 `[11]`。保持上游快照、pins、exec 和宿主摘要不变，只将收据这一项改成 `[1,…,11]`，重绑收据后移除 `.raw`。11 个行号都在文件内且严格递增，但生产规则最多取 10 个命中行，无命中只取前 6 行。历史入口在缺显式原文时令 `derive_lines=False`，签发器只查范围和顺序。实测 `_verify_prior_node` **签发 1 次、尝试读 `.raw` 1 次**，返回 `missing_snapshot` 且 findings 为空。应在签发前用本版受信 scope 和上游快照核对准确行集，无法确证时返回材料拒绝。只加 10 行上限仍会漏掉长度合法的错行。 [doc_materials.py:370](F:/codist/src/codist/doc_materials.py:370) · [review_checks.py:1412](F:/codist/src/codist/review_checks.py:1412) · [doc_receipt_binding.py:260](F:/codist/src/codist/doc_receipt_binding.py:260)

3. **闭集外篡改在读后仍获通过。** 对实际覆盖 4/4、全部来自当前轮的 PRD，分别做三个独立改动：把主报告 `brief` 改成 `covered=0/4`，把收据 `independence.note` 改成作者与评审相同，把 `summary.inherited_count` 改成 1。后两例仅重绑收据，宿主 exec 摘要不变。三个样例均在完整重放后返回 **`ok=True`、findings 为空**。将这些报告交给 `gates(...)[“registration”]` 的实际判定逻辑，三例也均为 **`pass`**。注册判定使用内存制品字节和空债务输入，未执行注册写入。应在读后按已验通道证明和重建证据行复算这些派生字段，并让注册判定消费该核验结果。此项按最终放行结果定级。 [doc_review.py:249](F:/codist/src/codist/doc_review.py:249) · [doc_review.py:261](F:/codist/src/codist/doc_review.py:261) · [review_checks.py:1564](F:/codist/src/codist/review_checks.py:1564) · [review_checks.py:1121](F:/codist/src/codist/review_checks.py:1121)

4. **Q3，R49 单次提交把原先分行的赋值合并以节省物理行。** 对比 `7b326a3f..4c06d3d9` 可直接确认两处：原来分两行的 `digests` 初始化和 `use_exact` 判定，现在与三个计数器一起挤入一行；原来分三行的 `path`、`digest`、`size` 取值，现在合为一行。仅按原有赋值计，这两处共减少 **3 个物理行**。元组赋值在 AST 中只有一个 `Assign`，现有门禁看不出这种合并。应展开独立操作，并通过职责迁移满足预算。 [doc_receipt_binding.py:145](F:/codist/src/codist/doc_receipt_binding.py:145) · [doc_receipt_binding.py:150](F:/codist/src/codist/doc_receipt_binding.py:150) · [test_doc_review_run.py:8269](F:/codist/tests/test_doc_review_run.py:8269)

## Q2 · 上轮 8 组反例

| R47 | 本次复核结果 |
|---|---|
| #2 无版本跨图选版 | **关闭。** 投影仅有 rev2、已验事件另有 rev1、声明 rev1 时，无版本与显式 rev1 都选中 rev1。显式 rev9 返回 `/input/pins`。 |
| #3 `bytearray` 双复制 | **关闭。** 在哈希完成后改写原缓冲区，返回值仍是哈希所用的原字节。 |
| #4 `prior_source` 自引用 | **关闭。** rev3 引自身在 `prior_source/artifact_rev` 签发前被拒。P1-1 触发于当前入口引用一个更早、但未注册的版本。 |
| #5 单片摘要／行区间 | **关闭。** 同步篡改两份清单中的整件摘要、或声明 `start_line=7,end_line=1`，两例均为 0/0。 |
| #6 分片序号、长度、计数 | **关闭。** `index=9`、`bytes_len=0`、主报告 `covered_count=99`、收据 summary `covered_count=99` 均为 0/0。 |
| #7 跨版答卷和 `1→true` | **关闭。** rev3 答卷指向 rev2、主报告通道 `shard_index=true`、仅 exec 把 `ok` 改成 `1`、两边同时改成 `1`，四例均为 0/0。 |
| #8 报告与收据矛盾 | **关闭。** `coverage.req_refs=true`、错误 rubric、主报告 `fail` 而收据 `pass`，分别在 `/coverage/req_refs`、`/input/rubric`、`/conclusion` 签发前被拒。 |
| #9 显式历史原文不可解析 | **关闭。** 向历史里程碑材料适配器传入 `b'\xff'`，得到 `/input/prior/artifact` 材料错误，确认事件回退分支未执行；签发器消费该错误时拒绝。 |

历史缺 `.raw` 的继承边界仍成立。本次历史里程碑反例返回 `node=None`，向继承分流传入 `missing_snapshot` 实测得到 `inherited={}`。继承写入还要求状态为 `ok`、节点存在，且只遍历权威 scope。ARCH 对称差以外的未变项未计入缺陷。 [review_checks.py:1607](F:/codist/src/codist/review_checks.py:1607) · [review_checks.py:1703](F:/codist/src/codist/review_checks.py:1703)

## Q3 · 预算计数

六个文件实数依次为 `doc_receipt_binding` 399、`doc_delta` 399、`doc_materials` 398、`doc_snapshot` 393、`review_checks` 1810、`doc_review` 400，均在所列上限内。

| 比较范围 | 改动行计数 |
|---|---|
| R49 单次提交 `7b326a3f..4c06d3d9` | 新侧改动行中，多个 AST 语句同起始行 **0 行**。有 **1 条**文档串随 `coverage_documents` 原样迁移，未发现净删解释性注释或文档串。另有上述 **2 处**可直接对照旧行确认的赋值合并。 |
| 指定全量 `aae864a0..4c06d3d9` | 新侧改动行中，多个 AST 语句同起始行共 **25 行**：`doc_review` 6 行、`review_checks` 19 行、测试 0 行。例如同一行既读取证据分片又提取其制品字段。该计数包含本轮之前已改动的行。 [doc_review.py:394](F:/codist/src/codist/doc_review.py:394) · [review_checks.py:1520](F:/codist/src/codist/review_checks.py:1520) |

## Q1 · F1–F10 打勾表

| 判据 | 结果 | 实现位置、反例与拦截时点 |
|---|---|---|
| F1 | ✓ | 报告覆盖字段误填布尔值、rubric 错版，均在签发前拒绝，0/0。 [doc_receipt_binding.py:378](F:/codist/src/codist/doc_receipt_binding.py:378) · [doc_receipt_binding.py:396](F:/codist/src/codist/doc_receipt_binding.py:396) |
| F2 | ✓ | 宿主摘要与引用冲突、收据长度错、exec schema 错、空作者通道，均在首读 JSON 或签发检查中拒绝，未读 `.raw`。 [review_checks.py:1285](F:/codist/src/codist/review_checks.py:1285) · [doc_receipt_binding.py:316](F:/codist/src/codist/doc_receipt_binding.py:316) |
| F3 | ✓ | 收据制品版本、stage、结论、独立声明分别冲突，均为 0/0。显式不可解析原文在历史适配层产生拒绝。 [doc_receipt_binding.py:337](F:/codist/src/codist/doc_receipt_binding.py:337) · [doc_receipt_binding.py:380](F:/codist/src/codist/doc_receipt_binding.py:380) · [review_checks.py:1360](F:/codist/src/codist/review_checks.py:1360) |
| F4 | ✗ | 协议错、两端 `1/true`、自引用、历史非成员和坏 hex 均被拦。当前入口引用未注册 rev2 却签发并尝试读 `.raw`，**1/1**。 [doc_receipt_binding.py:235](F:/codist/src/codist/doc_receipt_binding.py:235) · [doc_receipt_binding.py:361](F:/codist/src/codist/doc_receipt_binding.py:361) |
| F5 | ✓ | 答卷跨版目录、facts JSON 声明长度 1，均为 0/0。收据、exec、证据分片与快照分别按本件 identity 构造精确路径。 [doc_receipt_binding.py:153](F:/codist/src/codist/doc_receipt_binding.py:153) · [doc_receipt_binding.py:218](F:/codist/src/codist/doc_receipt_binding.py:218) · [doc_receipt_binding.py:348](F:/codist/src/codist/doc_receipt_binding.py:348) · [doc_receipt_binding.py:392](F:/codist/src/codist/doc_receipt_binding.py:392) |
| F6 | ✓ | 起始字节跳过 0、倒置行区间、单片整件错 SHA，均由共用检查在签发前拒绝，0/0。 [doc_delta.py:364](F:/codist/src/codist/doc_delta.py:364) |
| F7 | ✓ | 重复成功退出、双端 `ok=1`、`attempt_count` 偏大、末片通道索引布尔化、作者与评审同通道，均在签发前拒绝。 [doc_receipt_binding.py:184](F:/codist/src/codist/doc_receipt_binding.py:184) · [doc_receipt_binding.py:220](F:/codist/src/codist/doc_receipt_binding.py:220) · [doc_receipt_binding.py:376](F:/codist/src/codist/doc_receipt_binding.py:376) |
| F8 | ✗ | 跨图并集选版正确，材料 SHA 错、额外展示路径均为 0/0。历史里程碑把权威 `[11]` 改成 `[1,…,11]` 却得到 **1/1**。 [doc_receipt_binding.py:117](F:/codist/src/codist/doc_receipt_binding.py:117) · [doc_receipt_binding.py:299](F:/codist/src/codist/doc_receipt_binding.py:299) · [review_checks.py:1412](F:/codist/src/codist/review_checks.py:1412) |
| F9 | ✓ | 按 R48 的清单与数值自洽口径，非法分片序号、零长度、summary 与分片求和不符、主报告覆盖数不符均为 0/0。`inherited_count` 与**实际证据行**不符仍能读后放行，已计入 P1-3。 [doc_receipt_binding.py:141](F:/codist/src/codist/doc_receipt_binding.py:141) · [doc_receipt_binding.py:162](F:/codist/src/codist/doc_receipt_binding.py:162) |
| F10 | ✓ | 在 `.raw` 读取边界单次冻结。`FileNotFoundError`、`KeyError` 返回 `missing`；`PermissionError`、`RuntimeError`、错误字节返回 `error`；哈希后的缓冲区改写未改变返回值。 [review_checks.py:869](F:/codist/src/codist/review_checks.py:869) |

**合计：F 项 8 成立、2 失败；上轮原例 8/8 关闭；P0 / P1 / P2 = 0 / 4 / 0。**