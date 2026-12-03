# DRW-0056/T02 R37 独立调查裁定

按当前首红断言，#1–#6 是实现缺陷，其中 #3、#4、#6 可共用一处祖先链初始化修复；#7 同时有结构断言误判和材料核验缺口，#8 的计划拒读断言应改码，同方法内另有一个会假绿的夹具。

## 逐项表

行号取当前工作树。测试行号均指 [test_doc_review_run.py](../../../tests/test_doc_review_run.py)。表内按第一个失败断言裁定，同方法后续已能定位的验收问题列在条目下。

| # | 测试与首红行 | 判定 | 验收不变量 |
| --- | --- | --- | --- |
| 1 | `test_conflicting_same_rev_prior_bindings_rejected` · 5980 | 实现缺陷 | 同版两份声明只有在完整报告及宿主绑定一致时才可共用一次验证。 |
| 2 | `test_delta_confirmed_milestone_round_trip` · 2632 | 实现缺陷 | 已删里程碑名下仍在候选 PRD 的 REQ 必须重新归属，否则进入阻断缺口。 |
| 3 | `test_delta_coverage_needs_prior_evidence` · 1683 | 实现缺陷 | 重放直接前报的第一刻就能取到已归并的祖先声明，只有来源逐项核验成功才能继承。 |
| 4 | `test_delta_equivalent_repin_with_valid_task_traces` · 4281 | 实现缺陷 | 合法同步换钉后，逐跳可证等价的 T01 可沿原引文继承，消费对象原文字节有变化的末跳须实审。 |
| 5 | `test_delta_middle_hop_changed_slice_only` · 4456 | 实现缺陷 | 较早一跳的订阅项缺失必须保留 `prior_pins_unverifiable`，该行落入 missing。 |
| 6 | `test_delta_prior_replay_requires_historical_facts` · 4717 | 实现缺陷 | 对同一受信来源、相同各跳和同一项，历史重放必须复现生成时的 S4 分流。 |
| 7 | `test_document_fact_boundaries` · 6160 | 两者都有 | 执行重放必须逐件取得绑定证据，元数据冲突在读候选 `.raw` 前阻断。 |
| 8 | `test_missing_raw_does_not_mask_exec_conflict_or_io_error` · 5955 | 测试断言错，另有夹具错 | 计划事实不可读与前报绑定损坏分别给出对应阻断码，两者的派发数均为零。 |

**1．同版报告被直接声明覆盖。** 第 5973–5976 行依次改宿主 exec SHA、报告 `brief`、作者通道。实际漏过的是第二例。 `merge_prior_chain` 在 846–849 行调用 `_merge_direct_claim`，后者从 `dict(direct)` 起步，只比较或归并 raw、facts、exec SHA、author，链侧报告未参加比较。两份仅 `brief` 不同的声明在内存中得到一个节点及空 findings。后续验证直接报告，已经看不到冲突。[review_checks.py L824–864](../../../src/codist/review_checks.py#L824)

- 在现有归并器确认双方报告可规范序列化，按现有来源算法比较完整 `canonical_bytes(report)` 或其 SHA。不能只比 artifact 或 exec 引用。
- 任何双源冲突都在验证、入缓存、派题前给 `E_REVIEW_RECORD_STALE`。保留 raw/facts 单侧补全、双侧冲突检查及宿主绑定检查。
- 三种冲突分别验 stale、零派发；相同报告允许独立反序列化后共用一次核验。影响限于双源文档前报，增加对替换主报告的拒绝。

**2．删除 M3 后用里程碑 ID 查需求。** 第 2613–2616 行建立已确认的 `REQ-03 → M3`，2629 行的候选删 M3、仍钉含 REQ-03 的 PRD。 `milestone_delta_facts` 把计划变为按 M1/M2/M3 索引的 `base_s`；`_milestone_delta_to_state` 第 298 行却令 `old_rm = base_s`，302 行遍历的是 M3 等键，拿去匹配 REQ 集合。纯删除时 `target_mids=[]`，`all([])` 为真，漏掉的孤儿使结果变成 `provable=True, gaps=[], blocking=[]`。内存复算同样如此。这一例的输入可读，测试 2631 行要求输入 `ok=True` 也合理。[doc_facts.py L259–309](../../../src/codist/doc_facts.py#L259)

- 只从已删里程碑的签名取其原属 REQ 集，或传入已验基线的 `requirement_milestone`，按旧 owner 属于 `removed` 筛选。
- 与候选 PRD 的 REQ 取交集，再去掉已在候选计划重新归属的 REQ。每个剩余 REQ 写入 gaps 和 blocking，令 `provable=False`。
- 对照验收：REQ 同退或有效改派时不产生孤儿缺口；留在 PRD 且未改派时点名 REQ-03。保留纯删除 M3 时只影响相关图纸，以及悬空 `after`、重复 ID 的原判据。影响面是文档里程碑 delta 事实，需复跑共享里程碑回归。

**3．完整 rev1 声明在重放 rev2 时不可见。** 第 1676–1679 行的缺链负例已拒，1681–1683 行显式补齐祖先仍被拒。入口 1740 行归并出 rev1、rev2，1744 行即验证 rev2，直到 1747 行才发布 `state["chain"]`。入口观察探针记录的归并键为 `[1,2]`，第一次 `verify_node(rev2)` 可见的链和节点缓存都是空的。1632 行因此可让 `_load_mid_node` 从注册快照构造中间视图，写入 `mid_cache`。1623–1628 行的 `_ensure_anc` 查不到富节点，也取不到声明，返回 `(None, [])`。1646 行已返回 False，根本未执行 1648 行的 `anode["report"]` 比较。1532 行才生成笼统的「来源元数据残缺」。[review_checks.py L1739–1755](../../../src/codist/review_checks.py#L1739) · [祖先及继承边 L1622–1655](../../../src/codist/review_checks.py#L1622)

- 在归并成功后、第一次 `verify_node` 之前将同一份 chain 放入本操作的 state。递归处理严格较早的已注册 rev。
- 沿用 `_ensure_anc → verify_node → _remember_node`，按版缓存成功、缺件及错误。保留 `_verify_edge` 对来源报告、收据、制品、分片、项摘要、clear 与逐跳原文的核对。
- 对同一 rev3 比较「无链／完整链／改祖先 brief」三例，依次拒／继承 REQ-01、AC-01／拒。注册快照仍只能证明其有材料的中间跳。对共享回归的预期影响限于文档前报路由。

**4．首个等价换钉已经通过，失败发生在下一版。** 第 4262–4277 行让 rev1 的 T01 引上游 PRD，rev2 同步换顶层和任务 traces 的 pin，只新增无关 REQ-99，并成功继承 T01。第 4280 行 rev3 带 rev2 包及 rev1 声明，重放 rev2 的 AC-01、REQ-01、T01 时均在 #3 的 1646 行失去来源。这里无需改「等价」的定义。[test_doc_review_run.py L4262–4284](../../../tests/test_doc_review_run.py#L4262) · [doc_delta.py L145–195](../../../src/codist/doc_delta.py#L145)

- 复用 #3 的入口修复。让 `_norm_evidence` 保留已验上游材料、引文对象和原始证据来源，沿已绑定的历史 pin 解析。[review_checks.py L986–1001](../../../src/codist/review_checks.py#L986)
- 保留 traces 合法性、订阅切片、关联 REQ/AC/术语原文的逐跳核对。合法 rev3 继承 T01；漏换或非法 traces 继续阻断。
- 用 4284 行起的关联 AC／术语转义变化作反例，即使规范化值相同，相关原文变化仍派入 current。共享 pin 比较器无需放宽，m6 的 pin 策略不需要修改。

**5．原因在早跳被压成通用值。** 第 4439–4456 行的 T01 摘要三版相同。消费方指向 `DRW-0001/T99`，目标图两版均无 T99。rev2→rev3 的 pin 相同，直接基线状态是 `eq`，因此 1690 和 1692 行均未选中此行。较早 rev1→rev2 换钉时，切片返回 `missing_subscribed_item`，`pins_status` 返回 `unverifiable`，`prove_hops` 第 239–240 行仍返回通用的 `unverifiable`；1699 行遂映射成「证据不可核」。内存探针分别得到早跳缓存 `{(1,2): 'unverifiable'}` 和末跳 `eq`。[slice_digest.py L317–319](../../../src/codist/slice_digest.py#L317) · [doc_delta.py L198–249](../../../src/codist/doc_delta.py#L198) · [review_checks.py L1688–1700](../../../src/codist/review_checks.py#L1688)

- 仅在 `prove_hops` 确认原因来自相邻 pin 的分支返回已有的 `pins_unverifiable`，复用 1699 行的映射。
- 保留项目摘要不可算、引文归属或原文不可核时的 evidence 原因。此例不支持交换 1690/1692 的全局优先级。
- 同时验直接换钉缺 T99（4434）与早跳缺 T99（4456）。两者均 missing，无继承、无 current。真实末跳变化仍 current，中途变化又恢复仍列缺口。只细化文档缺口原因，不增加派工或放行。

**6．历史重放把真实的原文变化当作当时不准派题。** rev3 用 rev1 的合法包 A 和 rev2 中间包，T01 标题从字面 `t1` 改为 JSON 转义拼写；业务摘要不变，相关原文字节已变。第 4705–4713 行已验证 rev3 实派 current，且受信来源指向 A。rev4 重放 rev3 时遇到 #3 的初始化顺序，1636 行取不到 A，`_s4_cur_ok` 在 1640 行提前返回 False。于是 1643 行把同摘要、等价 pin 的项加入 `hist_dis_cur`，1528 行拒收 AC-01、REQ-01、T01 的真实 current 行。后续题面哈希、答卷和 coverage 错误是按错误派题集合重建的结果。[test_doc_review_run.py L4673–4732](../../../tests/test_doc_review_run.py#L4673) · [review_checks.py L1630–1655](../../../src/codist/review_checks.py#L1630)

- 复用 #3 让 replay 先看到完整链，按 `exec.prior_source` 取得 A，核对版本、规范报告 SHA 和收据 SHA，沿 `origin_by_pair` 追到原始 clear 证据。
- 在生成及历史分流都走现有 `prepare_hop_nodes/prove_hops`。只有证实末跳 `cur_changed` 才允许这个同摘要例外；保留 1528 行对伪造 current 的拦截。
- 验 A 可重放、rev4 可继承 T01，同版合法包 B 替 A、非 clear、换继承行来源及历史 facts 缺失仍拒。保留历史 facts 的宿主绑定，不用当前事实重算替代。影响和 #3 相同。

**7．AST 抓到了附加元数据的表达式，真正的跳检在别处。** 1557 行只给已核对的引文展示记录附 `snap`；有操作时 1417–1425 行已经重取权威材料，1507 行按全件比对，空快照由 1455–1459 行报 stale。实际缺口是无操作、仅传摘录时，1430 行返回空快照，1507 行传入 `require_bytes=False`，1459 行允许缺整件继续。用同一非空清单、pin、报告映射和空快照调用该核验器，有字节要求时得到 stale，关闭要求时 findings 为空。另一个独立探针给前驱合法身份和摘要、exec 缺 `upstream_materials`、`.raw` 也缺，1598–1604 行实际读了 `.raw` 并返回 `(None, [])`，上层会标 `missing_snapshot`。两者都不能靠改局部变量名修复。[review_checks.py L1408–1465](../../../src/codist/review_checks.py#L1408) · [独立重放 L1485–1507](../../../src/codist/review_checks.py#L1485) · [前驱 L1588–1604](../../../src/codist/review_checks.py#L1588)

- 两个入口共用材料清单校验，在读取 `.raw` 前核对可从元数据确定的宿主绑定、三方身份、清单形状、pin 对应关系和路径→原文 SHA 映射。保留 `_prior_seal → seal_prior_bytes → read_prior_bytes` 唯一构造及读取顺序，非法 seal 明确拒绝。[doc_snapshot.py L33–47](../../../src/codist/doc_snapshot.py#L33)
- 依权威 pins 确定哪些整件必须核验。执行重放有上游时，通过已有操作会话或等强的宿主已验快照比较身份、路径、长度、原文 SHA、内容哈希。只有摘录且取不到整件则拒；空 pin、空清单仍可合法通过。展示元数据只消费核验结果。
- 将 6160 行的字符串断言替换为可观察断言：非空 pin 缺受信快照、磁盘字节换成等价转义却仍传旧摘录，均 `ok=False` 且 stale；材料清单与身份矛盾再叠加缺 `.raw`，两个入口都须在 `.raw` **零读**时拒。保留 6152 行的唯一构造点检查。纯重建摘录不会取得执行核验资格。
- 同方法的 6163–6164 行还有一个被首红遮住的误判。当前 AST 命中 `merge_prior_chain` 和 `document_receipt_inputs`，后者在 1740 行只转交参数。替换为「入口只把原链作为参数一次性交给归并器，枚举、索引和内容读取仅归并器可做」，保留 6170 行缓存单写者断言。以上验收同时堵住换名规避及安全转交误报。需实测有根、无根的合法文档调用；这里收紧的是材料证明。

**8．三个子场景要分别验。** 第 5922–5926 行从 rev2 delta 报告只改制品身份为 rev1，1586–1587 行先因 rev1 应为 baseline 拒绝，尚未读 receipt/exec；这个子例虽绿，却没测到错版 exec。第 5935–5943 行前报 `.raw` 抛 `PermissionError`，由 `read_prior_bytes` 第 924 行归 stale。真正报红的是第 5948–5955 行，拒读的是当前计划文件。操作首读给 `io_error`，`plan_state` 调用 `facts_problem`，1717 行原样返回 `E_RUBRIC_FACTS_UNREADABLE`。内存拒读探针实得路径 `docs/plan.milestones.json`、severity `block`，再经执行入口得到 `ok=False`、调用数 0。[doc_snapshot.py L98–111](../../../src/codist/doc_snapshot.py#L98) · [review_checks.py L687–691](../../../src/codist/review_checks.py#L687) · [doc_facts.py L81–83](../../../src/codist/doc_facts.py#L81)

- 仅将 5955 行的期望改为 `assertEqual(io_in["code"], "E_RUBRIC_FACTS_UNREADABLE")`，同时断言计划路径、block、原异常类别和零派发。保留前两段的 stale 及 `missing_snapshot=False`；对前报权限错误也验零派发。
- 第一段改用合法 rev1 baseline 报告及匹配的 rev1 收据，只换入 rev2 的真实 exec 字节、引用和对应宿主 SHA。记录 reader，断言已读 receipt/exec、finding 路径为 `/input/prior/artifact`、`.raw` 零读、派发为零。[R33 夹具要求](prompt-repair-r33.md#L60)
- 当前计划不可读不产生可审事实，前报身份矛盾不产生继承资格。两者都锁住实际拒绝、精确归因和零派发即可，生产错误码无需改写；m6 的机器事实拒绝口径得以保留。

## 统一处置建议

1. **先堵两处可能放过矛盾的数据。** #1 修同版完整报告比较，#7 修材料预检和整件核验，#8 同步修负例使其命中身份比较。用受信输入和实际 reader 调用次序验收。
2. **一次修 #3、#4、#6。** 现成的 `node_cache` 存前报完整核验结果，`mid_cache` 存无报告中间版的材料视图，它们证明不同事实。最省改动是提前发布已归并的链，让指定来源走现有富节点核验、普通中间跳走现有材料比较。中间版可以没有报告；需要来源报告时不能用薄节点补字段冒充。沿用操作内缓存，成功、缺件、错误均只验一次。三个整方法一起跑，尤其保留「缺链」与「另一份同版真报告」负例。
3. **单独修 #5 和 #2。** 前者只保留早跳 pin 原因；后者只恢复已删里程碑的 REQ 归属映射。两个改动均可用纯函数输入验证。无需新增证明协议、缓存层、收据字段或跨操作状态。
4. **首红之后继续验到方法末尾。** #2 的 2650、2658、2929 行仍调用已不存在的私有入口 `_milestone_delta_facts`、`_item_digests`、`_hop_objects_status`；将相应夹具接至 `doc_facts.milestone_delta_facts`、`review_checks.item_digests`、`doc_delta.hop_objects_status`，传入已验数据及现行节点形状，保留数值与反例断言。#6 的 5017–5032 行同样监视旧入口。计数应包住真实 `item_digests`；当前 1617、1670 行的 `setdefault(rev, item_digests(...))` 会在缓存命中时仍求值，1041 行还单算中间版。复用同一操作的摘要缓存，按需计算，仍要求普通两版各 1 次、多跳三版各 1 次。这是静态可见的后续验收问题，不计作此次八个首红之外的新运行结果。
5. **验收顺序。** 在任务指定 TEMP/TMP 和解释器下，先跑上述八个完整方法，再跑 `tests.test_doc_review_run` 全部 38 项、`tests.test_m6_review` 66 项，最后跑 `tests.test_review_channel`、`tests.test_review_run_path`、`tests.test_milestones`、`tests.test_review_model`、`tests.test_milestones_confirm` 五组合计 93 项。记录合法继承的键、应拒路径、两类错误码、负例派发数和要求的读取次数。

## 风险与不做的事

- **回归边界。** #1、#3–#6 集中于文档 delta，#8 是测试修订。#2 影响里程碑共享事实，#7 影响带上游材料的重放调用，这两处尤其需要 66 项及五组回归兜底。保留原材料缺失、篡改、非 clear、来源替换和 I/O 故障的负例，不能把它们转为 current 或通过项。
- **证据范围。** 八处首红取自现存失败栈，并对照当前工作树逐一追踪。额外运行的是禁止生成字节码的内存探针，以及不创建夹具目录的 AST 检查。38/8、66 OK、93 OK 是本班收到的基线，本班未重新运行会写临时文件的整套测试，也未验证任何拟议修复已绿。[首红栈](evidence-r36-pre.txt#L14) · [图纸 AC-234/c3](../../../drawings/DRW-0056.md#L279)
