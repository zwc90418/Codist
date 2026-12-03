**结论：`fail`。P0 0 项，P1 5 项，P2 1 项。** 两个入口已经共用一个签发点和一个规范 `.raw` 读点，历史重放也已去掉字典 reader 回灌。但仍有签发前可知的矛盾被缺快照掩盖，部分原负例也已失去原来的判别力。

### P0

未发现。

### P1

1. **前驱缺快照能掩盖已经可见的包内矛盾。** 取合法 baseline ARCH 包，只把收据的 `upstream_lines` 清为 `{}`，重新绑定收据，再移除规范 `.raw`。此时已验 PRD 整件的路径已知，足以判定展示清单漏项，但代码先签发并读取 `.raw`，遇缺件直接登记 `missing_snapshot`。展示清单要到后半段才比较。同样，只改报告的 `shard_count` 使它与收据清单长度冲突，也会走到缺件分支。结果是本应阻断的前报被归入可降级的缺件路径，变化项仍可能派发。建议在签发前核对展示材料键集、证据分片数量和汇总摘要，并为“矛盾加缺件”锁定零签发、零读、零派发。 [展示清单检查 `review_checks.py:1503`](F:/codist/src/codist/review_checks.py:1503) · [分片检查 `review_checks.py:1523`](F:/codist/src/codist/review_checks.py:1523) · [缺件返回 `review_checks.py:1607`](F:/codist/src/codist/review_checks.py:1607)

2. **`SealedBytes` 可以保留可变的收据和 exec 字节。** `read_checked_json` 对 reader 返回的 `bytearray` 能正常解码、计算摘要，并原样返回。签发器把同一对象存入 frozen dataclass。若 reader 在随后读取 `.raw` 时复用或修改先前的缓冲区，独立入口会重新解析已经改变的 `bound.receipt`，导致重放消费未经该次签发核验的内容，或直接抛出解析异常。建议在 JSON 首读边界固定为 `bytes`，让摘要、解析和封存都使用同一份不可变副本。 [首读 `doc_review.py:374`](F:/codist/src/codist/doc_review.py:374) · [构造 `doc_receipt_binding.py:291`](F:/codist/src/codist/doc_receipt_binding.py:291) · [再次解析 `review_checks.py:1472`](F:/codist/src/codist/review_checks.py:1472)

3. **pins 比较丢失了原契约的顺序。** 取同时有 PRD、ARCH pin 的合法图纸包，只交换报告 `input.pins` 中两项的位置，保留收据、exec 和宿主摘要。`_index_pins` 将列表转为字典，签发时看不出报告与收据的差异。随后重放用权威列表重建题面，原题面摘要仍能通过。原实现要求 `receipt_pins == pins`，且题面确实按列表顺序序列化。建议保留索引用于查重和整件匹配，同时按权威序列逐项核对报告、收据及显式 `expected_pins`。 [签发比较 `doc_receipt_binding.py:205`](F:/codist/src/codist/doc_receipt_binding.py:205) · [题面序列化 `doc_review.py:73`](F:/codist/src/codist/doc_review.py:73)

4. **跨图材料取证失败可以逸出公开入口。** 独立重放一个带未显式指定版本的跨图依赖的图纸包，若图纸注册表不可解析，`latest_revision` 会抛出 `review_store.StoreError`。`_binding_materials` 的异常列表未覆盖这个类型，调用会在进入签发器前中断，调用方拿不到约定的 `E_REVIEW_RECORD_STALE` 和 finding 路径。建议在取证适配层捕获 `StoreError`，保留对象路径和原因，交给签发器返回拒因。 [跨图选版 `doc_materials.py:381`](F:/codist/src/codist/doc_materials.py:381) · [异常边界 `review_checks.py:1383`](F:/codist/src/codist/review_checks.py:1383)

5. **部分负例可以在目标判据失效时继续通过。** 三组可直接定位：删除报告中 ARCH 材料的用例没有提供整件会话，完整报告也会提前被拒；重复成功退出用例只重绑收据，先命中 exec 与收据不一致；把继承项洗成 current 的两个用例没有传宿主 SHA 和作者，根本到不了分流检查。它们都只断言通用 stale 码。建议先让各自未篡改的对照到达目标分支，再补齐整件、宿主和 exec 绑定，并断言目标 finding 路径。 [材料负例 `test_doc_review_run.py:1439`](F:/codist/tests/test_doc_review_run.py:1439) · [退出负例 `test_doc_review_run.py:2112`](F:/codist/tests/test_doc_review_run.py:2112) · [分流负例 `test_doc_review_run.py:2368`](F:/codist/tests/test_doc_review_run.py:2368)

### P2

1. **签发失败时会生成未经重放证实的覆盖诊断。** 传入缺失的宿主 SHA，并在 `expected_missing` 中列一个 scope 内的任务。入口尚未读取证据分片，就会额外报告“重建收据缺少应审项”。调用方的预期能说明该项应当缺失，却不能证明收到的包实际怎样记录它。建议签发失败时返回具体绑定拒因；需要报告预期缺口时标明来源，把重建 finding 留给实际检查过分片的路径。 [提前生成 finding `review_checks.py:1463`](F:/codist/src/codist/review_checks.py:1463)

### 已核实的合同项

- 两入口都经 `_load_binding → seal_prior_bytes`。生产源码只有一处 `SealedBytes(...)` 构造，规范快照都由 `read_prior_bytes` 读取。生产与消费共用 `snapshot_key`，收据引用错误地址时，即使该地址有相同字节也会在读取前拒绝。前驱成功读取后直接进入后半段重放。 [签发 `doc_receipt_binding.py:287`](F:/codist/src/codist/doc_receipt_binding.py:287) · [读点 `review_checks.py:932`](F:/codist/src/codist/review_checks.py:932) · [历史重放 `review_checks.py:1665`](F:/codist/src/codist/review_checks.py:1665)
- 签发核对宿主 SHA、exec 实际字节与报告引用，逐片比对成功退出、reviewer 证明和实际作者。报告与收据的顶层 `type` 都要等于 exec 的 `artifact.kind`。无上游 PRD 可从候选块确证空 pins；ARCH 需要 PRD pin 和已验整件。显式材料映射参与精确比较。非执行摘录重建另有零签发、零 `.raw` 读取断言。 [宿主与身份 `doc_receipt_binding.py:222`](F:/codist/src/codist/doc_receipt_binding.py:222) · [逐片独立性 `doc_receipt_binding.py:149`](F:/codist/src/codist/doc_receipt_binding.py:149) · [摘录夹具 `test_doc_review_run.py:6488`](F:/codist/tests/test_doc_review_run.py:6488)
- 在签发前提成立时，规范键不存在与 `PermissionError`、坏字节的分流正确。历史路径按版本取注册块、归档或确认事件，多代继承仍核对来源报告、收据、分片和逐跳证据。P1-1 的正向夹具从实际 exec 文件字节取宿主 SHA；结构断言已扩展到生产源码全树、要求恰好一处构造、固定新所有者，并排除 `doc_snapshot` 旧工厂。`/rubric`、`/coverage/lines` 和双入口矩阵的读数、派发数断言均保留。 [历史依据 `review_checks.py:1398`](F:/codist/src/codist/review_checks.py:1398) · [继承核验 `review_checks.py:1654`](F:/codist/src/codist/review_checks.py:1654) · [结构断言 `test_doc_review_run.py:6224`](F:/codist/tests/test_doc_review_run.py:6224) · [宿主夹具 `test_doc_review_run.py:6837`](F:/codist/tests/test_doc_review_run.py:6837)

只读复算的七文件物理行数与 `16-close-budgets.out` 一致：`doc_receipt_binding` 292、`review_checks` 1803、`doc_delta` 369、`doc_snapshot` 370、`doc_review` 399、`doc_facts` 391、`doc_materials` 400，全部在预算内。差分可追到旧工厂、重复预检的删除，以及分片规划和答卷重放职责的移动。指定收口日志记录 **38、66、93 项均 OK**，ARCH 输出两条告警，`15-close-diff-check.out` 为空。本次只读评审未运行测试套件，未修改文件、写 Git 或操作账本。 [文档测试](F:/codist/run/r44/11-close-doc.out) · [M6](F:/codist/run/r44/12-close-m6.out) · [回归](F:/codist/run/r44/13-close-regression.out) · [ARCH](F:/codist/run/r44/14-close-arch.out) · [空白检查](F:/codist/run/r44/15-close-diff-check.out) · [行数预算](F:/codist/run/r44/16-close-budgets.out)