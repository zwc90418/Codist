verdict: fail

**DRW-0056 rev1 / T02 不能收口。** R3 的原文重放、未知键拒绝、最新注册版基线、坏答卷逐尝试归属和纯 `\r` 行号问题已修复。仍有两类直接影响 `AC-234/c3` 的错误：**真实已确认的里程碑前报不能继承；逐跳可读的祖先证据也不一定证明中间版本有权继承。**

**审查边界**：已核对 `REQ-208`、`AC-234`、T02、`W-04`、R3 原文及对应测试断言。四个实现文件实数分别为 391、613、934、1809 行，均在预算内；`src/codist/review.py` 和 `src/codist/review_transport.py` 相对 `HEAD` 均为零 diff。`src/codist/doc_review.py:10` 的项目内直接依赖符合单向约束。未运行测试、未写文件，也未将并行任务改动列为问题。以下反例是静态路径判断，不是实跑结果。

**P0**
- 未发现。

**P1**
1. **合法里程碑前报必被误拒。** 候选报告的 ID 是 `MILESTONES`（`src/codist/review_model.py:83`）。传真实 rev1 候选前报给 rev2，可通过同 ID 检查，却在 `src/codist/review_checks.py:1628` 被要求 ID 必须为 `PLAN`；改传 `PLAN` 前报，又会在 `src/codist/review_checks.py:1652` 提前失败。此外，`src/codist/review_checks.py:1631` 查询 `event.subject`，而正式确认事件的对象在 `event.object`，既有读取器也读 `object.rev`（`src/codist/review_store.py:644`）。`tests/test_doc_review_run.py:1669` 把前报 ID 改成 `PLAN`，只断言 stale，因此没证明走到了 `plan_digest` 比较。**最小修法：**保留受评候选身份 `MILESTONES`，仅在查确认账本时映射到 `object={kind: milestone, id: PLAN, rev: …}`；用同一份真实候选前报分别证明“已确认且摘要相等可继承”和“仅摘要不等则拒”。
2. **多跳继承验证了祖先，却没验证每一跳的变化。** `src/codist/review_checks.py:1720` 比较的是**祖先**机器块的项摘要与 `src.item_digest`；回调只收到当前版号，没有接收继承方机器块或 pins。反例：rev1 的项为 A 且有真实 `clear`；rev2 已改为 B，却将该行记为继承 rev1；rev3 保持 B。即使 rev1 的报告、收据、分片和原答卷全部真实，rev2→rev1 的 A/B 差异仍无人比较。`src/codist/review_checks.py:1739` 最后只看到 rev3 与 rev2 同为 B。中间跳的相关上游切片改变也有同样问题。**最小修法：**把继承方机器块和已验证 pins 传入逐跳核验，每一跳均要求两端项摘要相等、相关上游切片等价，然后才认可来源。
3. **前报的“通过”可以与原答卷的阻断发现矛盾。** `src/codist/review_checks.py:1455` 重放原答卷时只投影 `items`；`src/codist/review_checks.py:1725` 则只要求收据与报告自报的通过结论一致。反例：前报各项证据齐全，但同次原答卷另含阻断 finding；保留原答卷，删除报告中的阻断并把收据、报告结论改为 `pass`，重新绑定收据后，继承路径不再看见原阻断。生产侧实际会读取这些 findings（`src/codist/doc_review.py:300`）。**最小修法：**在认定前报可继承前，从原答卷重建影响通过与否的 findings、rubric 结果并核对结论；不要把“逐项覆盖重放成功”直接当成“前报通过已证实”。
4. **真实通道和请求摘要仍只是形状正确，未与该次执行绑定。** `src/codist/review_checks.py:1420` 检查通道闭集和 SHA 形状，但 `src/codist/review_checks.py:1447` 的证明比对只有 `provider/model/group_index/read_only`。对合法收据，只把赢家的 `codex` 改为同在闭集的 `agy`，或只把 `request_hash` 换成另一合法 64-hex 并重新绑定收据，原答卷未变，重放仍无拒绝条件。新加的 `prompt_sha256` 也未在重放中核对。**最小修法：**由宿主保留可独立核对的逐尝试执行事实，将实际通道、请求和题面摘要绑定到分片赢家；补“合法值换成另一合法值”的反例，而不仅测未知通道。
5. **上游展示清单仍可从待验收据自身推导，材料也不是精确比较。** `src/codist/review_checks.py:1477` 的 `root` 路径以 `receipt.pins` 为起点，不是以候选的权威 pins 为起点。对逐项引文均来自候选正文的图纸，将收据的 `pins`、`upstream_lines` 清空，重绑收据；即使报告保留原上游材料，`src/codist/review_checks.py:1486` 对空 `exp_mats` 的单向检查也不会拒绝。反过来，传 `upstream_excerpts` 时，`src/codist/review_checks.py:1471` 完全不核 `report.input.materials`，删掉被引用材料的哈希也不影响行证据重放。**最小修法：**两条路径均从候选解析结果或受信输入取得权威 pins、材料摘要和展示行；分别与收据 pins、展示行及报告的完整材料映射作相等比较。

**P2**
1. **坏 JSON 结构仍可抛出异常而不是 stale。** `src/codist/review_checks.py:1420` 直接对 `frozenset` 做成员检查，成功尝试的 `channel: []` 或 `read_only: {}` 会抛 `TypeError`；证明端 `src/codist/review_checks.py:1447` 同样如此。另一个入口是 `src/codist/review_checks.py:1390`：首片 `start_byte: 0.0` 与游标 `0` 相等，却会在 `src/codist/doc_review.py:101` 作切片下标时抛异常。**最小修法：**成员检查前要求字符串，所有分片索引和边界先要求非布尔整数；反例应断言带字段路径的 `E_REVIEW_RECORD_STALE`。
2. **已守住发送上限，但仍会提前放弃可拆分的题面。** `src/codist/doc_review.py:257` 用虚拟大编号题头估算，剩余不足 64 字节就直接失败，并未证明真实题头加最小正文放不下；`src/codist/doc_review.py:262` 又最多试八次，最后一个缩小后的预算未必实际尝试过。键被切在片界时，`src/codist/doc_review.py:90` 还会把找不到完整文本的键全部塞给首片。现有 100 键用例证明了一种布局可行，不证明“仅不可再分时失败”。**最小修法：**按真实封装尺寸拆分超限的那一片，必要时进一步拆局部键桶；以实际达到最小单元仍超限为失败条件。

**P3**
- 未另列。

**R3 契约核对表**

| R3 项 | R4 判定 | 源码核对结果 |
|---|---|---|
| P1-1 原文与答卷全部键 | 通过 | 无 `raw` 即 stale；由权威 scope 扣除已核继承项后重建分桶，再遍历原答卷拒绝越桶、未知及重复键。见 `src/codist/review_checks.py:1512`、`src/codist/review_checks.py:1455`。 |
| P1-2 真实逐片执行绑定 | 部分修复 | 启动前失败不再补造请求哈希；闭集、唯一赢家和四字段比对已有，合法通道互换及请求替换仍不可检出。 |
| P1-3 里程碑与多跳继承 | 未闭合 | 已区分受评原文字节与注册内容摘要，也确实递归读祖先；合法里程碑正例、逐跳等价性、祖先通过结论仍未证实。 |
| P1-4 最新注册版基线 | 通过 | `src/codist/review_checks.py:1761` 单独取并验证最新注册机器块，较早前报不再覆盖 delta 基线；rev2→rev3 回改断言见 `tests/test_doc_review_run.py:1499`。 |
| P1-5 权威上游展示行 | 部分修复 | 生产端读盘失败已形成 finding；重放已能拒绝额外行，但仍未绑定权威 pins 及完整材料映射。 |
| P2-1 坏结构分类失败 | 部分修复 | 已修分片 `artifact=[1]` 和 `coverage.req_refs=5`；新增闭集检查及分片边界仍有未捕异常。 |
| P2-2 局部键与预算 | 部分修复 | 全局键不再进入探测题头，发送前也复核实际大小；仍不能保证可分片输入得到交付。 |
| P2-3 默认与注入逐尝试摘要 | 通过 | 两条路径共用逐尝试题面回调，保留默认回退探针；`tests/test_doc_review_run.py:1114` 和 `tests/test_doc_review_run.py:1128` 均对同一坏载荷断言精确 SHA。 |
| P2-4 纯 `\r` 与跨片行号 | 通过 | 生产和重放按相同的 `splitlines(keepends=True)` 语义定位原始字节；纯 `\r` 跨片往返断言见 `tests/test_doc_review_run.py:1916`。 |

优先补两个能区分真假修复的验收用例：**真实已确认的里程碑 rev1 能被 rev2 继承；三代证据全部可读，但中间一跳改了项或相关上游切片时必须拒绝。** 这两项应在 T02 收口，不应留给 T03 接线兜底。