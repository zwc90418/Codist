ROOT_CAUSE: R39 统一了包内声明的比对，却让两个入口各自决定哪些外部事实必须取得，最终签发器只接收路径、摘要和长度，因而无法证明这份授权属于哪个制品、依据哪份独立证据。

## 1. 为什么同一区域反复漏检

R37 第 7 项和 R39 §2 要求共享预检、先核元数据再读原文。当前共享函数实际名为 `doc_delta.preflight_exec_materials`（无前导下划线）。它能证明材料行与**声明的** pins 一一对应，参数里却没有宿主摘要、作者、候选机器块、已验上游快照或调用方预期。即使它完全正确，调用者仍得自行补齐签发条件。六条分属三个结构缺口。[R37 裁定](investigation-r37-result.md) · [R39 合同](prompt-repair-r39.md) · [R39 全部 findings](astra-r39.md) · [doc_delta.py L78–114](../../../src/codist/doc_delta.py#L78)

| 缺口 | 哪两处判断彼此不覆盖 | 可观察结果 |
| --- | --- | --- |
| 宿主依据和独立性的检查时点不同（P1-1、2） | 独立重放在 1492–1494 仅当传 SHA 才比对，前驱在 1598、1603 必查 SHA，却只查作者通道形状。1377–1387 比的是 exec 与收据的 reviewers。逐片证明与**实际作者**的比较要到 1416，且受 1415 的分片条件支配。 | 独立入口可携 `ex_trusted=False` 在 1506 签发；前驱 1614–1615 遇缺件直接返回，1670 的重放不发生，1716 将其记为缺快照。[宿主与签发](../../../src/codist/review_checks.py#L1492) · [前驱](../../../src/codist/review_checks.py#L1598) · [独立性](../../../src/codist/review_checks.py#L1413) |
| 材料声明和材料权威可相互替用（P1-3、4） | 1433–1435 已解析 raw，1438–1446 却只在有会话时求 pins 和磁盘映射，并直接返回。1447–1453 仅在有摘录时比较显式材料映射，无会话用 `expected_pins or receipt.pins`。前驱 1607 甚至只消费 findings，把材料行丢掉。 | 三份空声明可令 1504 的全件比较执行零次。反方向上，会话虽证明包与磁盘相符，也盖掉了调用方提供的另一份绑定。显式空集合与“没提供”还被布尔回退混在一起。[材料权威分支](../../../src/codist/review_checks.py#L1429) · [前驱清单](../../../src/codist/review_checks.py#L1607) |
| 所比较的制品身份比实际读取对象窄（P1-5、6） | 生产端写报告与收据顶层 `type`、确定的 evidence 根和快照路径。63–75 只比较三份 `artifact` 的六个字段；940–946 只将摘要、长度与制品比较，把收据提供的路径直接送进只验非空字符串的工厂。JSON reader 1364–1369 也只以排除某种后缀区分读取角色。 | 顶层类型冲突仍可得到 seal；另一个路径即使含相同字节也不是该制品的快照。若该路径不存在，前驱还会误报缺件。[生产记录](../../../src/codist/doc_review.py#L234) · [六字段](../../../src/codist/doc_delta.py#L63) · [路径传递](../../../src/codist/review_checks.py#L940) · [工厂](../../../src/codist/doc_snapshot.py#L42) |

现有测试锁住了特定篡改的 finding 和构造函数数量，没有锁住“成功签发必有完整事实”。1670 甚至把首次读取的 receipt、exec、raw 放进字典 reader，重新进入 1471 的公用入口。外部 reader 只读一次与内部只签一次可以同时得到不同的计数。[重入点](../../../src/codist/review_checks.py#L1670) · [已有构造点断言](../../../tests/test_doc_review_run.py#L6196)

## 2. 一次核算的接口与证据来源

建议把现有 `seal_prior_bytes` 升为唯一裁定函数，与凭据类型同迁至拟新增的 `src/codist/doc_receipt_binding.py`。这个模块只消费本次操作取得的值；会话仍拥有磁盘读权。以下为拟议签名和类型，不是现存实现或落盘 schema。

```python
seal_prior_bytes(
    *, report: Mapping[str, object], receipt: CheckedJSON, execution: CheckedJSON,
    host: HostBinding, materials: MaterialEvidence,
    expected_pins: Sequence[Pin] | None, expected_materials: Mapping[str, str] | None,
) -> SealedBytes | Rejected
```

- **输入分清来源。** `CheckedJSON` 含本次首读的实际字节摘要、长度、schema、解析对象和逻辑引用。`HostBinding` 含目标身份、用途（独立执行或历史前驱）、宿主另行取得的 exec SHA、实际作者通道，以及入口已有的候选字节绑定或历史注册依据。`MaterialEvidence` 含由该制品独立求得的完整必需 pins、来源、逐 pin 的 `VerifiedSnapshot` 和取证错误。缺权威以“未取得”传入，与“已证明为空”区分。显式预期可以为空，提供即参与求交。两端只适配事实与错误路径，不能替核算器筛掉冲突。
- **宿主与身份。** 必须有合法宿主 SHA，且等于实际 exec 字节 SHA 和报告引用；核 receipt 引用、长度、两种 schema、协议字段和 facts 绑定。目标 kind/id/rev 来自调用方或注册历史，exec 锚定完整六字段，三份记录严格同一，主报告及收据顶层 `type == kind`，exec 没有顶层 type。独立入口仍要求调用方 raw 的 SHA、长度匹配。核对双方已给的 mode/stage 及可独立确定的历史 mode。按已有成功分片清单核齐每片的唯一成功退出与 reviewer 证明，逐片用实际作者调用 `independence_from_proof`；空表、缺作者或任一片同通道均失败。依赖正文才能重建的 prompt SHA、答卷内容留在读取后。[现有执行绑定](../../../src/codist/review_checks.py#L1377) · [成功分片](../../../src/codist/review_checks.py#L1393) · [通道判据](../../../src/codist/review_schema.py#L906)
- **pins 与整件。** 独立入口先验显式 raw，再从无解析错误的同版机器块派生必需项，同时应用生产端必需种类。会话解析跨图、注册版本和 hash；无会话也能从合法 PRD 确证空集。遇到需要注册证据才能解析的依赖，空清单、空摘录和空 `expected_pins` 都无补证效力。核算器要求权威 pins、报告 pins、收据 pins 和显式 pins（若有）一致；exec 行需有序、身份唯一、路径唯一，逐行核 kind/id/rev、路径、原文 SHA、严格整数长度、内容哈希和 pin.hash。候选加上全部已验上游形成唯一的路径 → 原文 SHA 映射，报告及任何显式映射须精确相等，包括多一项、少一项。显式映射本身不能替代整件。会话从同批已验字节派生展示行；非空上游而只有摘录时在签发处拒。[权威派生](../../../src/codist/review_checks.py#L901) · [必需种类](../../../src/codist/review_checks.py#L1776) · [整件与展示](../../../src/codist/doc_materials.py#L351)
- **历史前驱不循环取证。** 有显式历史 raw，先与宿主锚定的制品核 SHA/长度，从中取块。未传 raw，先按同一操作、同版注册记录或归档取**派生 pins 所需事实**。PRD 可由类型确定空集；ARCH 用同版 PRD 绑定；图纸取同版顶层 pins 和跨图目标，显式目标版本或已绑定的历史选版须与注册哈希相合；缺历史版本依据不能取今天的最新版。里程碑可从唯一对应的已验确认事件取 PRD id/rev、可选 ARCH，再取该版注册 hash；确认事件的 plan_digest 还须在读出原文后与草案投影核对。可用历史宿主已验、绑定同一目标的等强 pins/整件。权威无法确定即拒，不靠预读目标 `.raw` 来签发自己。投影能证明的字段仅用于对应事实。原文内 ID/revision、逐跳引文和整份历史确认投影仍用实际读出的字节验证；已提供原文或已知归档冲突则立即阻断。[历史选版](../../../src/codist/review_checks.py#L913) · [前版身份](../../../src/codist/review_checks.py#L920) · [里程碑事件字段](../../../src/codist/milestones.py#L819) · [投影摘要](../../../src/codist/doc_snapshot.py#L356)
- **对象地址与签发。** 从已验制品推导唯一逻辑键 `reviews/evidence/{id}.rev{rev}.{sha[:12]}/snapshots/{sha}.raw`，与收据逐字相等，同时核 SHA 和长度。生产端和消费端共用这一命名规则。包 reader 先按角色接受规范的相对逻辑键，JSON 入口只取相应 receipts/exec/facts/shards/answers 对象，校验引用摘要、长度与 schema（答卷用已有解码器）。相对跳转、绝对路径和把快照命名空间交给 JSON reader 的引用在调用 reader 前拒。合法的另一版 exec 是可辨认的 exec 对象，读其元数据后由身份核对报错，应保住错版用例的命中点。[命名](../../../src/codist/doc_review.py#L237) · [根目录](../../../src/codist/doc_review.py#L327) · [JSON 边界](../../../src/codist/review_checks.py#L1364)
- **返回值与错误。** 只有全部必需事实明确且一致才返回私有构造的不可变 `SealedBytes`，绑定规范键、SHA、长度、该次已核的身份、exec、收据、pins 和材料结果；只供同一操作与同一 reader 消费。不得用可修改字典或外传的“已验”布尔量跳过签发。`Rejected` 携具体 finding（缺依据、绑定冲突、元数据不可读均阻断，执行重放对外用 `E_REVIEW_RECORD_STALE`）。`read_prior_bytes` 只消费已签对象，实际取字节并复核 SHA/长度，返回成功、规范目标不存在、读故障或字节冲突。只有“不存在”能映射为前驱缺件。已读字节及绑定直接送进后半段重放，不再调用签发入口。计划事实不可读仍由原入口产生 `E_RUBRIC_FACTS_UNREADABLE`。[现有读语义](../../../src/codist/review_checks.py#L931) · [计划错误断言](../../../tests/test_doc_review_run.py#L5999)

两种放置方式都可表达这个接口。若把裁定留在 `review_checks.py`，必须先迁出同等规模的现有代码，且编排层仍同时拥有裸 reader 和构造权。建议迁出完整的签发职责：新模块不导入 `review_checks`、不接收 reader，只暴露上述核算函数；两个入口均只能取得成功对象或具体拒因。独立入口传完整的宿主预期六字段，历史入口传宿主指定的目标版本和注册依据，用已锚定 exec 补足该版原文路径、SHA 和长度。供下游使用的内容取本次核算的固定副本。

## 3. 哪些旧判断退役

| 当前所有者与行号 | 同次切换时的处置 |
| --- | --- |
| `verify_document_receipt` 1477–1514、`_verify_prior_node` 1595–1618、1670 | 合并 JSON 解引用与执行签发；删除两套宿主/身份/材料/seal 条件、读后重复比较收据元数据，以及字典 reader 回灌。保留独立入口缺显式 raw 的契约、前驱的注册版准入和读后字节校验。[独立](../../../src/codist/review_checks.py#L1477) · [前驱](../../../src/codist/review_checks.py#L1595) |
| `same_exec_artifact` 63–75、`preflight_exec_materials` 78–114、`_check_exec_binding` 1377–1387、`_check_exec_upstream_bytes` 1454–1460 | 身份、exec 和基于同一权威集合的全件比较只由签发器调用。用权威快照生成应有行再严格比较，可删除从两套自报清单各建字典的代码。保留坏类型（尤其 bool 冒充 int）、重复、缺字段、排序的拒绝语义。[材料比较](../../../src/codist/doc_delta.py#L63) · [执行字段](../../../src/codist/review_checks.py#L1377) · [字节字段](../../../src/codist/review_checks.py#L1454) |
| `_replay_upstream_lines` 1429–1453、`_verify_prior_node` 1628–1635、`document_receipt_inputs` 1776–1779、1803–1804 | 把必需种类、权威 pins 与快照行的派生供生产和重放共用。取消执行路径中从收据兜底取 pins、会话提前返回、前驱读后重复核同一组上游的分支。摘录重建与核算后附加展示信息仍有各自用途；原文才揭示的制品语义必须与预先绑定的权威事实相符。[分支](../../../src/codist/review_checks.py#L1429) · [生产取数](../../../src/codist/review_checks.py#L1776) |
| `_verify_shard_executions` 1393–1416、1427，`_verify_prior_node` 1673 | 纯元数据的成功退出、证明绑定和独立性移到签发处，后半段消费已验分片，继续验证重建的 prompt、答卷、rubric 和 coverage。1673 的“只有已通过且独立的前报可继承”仍属继承资格，可提前检查已知矛盾，不另算一遍通道。[分片](../../../src/codist/review_checks.py#L1393) · [继承资格](../../../src/codist/review_checks.py#L1673) |
| `_prior_seal` 940–946、`seal_prior_bytes` 42–47、`_assemble_bundle` 237、`run_document_review` 327 | 删除裸三元组工厂和薄包装。生产输出沿用原路径；以同一命名函数核消费端的期望路径。保留 `read_prior_bytes` 的唯一实际读点。结构测试随所有者移动，并扫描新增模块和工厂调用点。[原包装](../../../src/codist/review_checks.py#L940) · [原类型和工厂](../../../src/codist/doc_snapshot.py#L33) |

`_check_prior_inputs` 1716 的 `node is None and not findings` 缺件推断应一并退役。让同一节点缓存把“已签发、规范键实读不存在”的结果交到这里，未供前报、前置拒绝、真缺件分别映射。`_verify_prior_identity` 920–929 核机器块与注册内容哈希或确认事件；不能让包头身份比较吞掉这项检查。`document_receipt_inputs` 1750–1761 仍归并同版声明、先发布 chain 再核节点；`_obj_raw_bytes` 168–176 与 `prove_hops` 275–304 仍逐跳比较原文。[缺件映射](../../../src/codist/review_checks.py#L1716) · [注册身份](../../../src/codist/review_checks.py#L920) · [归并](../../../src/codist/review_checks.py#L1750) · [逐跳](../../../src/codist/doc_delta.py#L275)

## 4. 合法输入与明确裁定

| 输入 | 新分支与精确预期 |
| --- | --- |
| 无上游 PRD | 合法候选机器块经 PRD 规则得到空 pins。报告、收据和 exec 的上游均为空，materials 恰为候选路径到原文 SHA；宿主身份、路径等通过即可无 root 执行重放。显式 `[]` 参与比较，不能遮住解析错误。[PRD 规则](../../../src/codist/doc_facts.py#L329) |
| 无上游 ARCH | **缺 PRD pin 的 ARCH 在本仓不合法。** 低层 `doc_scope` 确能返回空列表；生产端 1778 要求 PRD，1792–1795 还需其注册块，测试 1339–1341 已明确拒。两入口对此均拒签。没有**前版**的 ARCH 可合法走 baseline，携 PRD pin、该版整件和宿主绑定即可。[低层规则](../../../src/codist/doc_facts.py#L335) · [生产门](../../../src/codist/review_checks.py#L1776) · [反例](../../../tests/test_doc_review_run.py#L1339) |
| 只有摘录 | `require_execution=False` 可用显式摘录与行号重建展示、核收据及计算覆盖；连同提供的 pins/materials 约束检查，读取相应 JSON，不签 seal、不读包内 raw，也不产生执行或继承资格。执行重放若确有非空上游，摘录与 SHA 映射齐全仍须有同一版整件。对照“有会话＋相同摘录”通过，“只有摘录”只报材料路径。[非执行继承负例](../../../tests/test_doc_review_run.py#L4846) · [执行对照](../../../tests/test_doc_review_run.py#L6227) |
| 规范快照缺失／读故障 | 全部预检通过后读规范键一次。`FileNotFoundError` 或字典 reader 的 `KeyError`：前驱设 `missing_snapshot=True`，原可继承项落 `prior_evidence_unverifiable`，真正变化项仍可派；即使显式提供同字节也不能代替缺件。独立执行重放没有缺件降级，返回 stale。`PermissionError` 等其他 I/O 或错字节均 stale，前驱 `missing_snapshot=False`。任何**已知**身份、材料、路径、通道矛盾均先拒、零读、零派发。[缺件双对照](../../../tests/test_doc_review_run.py#L3261) · [故障对照](../../../tests/test_doc_review_run.py#L5975) |
| 历史报告 | 按每个历史版本的宿主 SHA、作者、注册依据、固定的上游整件进入同一签发器。读后使用该次 exec 绑定的历史 facts、prior_source、祖先 report/receipt SHA、分片、clear 项和逐跳字节。合法多代链可继承；同版另一真包替换、缺历史 facts、旧包缺必填 prompt_format 均按原语义拒。无包的普通中间版仍走已有材料视图，不能代替来源报告。[四代正例](../../../tests/test_doc_review_run.py#L3232) · [来源绑定](../../../src/codist/review_checks.py#L1645) · [历史 facts](../../../src/codist/review_checks.py#L1520) |
| P1-1 的正例 | **契约该收紧，改 6677–6681 的正例。** 默认 `require_execution=True`，真实作者不同只证明通道关系，报告里的 exec SHA 只证明包内自洽。把宿主在生成时独立保留的 exec 字节摘要传给 6671 和 6677，前者仍因同作者拒、后者仍通过；另以完全相同的合法包省略、置坏、换错摘要，单独断言签发失败和 raw 零读。宿主值不能在验证时从待验报告抄回。相同收紧适用于其他默认执行调用。[实际默认值](../../../src/codist/review_checks.py#L1471) · [原正反例](../../../tests/test_doc_review_run.py#L6667) |

## 5. 迁移顺序与行数

下表为施工估算（净物理行，未实测）。本轮逐文件数得基线 1808／390／391／399／367／372，与现行硬顶测试相符。每一步先按该测试的 `splitlines()` 口径复点。新增文件集中放置签发规则，原模块的搬出与删除在同一次接线中完成。[硬顶与排版门](../../../tests/test_doc_review_run.py#L6570)

| 步骤 | 行数影响与抵扣来源 | 随步验收 |
| --- | --- | --- |
| 1．先锁定正常入口的读序与拒因 | 只改 `tests/test_doc_review_run.py`，约 +70～110；生产六文件 Δ0。用真实生产包的副本构造单一矛盾，重绑修改后的字节、长度、文件键和上级引用。 | 跑 6667 的独立性正反例、6615 的缺清单、6170 的双入口和 5929 的错版/I/O。新增缺宿主 SHA、三方空报、显式映射冲突、错地址、错 type、同作者叠加缺件的行为断言应先命中相应红灯；记录旧正例。 |
| 2．两入口同批切换签发、读取和结果消费 | `review_checks` 预计 −40～−65（替换 1477–1514、1595–1618、1670，迁出 1377–1387、1393–1416 的共有部分及 940–946）；`doc_delta` −50～−52（63–114）；`doc_snapshot` −13～−15（33–47）；`doc_review` +5～9（237、327 共用命名）。拟新增签发模块约 125～155 行，含迁入的身份、证明、材料比较与类型。新增净成本主要是显式错误和权威来源，优先用上述重复段抵扣。测试适配约 +10～25。 | 跑步骤 1，用两入口的 reader 和签发计数验拒绝时零 seal/零 raw、成功每节点各一次；合法 PRD/ARCH、离线摘录、错路径同字节与缺目标、前驱缺件与故障全部成对。检查依赖无环及唯一构造点，禁留三参数工厂。 |
| 3．收掉材料派生的重复分支，完成调用方和历史迁移 | `review_checks` 在步骤 2 后再净 −5～−15：用 1429–1460、1628–1635、1776–1779、1803–1804 的重复求值空间容纳同版取证与展示适配。`doc_facts` 预计 +0～5，集中生产端已有的必需种类规则；`doc_materials` Δ0。其余生产文件 Δ0。测试约 +15～40（共用宿主夹具并加历史对照）。步骤 2 即有完整签发语义，此步删除重复派生、核全部调用点。 | 跑 1948 的完整分片重放、2434 的确认里程碑、4092 的图纸投影、4220 的等价换钉、4481 的历史事实、5694 的读取计数、6471 的缓存，再跑文档评审 38 项、M6 66 项及 R39 指定的五组 93 项。核预算、既有精确 findings、派发项和每路径读数。 |

按最占行的一端，收尾上界依次为 `review_checks` 1763、`doc_delta` 340、`doc_facts` 396、`doc_materials` 399、`doc_review` 376、`doc_snapshot` 359。新模块、用例与新分支均须计入实际差异。R39 审计保存了 #6 原 144 条断言和准确的 `/rubric`、`/coverage/lines` 命中；38 项通过，但 66 项有 3 失败，93 项有 15 失败、3 错误，与 R38 的标题及汇总相同。这是已有基线。上述顺序、行数影响、红绿结果均为本次静态推演，未实测。[文档评审记录](../../../run/r39/03-doc-final.out#L4) · [审计](../../../run/r39/07-audit.out#L6)

## 6. 最可能误杀的报告与反例

风险最高的是**有完整宿主历史证据、未单传旧 raw、工作区已换版的报告**。若预检硬要打开今天的候选、用今天的计划推导旧版 pins，或要求历史 Markdown 与注册 JSON 字节相同，都会误杀。用四代里程碑保住“磁盘已 rev3、rev4 引 rev1、REQ-01 仍继承”，再对照同版另一真报告、重复确认、删除规范 raw 和错字节。用图纸测试保住“归档已删、有显式已绑定正文和证据包仍能继承 T01”；等价转义造成原文 SHA 变化时仍拒。历史注册事实只能证明所覆盖的版本和字段。[四代链](../../../tests/test_doc_review_run.py#L3232) · [重复确认](../../../tests/test_doc_review_run.py#L3307) · [归档正反例](../../../tests/test_doc_review_run.py#L4125)

另一个风险是负例因新门提前失败而假绿。6615 的材料缺失例在 6642 明传空宿主 SHA；应为它提供对应测试宿主锚和正确 exec 文件键，继续精确命中 `upstream_materials`。5101、5137、6244 所改文件按生产命名重绑。检查所有默认执行调用，包括 1273、1999、2145、2189、2202、2223，给正例和有意测下游的负例传宿主夹具。分别锁住分片、覆盖、题面、身份错误的原始路径和读序。历史上确实没有宿主锚的包仍可走非执行重建，不能升级为执行或继承凭据。[多分片正例](../../../tests/test_doc_review_run.py#L2181) · [材料负例](../../../tests/test_doc_review_run.py#L6628) · [R39 夹具审计](astra-r39.md)

PLAN_FOR_SUPERVISOR:

1. 在 `tests/test_doc_review_run.py` 用真实包加“单一矛盾 × 独立/前驱”用例；分开记录签发次数、规范 raw 读数、finding 路径及派发数。
2. 将 `SealedBytes` 和改签名的 `seal_prior_bytes` 从 `doc_snapshot.py` 迁入 `doc_receipt_binding.py`，集中宿主、身份、独立性、必需 pins、全件及规范地址核算，退役裸路径工厂。
3. `doc_review.py` 共用原生产命名；JSON 读取按对象角色约束，规范快照只走 `read_prior_bytes`。验错地址缺文件、错地址同字节以及 JSON 误引快照。
4. `doc_delta.py` 迁出包头身份/自报清单比较，`review_checks.py` 删除两套预检、`_prior_seal` 及字典 reader 回灌。后半段直接消费同一次核算和读取的结果。
5. 将生产的必需种类规则与 `doc_facts.py` 的权威 pins 派生合用，复用 `doc_materials.py` 的操作内已验快照。验空 pin PRD、缺 PRD 的 ARCH、合法 baseline ARCH、非空上游伪报空及有/无会话的显式预期冲突。
6. 拆开非执行摘录重建、执行重放与前报继承的结果；验摘录展示可用、摘录代整件被拒，以及有会话时等价转义仍被检出。
7. 修订 6677 的宿主契约，同步迁移其他执行正负例；验无宿主或同作者时零读、合法包一次读，以及缺件、I/O、错字节、计划事实的独立归因。
8. 保留历史 facts、来源 SHA、注册身份与逐跳字节校验；验多代里程碑、同版替换、合法图纸归档/投影边界，及节点缓存单写者。
9. 按 §5 分步复点行数、唯一工厂、依赖方向，复验 38／66／93 项并与 R39 失败基线逐项对照。精确复核 #6 和 #8 的原命中点。
