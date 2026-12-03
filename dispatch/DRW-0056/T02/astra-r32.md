**R32 总判为 fail。** R31 的错版 exec 已在读取 `.raw` 前被拦截，原来的“改历史 PRD 字节并同步改报告 SHA”反例也会被拒绝。但带预先计算摘录的重放仍可漏验磁盘字节，前驱归档的 `PermissionError` 仍可被吞掉，一次操作也仍可能对同一路径取两次事实。未发现 P0。已知的 ARCH 登记阻塞未计入判定。

| 等级 | 核查项 |
|---|---|
| P1 | 1、2、4、9、10 |
| P2 | 5、7、12、13、14 |
| P3 | 6 |
| pass | 3、8、11 |

### 逐项核查

1. **fail · P1 — 机器事实仍有旁路。** PRD delta 计算组件影响面时，`_arch_block` 虽从会话取得字节，却只解析 ARCH 围栏，未核对注册内容哈希。给已注册 ARCH 删掉一个组件的 `req_refs`，保留合法机器块，即可缩小 `impact.arch`。此外，计划首读成功后若文件被移走，后面的 `exists()` 会让已读计划失效，直接产出空 `impact`。`_latest_drawings` 在本入口确实同时核对原始字节 `json_hash` 和账本 `drawing_hash`，但无 `session` 的调用会跳过校验。最小修法是让影响面使用已验注册快照，按首读状态选择计划分支，并在 `_latest_drawings` 内始终校验投影。[ARCH 取数](F:/codist/src/codist/review_checks.py:489) · [组件影响面](F:/codist/src/codist/review_checks.py:701) · [计划二次探测](F:/codist/src/codist/review_checks.py:1533) · [图纸校验条件](F:/codist/src/codist/review_checks.py:557) · [双摘要核对](F:/codist/src/codist/review_store.py:455)

2. **fail · P1 — 上游整件绑定只在部分重放路径成立。** 正常生成的 exec 含排序后的七字段 `upstream_materials`，其字节进入 exec SHA。完整前驱重放也会拒绝 R31 的原反例。剩余反例是保留原报告、宿主 SHA 和旧摘录，仅将磁盘 PRD 改为同 `prd_hash` 的等价转义，再同时传入 `root` 与 `upstream_excerpts`。摘录分支提前返回空 `up_snaps`，整件 SHA、长度和内容哈希比较全部跳过。另一个组合是旧 exec 缺 `upstream_materials` 且 `.raw` 缺失，前驱在检查必填材料前就返回 `missing_snapshot`。最小修法是在 `.raw` 缺件分支前检查 exec 材料形状、pin 与报告映射；带 `root` 的重放始终用会话核对整件，摘录只用于重建题面。[生成清单](F:/codist/src/codist/review_checks.py:1545) · [exec 摘要](F:/codist/src/codist/doc_review.py:249) · [摘录提前返回](F:/codist/src/codist/review_checks.py:1292) · [跳过整件比较](F:/codist/src/codist/review_checks.py:1329) · [前驱提前返回](F:/codist/src/codist/doc_delta.py:298) · [原反例断言](F:/codist/tests/test_doc_review_run.py:5714)

3. **pass — R31 P1-3 的执行顺序已修正。** `_verify_prior_node` 先验 receipt、exec 和宿主 SHA，再对账三方 artifact、snapshot SHA／长度及显式 raw，最后才调用 `reader(snap_p)`。此处只有 `FileNotFoundError`、`KeyError` 返回缺件；`.raw` 的 `PermissionError` 进入阻断 finding。归档读取的另一个错误出口见第 9 项。[摘要与身份核对](F:/codist/src/codist/doc_delta.py:296) · [读取与异常分流](F:/codist/src/codist/doc_delta.py:309)

4. **fail · P1 — 同版前驱尚未真正归并。** 两边都给出报告和不同 exec SHA 的原反例已拦。若直接前报省略显式 raw，而 `prior_chain[1]` 给出与报告 SHA 冲突的 raw，比较器会跳过该字段；随后只用直接前报验节点并按 rev 入缓存，链侧独有的矛盾字节不再被验。链键也没有整表严格校验，`True` 可命中整数键 `1`，`"1"` 可被忽略。最小修法是先校验所有链键，再合并单侧提供的字段、拒绝双侧冲突，最后只验证一次合并节点。[归并条件](F:/codist/src/codist/review_checks.py:1462) · [验证与入缓存](F:/codist/src/codist/review_checks.py:1510) · [严格键要求](F:/codist/dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md:171)

5. **fail · P2 — 缺 `pair_shard` 已拒，逐项比较仍漏类型。** 对本应分到第 1 片的键，把值 `1` 改成 `True` 或 `1.0`。字段仍是 Mapping，Python 字典相等比较也成立，计划会通过并进入执行。`body_shards` 中的数值字段有相同问题。最小修法是先严格校验分片编号、边界和预算的整数类型，再比较重算值，保留现有缺字段零传输断言。[计划比较](F:/codist/src/codist/doc_review.py:278) · [执行分支](F:/codist/src/codist/doc_review.py:313) · [缺字段断言](F:/codist/tests/test_doc_review_run.py:5829)

6. **fail · P3 — 原始 SHA 和 ARCH 裸 CR 已修，损坏 PRD 的 `detail` 尚有差异。** `read_registered_bytes` 对原始字节算 SHA，两处 ARCH 解析都恢复了换行归一。PRD 错误文案的外层模板也已恢复，但旧实现的 `read_text()` 会先转换换行。对坏 JSON `b'{\r?'`，旧错误位置是 `line 2 column 1`，当前是 `line 1 column 3`；该位置会写入 `StoreError.detail`。最小修法是在 PRD 解析失败时用旧换行视图生成诊断，并对完整 `detail` 加断言。[PRD 诊断](F:/codist/src/codist/review_store.py:375) · [ARCH 内容解析](F:/codist/src/codist/review_store.py:398) · [ARCH pin 解析](F:/codist/src/codist/review_store.py:807) · [原始 SHA](F:/codist/src/codist/review_store.py:940)

7. **fail · P2 — 常见非法 rev 已拒，`tinfo` 仍依赖调用顺序。** `True`、`1.9`、`"1"` 和小于 1 的版本在建缓存键前被拒；图纸“先无 SHA、后给正确 SHA”的指定路径已补建。反例是 `role="doc"` 的 PRD：首次就传正确 `raw_sha256`，得到 `tinfo=None, raw_trusted=False`；先无绑定加载，再提供同一 SHA，缓存命中分支却会补建索引并置 `True`。同一材料与最终绑定产生不同证明状态。最小修法是让首次装载和缓存命中共用“先验绑定、再升级索引”的逻辑。[rev 校验及缓存升级](F:/codist/src/codist/doc_snapshot.py:286) · [PRD 首读返回值](F:/codist/src/codist/doc_snapshot.py:347) · [现有图纸顺序用例](F:/codist/tests/test_doc_review_run.py:5621)

8. **pass — 入口兜底码属于闭集。** `ok=False` 且 findings 为空时，未登记的 code 回落到 `E_FIELD_MISSING`。测试对空码和两种未知码均断言返回失败对象及准确错误码。[入口](F:/codist/src/codist/doc_review.py:289) · [错误码闭集](F:/codist/src/codist/review_schema.py:31) · [断言](F:/codist/tests/test_doc_review_run.py:5852)

9. **fail · P1 — 仍有调用方丢弃 I/O 状态。** 有效前报、receipt、exec 和 `.raw` 均可读，仅让 `drawings/archive/<id>.rev<n>.md` 抛 `PermissionError`。`_verify_prior_node` 调用的 `store.read_bytes()` 只取三态结果中的字节，将错误变成 `None`，于是跳过归档一致性核对。另将预期文件路径设为目录，`read_once` 的 `is_file()` 会直接记 `missing`；PRD 分支也可据此清掉内层 findings。普通文件存在且摘要冲突时，PRD 和 milestones 的 stale 现已能传播。最小修法是直接尝试读取，仅将 `FileNotFoundError` 记缺件，并让归档及 PRD 分支消费原始三态。[三态被压成 `None`](F:/codist/src/codist/doc_snapshot.py:269) · [前驱归档消费点](F:/codist/src/codist/doc_delta.py:318) · [PRD 错误过滤](F:/codist/src/codist/doc_snapshot.py:348) · [milestones 错误传播](F:/codist/src/codist/doc_snapshot.py:342)

10. **fail · P1 — 一次 `document_receipt_inputs` 仍可重复读取同一路径。** 正常加载已注册 ARCH 时，读取版本列表和读取注册条目会分别对同一 `arch/REGISTRY.json` 调用 `read_text`。三轴也分别为事件计数与 `stage` 获取账本，期间新增事件即可造成两项证据来自不同时间点。即使只算前报材料，给出一致的直接前报与同版链节点，令 `.raw` 缺失，第一次核验的空结果不会入 `node_cache`；随后会经同一 reader 重读 receipt 和 exec。最小修法是按操作复用注册表和已验事件视图，并缓存前驱验证的成功、缺件与错误结果。现有计数测试只监视选定的制品路径。[注册表首读](F:/codist/src/codist/review_store.py:243) · [注册条目再读](F:/codist/src/codist/review_store.py:341) · [三轴两次取账本](F:/codist/src/codist/review_model.py:513) · [前驱二次核验](F:/codist/src/codist/review_checks.py:1512) · [计数范围](F:/codist/tests/test_doc_review_run.py:5653)

11. **pass — 点名的 S4 改判及保留项均有实质断言。** 等价转义和代理对双向断言 `changed`；数组重数检查直接变化及中间跳；宽引文区分对象内连续命中与跨字段变化；`alpha"},` 越过对象边界进入不可核。任务 pin `2.0`、无 `schema` 旧投影、U+2028 外部位移、合法换钉均保留。预算用例先证明分片数确实不同，再比较三类分流及 T01/T02 的实际派发。[转义与代理对](F:/codist/tests/test_doc_review_run.py:3471) · [数组重数](F:/codist/tests/test_doc_review_run.py:2528) · [宽引文](F:/codist/tests/test_doc_review_run.py:2837) · [跨对象逗号](F:/codist/tests/test_doc_review_run.py:3712) · [浮点 pin](F:/codist/tests/test_doc_review_run.py:4064) · [旧投影](F:/codist/tests/test_doc_review_run.py:3985) · [位移与换钉](F:/codist/tests/test_doc_review_run.py:5126) · [预算与派发](F:/codist/tests/test_doc_review_run.py:5404)

12. **fail · P2 — 有新增负例可以因错误原因通过。** “错版 exec + 缺 `.raw`”用例将 rev2 **delta** 报告的 artifact 改指 rev1，却保留 `mode=delta`。生产代码先因 rev1 应为 baseline 而返回 stale；即使删除三方身份核对，这条测试仍可全绿。最小修法是保持报告、receipt、mode 全部合法，只换成另一版受信 exec，再断言 finding 路径及 reader 从未触碰 `.raw`。AC-235 四项都在，c1–c3 确实调用消费端；c4 只检查内存 `files`，未证明已有正式文件字节不变，真实发布门仍属 T03。当前源码中两条 legacy 测试及专用 helper 已移除，点名的 S4 断言未见放宽。Git index 的测试文件只有 2068 行，早于 R31 的 5854 行，因此无法独立证明除此以外没有逐行删除。[错误模式夹具](F:/codist/tests/test_doc_review_run.py:5745) · [更早的拒绝点](F:/codist/src/codist/doc_delta.py:294) · [AC-235 消费端断言](F:/codist/tests/test_doc_review_run.py:5963) · [c4 实际边界](F:/codist/tests/test_doc_review_run.py:6021) · [T03 发布门要求](F:/codist/drawings/DRW-0056.md:608) · [R31 基线](F:/codist/dispatch/DRW-0056/T02/astra-r31.md:41)

13. **fail · P2 — 六个行数属实，净增与排版不合约。** Python `splitlines()` 与 PowerShell `Get-Content` 独立复量一致，依题序为 **400、392、364、1549、1219、607**。图纸机器块给 `review_store` 同时规定实测 1202、锚点 1293、净增 ≤0；本轮净增 **17** 行。两个新模块各有 **69 个语句分号**，其中 `VerifiedSnapshot` 的 12 个字段写在一行，JSON 扫描器也在一行内连续解码、更新集合和游标。最小修法是复用重复校验与索引逻辑，按正常语句展开后重新计量，并将 `review_store` 收回 1202 行以内。[机器块](F:/codist/drawings/DRW-0056.md:400) · [禁止压行的裁定](F:/codist/dispatch/M10/T02-decision-a.md:45) · [字段排版](F:/codist/src/codist/doc_snapshot.py:257) · [扫描器](F:/codist/src/codist/doc_snapshot.py:116) · [多层条件表达式](F:/codist/src/codist/doc_delta.py:247)

14. **fail · P2 — 指定的直接边方向正确，但存在生产依赖环，`doc_delta` 也实际读盘。** `doc_review` 没有直接导入 `review_checks`。计入函数内导入后，AST 可追出 `review_checks → doc_review → doc_delta → milestones → review_record_gate → review_checks`；其中 `milestones` 的边是延迟导入。另在历史图纸含未显式钉版的跨图依赖时，`doc_delta._historical_cross_pins` 会自行读取账本，与机器块的“纯内存、不读盘”冲突。最小修法是由会话或编排层提供历史注册事实、正文和 pin，证明模块只消费这些值，并把它使用的里程碑纯函数与注册门依赖解开。[编排导入](F:/codist/src/codist/review_checks.py:13) · [执行器导入](F:/codist/src/codist/doc_review.py:12) · [证明模块导入](F:/codist/src/codist/doc_delta.py:15) · [延迟导入](F:/codist/src/codist/milestones.py:600) · [闭环边](F:/codist/src/codist/review_record_gate.py:43) · [直接读账本](F:/codist/src/codist/doc_delta.py:149) · [机器块](F:/codist/drawings/DRW-0056.md:387)

本次仅做只读源码、AST、词法和 Git 对照，未运行测试套件，未改文件。普通工作树 `git diff` 返回工作树错误，已改用 index blob 与当前文件执行 `git diff --no-index`；施工报告的测试通过数未作为本次实测结果。

**总判：fail**