verdict: rewrite-module-map

R32 把读取和证明代码搬进了新文件，却让编排函数同时持有 `root`、可选会话、裸 `reader` 和可写缓存，调用方仍能绕过核验，甚至把“尚未核验”表示成合法的空集合。

## 1. 为什么会反复漏

反复失守的两条是**机器事实必须来自已验材料**和**一次操作只能取得一份材料事实**。R32 把两者都落实成了“调用时记得传 `session`”。源码有三个决定性反例。

- **传了会话也能绕过核验。** `_arch_block` 从会话拿字节后直接解析围栏，没有经过注册内容哈希核验。`prd_delta_impact` 就拿这个块计算 `impact.arch`。删掉组件的一项 `req_refs`，机器块依然能解析，影响面却缩小了。这里缺的是“已验注册快照”这个必需输入，单读缓存本身给不了这项保证。[review_checks.py:489](F:/codist/src/codist/review_checks.py:489) · [review_checks.py:701](F:/codist/src/codist/review_checks.py:701) · [review_store.py:410](F:/codist/src/codist/review_store.py:410)
- **不传会话是生产路径。** `_latest_drawings` 自己创建了 `st`，却按原参数 `session is not None` 决定要不要校验图纸双摘要。`arch_candidates(root)` 正好不传。另一端，`document_receipt_inputs` 已经取得计划的首读状态，PRD 两个分支仍用 `exists()` 重新决定是否采用它。同一个函数既能取得文件系统能力，又能取得会话能力，就会产生两个答案。[review_checks.py:508](F:/codist/src/codist/review_checks.py:508) · [review_checks.py:557](F:/codist/src/codist/review_checks.py:557) · [review_checks.py:853](F:/codist/src/codist/review_checks.py:853) · [review_checks.py:1487](F:/codist/src/codist/review_checks.py:1487) · [review_checks.py:1530](F:/codist/src/codist/review_checks.py:1530)
- **局部函数的“完成”没有覆盖一次完整操作。** `verify_registered_bytes` 复用了制品字节，内部仍重新取版本、注册条目和账本。`candidate_axes` 复用了候选哈希，事件计数和 `stage` 却各取一次事件。测试只监视四个点名的制品路径，所以这两种重读都可以与 29/29 绿并存。施工报告 §6 记录了事实函数没有迁出，实际留下的是取数权和判定权。[review_store.py:575](F:/codist/src/codist/review_store.py:575) · [review_store.py:483](F:/codist/src/codist/review_store.py:483) · [review_model.py:513](F:/codist/src/codist/review_model.py:513) · [review_model.py:400](F:/codist/src/codist/review_model.py:400) · [test_doc_review_run.py:5647](F:/codist/tests/test_doc_review_run.py:5647) · [report-r32.md:88](F:/codist/dispatch/DRW-0056/T02/report-r32.md:88)

同一结构也解释了其余 P1。空 `up_snaps` 同时表示“没有上游”和“因给了摘录而没检查”，`None` 同时表示“归档不存在”和“无权读取”，空节点同时表示“尚未验证”和“已经验证为缺件”。下游拿到这些值时已经无法恢复区别。[review_checks.py:1296](F:/codist/src/codist/review_checks.py:1296) · [review_checks.py:1329](F:/codist/src/codist/review_checks.py:1329) · [doc_snapshot.py:274](F:/codist/src/codist/doc_snapshot.py:274) · [review_checks.py:1512](F:/codist/src/codist/review_checks.py:1512)

## 2. 400 行内的模块图

建议 **DRW-0056 rev3 只新增一个 `service` 模块 `doc_facts.py`**。文档评审公开入口仍归 `review_checks#document_receipt_inputs`。入口创建一次操作会话，材料模块产出已验值，事实模块从这些值派生业务事实，证明模块只消费已经准备好的节点。下表行数是施工预算，硬顶按图纸执行。[DRW-0056.md:467](F:/codist/drawings/DRW-0056.md:467) · [DRW-0056.md:471](F:/codist/drawings/DRW-0056.md:471) · [DRW-0056.md:846](F:/codist/drawings/DRW-0056.md:846)

| 模块 | 职责 | 目标 / 硬顶 | 允许的 I/O | 主要调用方 |
|---|---|---:|---|---|
| `doc_snapshot` | 操作级字节、注册表、事件视图、目录枚举、候选与归档、受信材料绑定；私有缓存覆盖成功与失败 | 360–395 / 400 | T02 唯一材料读取出口，包括宿主 reader；账本仍用原校验器 | `review_checks` |
| `doc_facts` **新增** | PRD 遗漏与影响面、ARCH 候选、里程碑 `to_state`、scope/pins、历史截点的跨图 pin；共用里程碑纯投影 | 340–390 / 400 | 无。输入是已验块、事件序列、覆盖判定和计划首读结果 | `review_checks`、`milestones`，以及需要纯解析的快照代码 |
| `doc_delta` | 原文区间索引、同版声明纯归并、逐跳对象与 pin 比较、三类分流 | 350–395 / 400 | 无。无 `Path`、会话和持盘 reader | `review_checks`、`doc_review`；`doc_snapshot` 可调用纯索引器 |
| `review_checks` | 既有注册门、公开兼容入口、前驱核验顺序、生成与重放编排 | **约 1,400，预算 1,360–1,460 / 1,817** | 文档评审路径只调用会话；既有无关门维持自己的入口 | 现有生产者、注册门 |
| `doc_review` | 冻结分片计划、题面、执行、判答、收据组装 | 365–395 / 400 | 既有传输；无仓库材料读取 | 执行入口、`review_checks` 的纯分片调用 |
| `review_store` / `review_model` | 注册核验规则 / 三轴规则；各自保留一份纯计算核心和原公开入口 | ≤1,202 / 锚 1,293；≤616 / 锚 616 | 原独立入口可取数；T02 只能调用接收事实值的核心 | 会话、编排及旧调用者 |
| `milestones` | 确认与注册入口，复用同一份解析、scope、pins、计划投影 | 约 860–900 / 948 | 原确认流程 | 既有里程碑入口 |

**为什么要第三个模块。** 实测 `doc_snapshot=400`、`doc_delta=392`，两者各有 **69 个语句分号**。我用词法 token 和 AST 同行相邻语句分别复算，两种结果一致。只展开这些分号、保留其余代码，就已分别达到 **469、461 行**。而 `review_checks` 中围绕取数、遗漏、影响面、候选、里程碑和同版归并的六段共有 **389 个物理行**，其中函数定义及函数体占 366 行。直接搬入两文件没有预算。[doc_snapshot.py:109](F:/codist/src/codist/doc_snapshot.py:109) · [doc_snapshot.py:257](F:/codist/src/codist/doc_snapshot.py:257) · [doc_delta.py:247](F:/codist/src/codist/doc_delta.py:247) · [T02-decision-a.md:45](F:/codist/dispatch/M10/T02-decision-a.md:45)

`review_checks` 的估算有可复量的底数。以 1,549 行扣除起于 454、586、656、778、869、1439 的六段，剩 1,160 行，再给公开适配、共享前驱编排和正常展开留 200–300 行。389 行里，读盘分支应删除，注册规则复用 `review_store`，只有业务派生进 `doc_facts`。`_slice_spans/_text_info` 回到纯证明端，前驱读件、递归加载与收据重放的顺序回到编排端，否则第三个文件也会被挤满。`review_store` 的验收线取 **1,202**，当前超 **17** 行。[review_checks.py:454](F:/codist/src/codist/review_checks.py:454) · [review_checks.py:1439](F:/codist/src/codist/review_checks.py:1439) · [doc_delta.py:258](F:/codist/src/codist/doc_delta.py:258) · [DRW-0056.md:505](F:/codist/drawings/DRW-0056.md:505)

## 3. 依赖环与签名反转

| R32 的边 | AST 与运行含义 | R33 处置 |
|---|---|---|
| `review_checks → doc_review` | 顶层真边，编排实际调用 `plan_content_shards` | 保留正向调用。[review_checks.py:13](F:/codist/src/codist/review_checks.py:13) · [review_checks.py:1546](F:/codist/src/codist/review_checks.py:1546) |
| `doc_review → doc_delta` | 顶层真边，执行前实际调用 `_validated_inherited` | 保留纯校验，签名只接收本轮输入值。[doc_review.py:12](F:/codist/src/codist/doc_review.py:12) · [doc_review.py:311](F:/codist/src/codist/doc_review.py:311) |
| `doc_delta → milestones` | 顶层真边。用到 scope、pins、schema 和计划投影 | 删除。证明端接收节点内的 scope、pin map 和计划投影。[doc_delta.py:89](F:/codist/src/codist/doc_delta.py:89) · [doc_delta.py:182](F:/codist/src/codist/doc_delta.py:182) |
| `milestones → review_record_gate` | **延迟导入、生产真边**。导入 `milestones` 时不会立刻执行，确认流程却确实调用 `gate` | 保留在确认侧。把 import 挪到同文件另一个函数不能断模块环。[milestones.py:600](F:/codist/src/codist/milestones.py:600) · [milestones.py:865](F:/codist/src/codist/milestones.py:865) |
| `review_record_gate → review_checks` | 顶层真边，注册门实际调用 `review_checks.gates` | 保留既有权威方向，无须扩写 `review_record_gate`。[review_record_gate.py:43](F:/codist/src/codist/review_record_gate.py:43) · [review_record_gate.py:187](F:/codist/src/codist/review_record_gate.py:187) |

五条里没有应从**生产依赖图**删除的假边。把整圈理解为“导入即递归”才是误判。还要同时去掉 `review_checks → milestones` 和 `doc_snapshot → milestones`，否则五边环断了，三边环还在。`PLAN_PATH` 可沿用既有计划标签；里程碑 `parse_document`、`plan_document`、`_review_scope`、`_upstream_pins` 的纯实现移到共同下游，原模块保留公开名字和错误契约。`doc_facts` 不反向导入 `milestones`，纯索引器也不反向导入快照会话。[review_checks.py:27](F:/codist/src/codist/review_checks.py:27) · [doc_snapshot.py:51](F:/codist/src/codist/doc_snapshot.py:51) · [milestones.py:111](F:/codist/src/codist/milestones.py:111) · [milestones.py:619](F:/codist/src/codist/milestones.py:619) · [milestones.py:694](F:/codist/src/codist/milestones.py:694)

建议把下面四组**内部签名**作为 rev3 的接缝。公开入口兼容现有调用。

1. `load_snapshot(root, ref, binding, store=None)` → `session.verified_snapshot(ref, binding)`。`verify_registered_bytes(root, …)` 的 T02 核心改收 `raw、注册条目、已验事件视图、path`。图纸双摘要和里程碑确认也从该视图核对；给旧函数传了 `raw` 仍会在深层读账本。[doc_snapshot.py:290](F:/codist/src/codist/doc_snapshot.py:290) · [review_store.py:434](F:/codist/src/codist/review_store.py:434)
2. `prd_delta_impact(root, …, session=None)` → `prd_delta_impact(verified_inputs, changed, removed, level)`。三轴核心改为 `candidate_axes_from_facts(artifact, block, content_hash, revisions, registered_hash, events, plan_info)`，其 `stage_from_events(events, …)` 复用同一序列；原 `axes(root, …)` 做适配。里程碑候选与正式 PLAN 的别名识别也由外层一次提供。[review_checks.py:656](F:/codist/src/codist/review_checks.py:656) · [review_model.py:81](F:/codist/src/codist/review_model.py:81) · [review_model.py:507](F:/codist/src/codist/review_model.py:507)
3. `_historical_cross_pins(root, …)` → `historical_cross_pins(events, registered_versions, aid, rev, targets)`；`_hop_objects_status(root, …, store)` → `hop_objects_status(left_node, right_node, pair, evidence, bound_indexes)`。历史未钉版依赖仍在该图的 `drawing.validated` **之前**选版，逐跳比较只看对应版的已验正文与索引。[doc_delta.py:149](F:/codist/src/codist/doc_delta.py:149) · [doc_delta.py:154](F:/codist/src/codist/doc_delta.py:154) · [doc_delta.py:233](F:/codist/src/codist/doc_delta.py:233)
4. `_verify_prior_node(root, …, reader, prior_chain, caches, store, verify=None)` 拆为编排端 `verify_node(merged_claim, operation, replay)` 和纯证明端 `prove_hops(nodes, evidence)`。外层传入必需的重放回调；需要验证继承来源时，只给回调已准备的祖先结果。现在已经传了 `verify_document_receipt`，但同时还把 `root、reader、store` 传进证明模块，这正是反转没有做完的地方。[review_checks.py:1511](F:/codist/src/codist/review_checks.py:1511) · [doc_delta.py:325](F:/codist/src/codist/doc_delta.py:325) · [doc_delta.py:354](F:/codist/src/codist/doc_delta.py:354)

## 4. 把五个 P1 机械打红

把规则放进已授权的 `tests/test_doc_review_run.py`。静态检查解析别名、函数内 import 和本仓 helper 调用，从两个公开入口及仍在生产使用的事实适配入口追可达路径。每条规则都应先在 R32 源码上命中指定行，再在 R33 上转绿。

| P1 | AST / 词法规则与唯一出口 | 必须配套的行为断言 |
|---|---|---|
| **1** | 事实函数禁止接 `root`、可选 `session`、裸 `reader`，禁止调用 `open/read_*/exists/is_file/glob` 及读盘版 store/registry helper；注册块只能由 `session.verified_snapshot` 提供。命中 [review_checks.py:490](F:/codist/src/codist/review_checks.py:490) 和 [review_checks.py:1533](F:/codist/src/codist/review_checks.py:1533)。 | 合法围栏内删 `req_refs` 必阻断；计划首读成功后移走文件，结果仍采用首读计划。另从 `arch_candidates(root)` 验坏图纸投影。 |
| **2** | 执行重放取得材料证明只能走一处核验器。禁止摘录分支返回“已验”结果、禁止 `if up_snaps` 控制是否比对。前驱 `.raw` 读取只能接收元数据核验成功后构造的凭据；检查该凭据的唯一构造点和所有读点。命中 [review_checks.py:1292](F:/codist/src/codist/review_checks.py:1292)、[review_checks.py:1329](F:/codist/src/codist/review_checks.py:1329)、[doc_delta.py:309](F:/codist/src/codist/doc_delta.py:309)。 | `root + 旧摘录 + 等价转义的新字节` 必 stale；缺 `upstream_materials` 加缺 `.raw` 必先报材料错误，`.raw` 调用数为 0。 |
| **4** | 原始 `prior_chain` 只有入站归并器可枚举或索引；其他函数只能收已归并表。节点缓存只有一个写者，禁止直接前报和链节点分别调用核验器。命中 [review_checks.py:1462](F:/codist/src/codist/review_checks.py:1462)、[review_checks.py:1516](F:/codist/src/codist/review_checks.py:1516)、[doc_delta.py:326](F:/codist/src/codist/doc_delta.py:326)。 | 链侧独有错误 raw/facts 必进入核验；分别送 `True`、`1.0`、`"1"`、越界键，包括不会被遍历到的版本，全部零派发。 |
| **9** | 删除返回 `bytes \| None` 的便捷出口。禁止对读结果取 `[1]`、丢弃错误态、先 `is_file()` 再读，以及用 `except OSError` 返回缺件。唯一物理读点把具体异常映射成三态。命中 [doc_snapshot.py:269](F:/codist/src/codist/doc_snapshot.py:269)、[doc_snapshot.py:276](F:/codist/src/codist/doc_snapshot.py:276)、[doc_snapshot.py:349](F:/codist/src/codist/doc_snapshot.py:349)。 | 同一路径分别模拟不存在、是目录、无权限；后两者有阻断 finding，且 `missing_snapshot=False`。 |
| **10** | 只有操作工厂可建会话；只有会话的事件提供者可取已验账本，注册表按规范路径缓存；每版节点结果无条件记忆。禁用绕过缓存的旧 helper，禁止仅成功才入缓存。命中 [review_store.py:243](F:/codist/src/codist/review_store.py:243)、[review_store.py:341](F:/codist/src/codist/review_store.py:341)、[review_checks.py:1512](F:/codist/src/codist/review_checks.py:1512)。 | 从真实入口统计所有实际打开的材料路径、宿主 reader 路径和账本核验次数，含失败尝试；首读后改变数据源，计数与 stage 必来自同一份事件。 |

这组规则不对全仓搜索 `exists()` 就判错。测试夹具、独立旧入口、账本自己的符号链接防护均有合法用途；`Path` 的纯路径运算也合法。对混合文件按可达函数检查，对 `doc_delta`、`doc_facts` 整模块检查。`Path.read_bytes → Path.open` 只算一次物理打开；另数宿主 reader 的调用。AST 能封住已知出口，实际读次、异常传播和拒绝顺序仍须用反例证明。[test_doc_review_run.py:5661](F:/codist/tests/test_doc_review_run.py:5661) · [report-r32.md:91](F:/codist/dispatch/DRW-0056/T02/report-r32.md:91) · [ratchet_inputs.py:59](F:/codist/src/codist/ratchet_inputs.py:59)

## 5. 十项最小结构修法

| 项 | 结构修法 |
|---|---|
| **P1-1** | 事实函数只消费会话已验视图；用首读的计划状态选分支，ARCH 核注册内容哈希，图纸核同一事件的 `json_hash` 与 `drawing_hash`。[review_checks.py:557](F:/codist/src/codist/review_checks.py:557) · [review_store.py:455](F:/codist/src/codist/review_store.py:455) |
| **P1-2** | **删除 `upstream_excerpts` 的验证提前返回**，保留摘录作为题面输入；有 root 就逐件核对字节，无 root 的离线重建保留原用途，需授予整件证明时须提供等价的受信内存材料。前驱在读 `.raw` 前先核宿主 SHA、三方身份、材料清单形状、pin 和报告映射。[review_checks.py:1292](F:/codist/src/codist/review_checks.py:1292) · [doc_delta.py:298](F:/codist/src/codist/doc_delta.py:298) · [test_doc_review_run.py:1096](F:/codist/tests/test_doc_review_run.py:1096) |
| **P1-4** | **在输入归一化层做 `prior_chain` 合并**，纯归并器放 `doc_delta`，编排入口在任何节点核验及缓存查询前调用；先验整表键及节点身份，再合并单侧字段、拒绝双侧矛盾，最后每版仅验一次。[review_checks.py:1470](F:/codist/src/codist/review_checks.py:1470) · [T02-ROOT-CAUSE-AND-PLAN.md:172](F:/codist/dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md:172) |
| **P1-9** | **`read_once` 保留三态，不改成让调用方各自捕异常**；直接读，缓存 `Ok(bytes) / Missing / IoFault(detail)`，只在 reader 适配器内将文件不存在或映射缺键归为 `Missing`，消费端必须穷尽处理。[doc_snapshot.py:263](F:/codist/src/codist/doc_snapshot.py:263) · [doc_delta.py:318](F:/codist/src/codist/doc_delta.py:318) |
| **P1-10** | 以一次操作拥有材料缓存、各注册表的一次解析、同一已验事件视图和每版节点的成功／缺件／错误结果；所有宿主文件读取也经该操作，独立来源的同名路径须先核来源绑定。[review_model.py:522](F:/codist/src/codist/review_model.py:522) · [doc_delta.py:260](F:/codist/src/codist/doc_delta.py:260) |
| **P2-5** | 冻结计划先走严格字段解码，再与重算值相比；预算、片号、行号、字节边界和 `pair_shard` 值都核整数类型及范围，`True`、`1.0` 均在传输前拒绝。[doc_review.py:278](F:/codist/src/codist/doc_review.py:278) · [doc_review.py:313](F:/codist/src/codist/doc_review.py:313) |
| **P2-7** | 首读与命中共用“取基础快照 → 核全部 binding → 按材料角色建立受信索引”一步；绑定失败不写升级状态，调用方的坏 binding 也不污染基础快照缓存。[doc_snapshot.py:294](F:/codist/src/codist/doc_snapshot.py:294) · [doc_snapshot.py:335](F:/codist/src/codist/doc_snapshot.py:335) · [doc_snapshot.py:352](F:/codist/src/codist/doc_snapshot.py:352) |
| **P2-12** | 从能通过的合法 baseline 报告、receipt 和 mode 出发，只换入另一版真实 exec 并同步其真实宿主摘要，断言具体 finding 路径、`.raw` 零读取、零派发；AC-235/c4 的正式文件前后字节由 T03 真实发布入口验。[test_doc_review_run.py:5745](F:/codist/tests/test_doc_review_run.py:5745) · [doc_delta.py:295](F:/codist/src/codist/doc_delta.py:295) · [DRW-0056.md:608](F:/codist/drawings/DRW-0056.md:608) |
| **P2-13** | 合并 store 的重复注册表读取与注册核验，再按正常语句展开新模块；同一验收同时量 `splitlines()`、语句分号和嵌套条件表达式，`review_store≤1202`。[review_store.py:327](F:/codist/src/codist/review_store.py:327) · [T02-decision-a.md:45](F:/codist/dispatch/M10/T02-decision-a.md:45) |
| **P2-14** | 把已验历史注册截点、节点、正文索引和 pin map 从外层传入证明器，抽出里程碑纯函数，对含局部 import 的生产图检查强连通分量。[doc_delta.py:147](F:/codist/src/codist/doc_delta.py:147) · [arch_layers.py:304](F:/codist/src/codist/arch_layers.py:304) |

P3-6 同轮可收。PRD 原始 SHA 始终用原字节；坏 JSON 的异常详情用旧 `read_text` 的通用换行视图生成，并锁定完整 `StoreError.detail`。[review_store.py:375](F:/codist/src/codist/review_store.py:375) · [astra-r32.md:22](F:/codist/dispatch/DRW-0056/T02/astra-r32.md:22)

## 6. 收敛判断

**R32 点名的五种 P1 反例可以在 R33 一轮清掉。按“从真实入口到物理文件，同一路径最多读一次”的完整口径，只扩一个 service 模块，不能承诺 P0/P1=0。** 有一个已经落在本仓真实数据上的反例。

账本 seq 1664、1665 都是针对 `ARCH-0001 rev69` 的 `arch.module.provisional`。`verified_events()` 对每条事件分别调用 `provisional_arch_inputs`，后者每次都读注册快照。两条事件对应同一个 `arch/ARCH-0001.rev69.md`。所以即使 T02 只调用**一次** `verified_events()`，这份 ARCH 也会被物理读取**至少两次**。`ratchet_inputs.py` 不在 T02 写集内。只统计账本 API 次数，或者从计数器里排除 ARCH，都不能关闭这条反例。[current.jsonl:1640](F:/codist/ledger/current.jsonl:1640) · [current.jsonl:1664](F:/codist/ledger/current.jsonl:1664) · [current.jsonl:1665](F:/codist/ledger/current.jsonl:1665) · [ratchet_inputs.py:134](F:/codist/src/codist/ratchet_inputs.py:134) · [ratchet_inputs.py:239](F:/codist/src/codist/ratchet_inputs.py:239) · [ratchet_inputs.py:214](F:/codist/src/codist/ratchet_inputs.py:214)

**第二轮的触发条件**是 R33 的全路径计数仍命中这条下游读链。应把触发收据交给账本读取器属主，由其提供可共享的操作级 ARCH 字节读取接缝，再用同一夹具复验。若属主在 R33 验收前已交付该接缝，可以同轮复验。另一项独立前置是 ARCH 模块登记：`arch check` 只从机器块 `modules` 建 known 集合，三个 service 模块须由获授权的督导按现有层和 `target_state` 登记、重钉；provisional 事件单独不能使检查转绿。[DRW-0056.md:450](F:/codist/drawings/DRW-0056.md:450) · [arch_layers.py:381](F:/codist/src/codist/arch_layers.py:381) · [blocked-r32.md:17](F:/codist/dispatch/DRW-0056/T02/blocked-r32.md:17)

另有两个**现在就该写进 R33 红例**的 R34 风险。

- **失败的绑定会升级缓存。** 先无 SHA 加载归档，再传“正确 SHA + 错误 path”。当前代码先把缓存写成 `raw_trusted=True`，随后才因 path 不符拒绝。第三次无绑定查询能看到前一次失败留下的升级。只测“先无 SHA、后正确 SHA”抓不到它。[doc_snapshot.py:294](F:/codist/src/codist/doc_snapshot.py:294) · [test_doc_review_run.py:5626](F:/codist/tests/test_doc_review_run.py:5626)
- **只调整前驱入口的核验顺序，独立重放仍会先触碰 `.raw`。** `verify_document_receipt` 在 1358 行读 snapshot，到 1372 行才比 exec 的材料清单，exec 与 receipt 的完整对账还在后面的分片核验中。两个入口要共用同一个元数据核验出口。[review_checks.py:1358](F:/codist/src/codist/review_checks.py:1358) · [review_checks.py:1372](F:/codist/src/codist/review_checks.py:1372) · [review_checks.py:1248](F:/codist/src/codist/review_checks.py:1248)

本次只读，未改文件、未运行测试。行数已用 Python 与 PowerShell 复量。普通工作树 `git diff` 在此环境报错，改用 index blob 对当前文件执行 `git diff --no-index`；测试文件的 index 基线仅 2,068 行，不能据此证明 R31→R32 没有其他删改。29/29 是施工方记录。[report-r32.md:11](F:/codist/dispatch/DRW-0056/T02/report-r32.md:11) · [astra-r32.md:34](F:/codist/dispatch/DRW-0056/T02/astra-r32.md:34)

## R33 施工清单

以下是给施工方的验收命令。PowerShell 中 `$p` 指向已选 Python ≥3.12，`$env:PYTHONPATH='src'`，`$d='tests.test_doc_review_run.DocReviewRun'`。带 **新增** 的方法放在现有测试文件。范围沿用图纸对照表：T02 覆盖事实、重放和 S4，T03 接正式发布，M2 评估器及历史回填留原归属。[DRW-0056.md:29](F:/codist/drawings/DRW-0056.md:29)

1. **督导先办 rev3 与 ARCH 登记**，核对 `doc_facts` 的交付物、`created/writes`、三个模块的 service 归属及原 `C-01..04`，验收 `& $p -m codist.drawing check drawings/DRW-0056.md --root .` 和 `& $p -m codist.arch check arch/ARCH-0001.md --root .`。
2. **先落结构红灯和全路径计数红灯**，在 R32 留下五类违规位置及双 provisional 的同路径读次，验收 `& $p -m unittest "$d.test_document_fact_boundaries" "$d.test_operation_reads_with_provisional_history"`（均新增，此步预期红）。
3. **建立唯一操作会话并接入 store/model 的纯核心**，用同一注册表、事件视图和计划首读结果生成版本、stage 与影响面，验收 `& $p -m unittest "$d.test_pin_snapshot_read_once" "$d.test_axes_and_registry_share_operation_view"`（后者新增）。
4. **迁出事实派生并删除旧读盘分支**，从文档入口及原 `arch_candidates` 入口各送一份坏材料，再验证计划首读后移走的结果，验收 `& $p -m unittest "$d.test_verified_machine_facts_on_all_entries"`（新增）。
5. **先归并全部前驱声明，再由唯一入口缓存每版核验结果**，覆盖非法键、单侧字段、双侧冲突和缺件仅验一次，验收 `& $p -m unittest "$d.test_conflicting_same_rev_prior_bindings_rejected" "$d.test_merged_prior_outcomes_are_cached"`（后者新增）。
6. **让前驱和独立重放共用材料清单与身份预检**，补齐旧摘录换字节、缺清单缺 raw、合法 mode 换 exec 三个反例，验收 `& $p -m unittest "$d.test_exec_binds_upstream_material_raw_sha256" "$d.test_missing_raw_does_not_mask_exec_conflict_or_io_error"`。
7. **穷尽三态并统一首次与命中后的绑定升级**，覆盖目录、权限失败、PRD 两种加载顺序及失败绑定不污染缓存，验收 `& $p -m unittest "$d.test_snapshot_outcomes_and_binding_order"`（新增）。
8. **切断三条指向 `milestones` 的评审依赖并去掉证明端读取能力**，验收含局部 import 的强连通分量及真实历史跨跳行为，命令 `& $p -m unittest "$d.test_document_fact_boundaries" "$d.test_delta_middle_hop_changed_slice_only" "$d.test_delta_equivalent_repin_with_valid_task_traces"`。
9. **严格解码冻结计划、恢复 PRD 错误详情并按正常排版复量**，验收 `& $p -m unittest "$d.test_incomplete_shard_plan_and_fallback_error_code" "$d.test_document_module_budgets_and_diagnostics"`（后者新增，含 1,202 行上限）。
10. **按合同取收据并做独立只读复审**，施工方执行 `& $p -m unittest tests.test_doc_review_run tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`、`& $p -m codist.arch check arch/ARCH-0001.md --root .` 和 `git diff --check`；全路径计数若仍命中第 6 节的读链，随收据提出上游 repair，保留红灯。