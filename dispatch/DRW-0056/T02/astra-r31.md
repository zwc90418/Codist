verdict: fail

**R30 关闭了 R28 的非法任务 pin 误派和空继承集合下的预算冲突误派，但单一受信快照管线尚未成立。** 两个阻断反例都走到了生产入口：一是同一操作先验过 PRD，随后却从第二份字节算出错误的遗漏项，仍返回 `ok=True`；二是宿主受信 `exec` SHA 完全相同，历史上游 AC 的原文仍可被替换，使本应重审的 T01 变成 `inherited`。

### P0–P3 问题

**P0**　未发现。

**P1**

1. **机器事实绕过快照。** 对已注册 rev1 的 PRD baseline，探针计得同一 PRD 一次 `read_bytes`、一次 `read_text`，计划文件也读了两次。只让第二次 PRD 读取缺少 REQ-01，候选和已验字节仍含 REQ-01，入口却返回 `ok=True`、零 finding，并将 REQ-01 列入 `omissions`。另一个探针中，`_latest_drawings` 接受了与账本 `json_hash` 不符的投影，改变了 PRD 影响面。应在算 axes 前建立操作级快照，让 axes、遗漏项、影响面和最新图纸都消费同一份已验字节，计数测试同时拦截两种读取 API。[入口与机器事实](F:/codist/src/codist/review_checks.py:1916) · [PRD 取数](F:/codist/src/codist/review_checks.py:606) · [图纸取数](F:/codist/src/codist/review_checks.py:549) · [现有计数范围](F:/codist/tests/test_doc_review_run.py:5538)
2. **历史上游整件原文没有绑定到受信 exec。** 只改变新 PRD 中关联 AC 的等价转义，T01 正确进入 `delta_current`。再让历史 PRD 的同一处采用该拼写，并更新前报自报的 `input.materials` SHA，保持宿主 exec SHA、答卷和已展示行原样，结果变为 `ok=True`、零 finding、T01 继承。受信题面绑定了材料路径和摘录，exec 没有绑定上游整件 SHA。应把上游 `kind/id/rev/path/raw_sha256` 清单或其摘要纳入宿主 exec。历史包缺少等价受信绑定时，依赖该原文拼写的键应落 `prior_evidence_unverifiable`。[exec 字段](F:/codist/src/codist/doc_review.py:383) · [题面字段](F:/codist/src/codist/doc_review.py:183) · [重放材料核对](F:/codist/src/codist/review_checks.py:1322) · [上游对象比较](F:/codist/src/codist/review_checks.py:1723)
3. **缺 `.raw` 会掩盖已经可判定的 exec 身份冲突。** 给 rev1 前报绑定一份 SHA 验真成功、`exec.artifact` 明确属于 rev2 的执行包。`.raw` 存在时得到 `stale`、零派题；仅移除 `.raw`，相同输入就得到 `ok=True`、`missing_snapshot=True`，传输桩收到 T02。应在读取 `.raw` 前核对 exec、receipt、前报三者的 artifact 身份、SHA 和长度，再处理缺件。另需区分 `FileNotFoundError` 和一般 I/O 故障，探针中的 `PermissionError` 目前也被降为缺件。[提前返回](F:/codist/src/codist/review_checks.py:1768) · [过晚的 exec 身份核对](F:/codist/src/codist/review_checks.py:1265)
4. **同版前驱的冲突绑定被节点缓存跳过。** 同时给出有效的 rev1 `prior_report`，以及 `prior_chain[1]` 中相同报告但不同的 `trusted_exec_sha256`，实得 `ok=True`、零 finding、T01 继承。直接前报先按 rev 入缓存，随后 `base_rev not in node_cache` 跳过了第二份绑定。应先核对两个入口对同一身份声明的原文 SHA、exec SHA 和报告绑定，一致才复用节点，矛盾即 `stale`。[前驱缓存与复用](F:/codist/src/codist/review_checks.py:1897)

**P2**

1. **不完整的冻结计划仍能派题。** 保留 `shard_plan`，只删除 `pair_shard`。空继承集合下传输桩仍收到 T02；有继承集合的对照甚至整轮通过。`_plan_matches` 显式接受缺字段。应要求已提交计划包含完整的键分配并与重算结果一致；整份计划缺省时才重建。[计划匹配](F:/codist/src/codist/doc_review.py:411)
2. **`review_store` 的旧接口存在可复现的兼容回归。** 对仅用 CR 换行的已注册 ARCH，旧 `registered_content_hash` 返回正确摘要，旧 `registered_upstream_pins` 返回 pin；R30 两者均报 `E_FIELD_MISSING`。旧 `read_text` 做通用换行转换，新 `raw.decode()` 把裸 CR 交给要求 LF 的围栏解析器。`read_registered` 的四字段返回在该对照中保持一致。另对仅注册表登记的损坏 PRD JSON，新旧错误码、路径相同，`detail` 已变。应保留原始字节算 SHA，仅在 ARCH 机器块解析视图恢复旧换行语义，并锁定旧错误契约。[内容校验](F:/codist/src/codist/review_store.py:398) · [上游解析](F:/codist/src/codist/review_store.py:758) · [围栏规则](F:/codist/src/codist/arch_schema.py:34) · [PRD 错误](F:/codist/src/codist/review_store.py:378)
3. **`_SnapStore` 的结果依赖调用顺序，且会合并非法身份。** 同一图纸先无 raw SHA 加载，再提供正确受信 SHA，缓存命中仍返回 `tinfo=None`、零 finding；用新 store 携同一 SHA 首读则有索引。另测 `rev=True`、`1.9`、`"1"` 均命中 rev1。应在构造缓存键前严格验证 revision；新到的受信 SHA 与已缓存字节匹配时，可从这些字节建立索引，无需重读。正常任务 pin `2.0` 在更早的入口已被拒绝。[缓存键与命中](F:/codist/src/codist/review_checks.py:1442) · [图纸索引条件](F:/codist/src/codist/review_checks.py:1475)
4. **两份“固定旧收据”仍由当前实现现场改写。** `current` 用例手移 T01 到 `delta_current`，`inherited` 用例手造继承行；共用 helper 随后删改新包字段并重算“受信”SHA。后续确实执行了重放。作为独立对照，我在内存中用 `93d35d70` 的生产和分流代码生成旧包，R30 能重放其中的旧 `inherited`，下一版也正确给出 `prior_chain_changed_intermediate`。仓内仍需固定由对应旧实现直接产出的两类完整包、宿主 SHA、作者和祖先包，尤其是旧窗口策略实际派过该键的 `current` 正例。[改写 current](F:/codist/tests/test_doc_review_run.py:5725) · [改写 inherited](F:/codist/tests/test_doc_review_run.py:5785) · [重算 SHA](F:/codist/tests/test_doc_review_run.py:5680)

**P3**　公开入口收到 `{"ok": false}` 且无 finding 时，默认错误码 `E_RUBRIC_FACTS_UNREADABLE` 不在 `review_schema.finding` 的闭集内，实测抛 `ValueError`。这条路径传输为零，但调用方拿不到本地失败结果。改用已登记的默认码，补一条最小失败输入断言。[失败回退](F:/codist/src/codist/doc_review.py:422) · [错误码闭集](F:/codist/src/codist/review_schema.py:31)

### R28 九项对照

| R28 项 | R31 判定 |
|---|---|
| P1-1 上游 REQ 依赖 | **原反例关闭，受信历史仍有缺口。** 来源固定时，关联 AC／术语的原文变化会触发重审；改写历史材料绑定仍可误继承，见 P1 第 2 条。[AC 正例](F:/codist/tests/test_doc_review_run.py:4115) |
| P1-2 非法任务 pin | **关闭。** `2.0` 与已变 T02 并存时输入报 `stale`。有 finding 的 `ok=False` 在执行器前截停，零 `_execute_shards`、零传输、零尝试、零对外 `ASSIGNED_KEYS`。[入口门](F:/codist/src/codist/doc_review.py:449) · [组合反例](F:/codist/tests/test_doc_review_run.py:5625) |
| P1-3 同一份已验字节 | **未关闭。** 正常图纸路径的 pin 展开、展示和 `_replay_upstream_lines` 已共享 store；机器事实旁路和历史整件 SHA 缺口均有入口反例。[重放入口](F:/codist/src/codist/review_checks.py:1318) |
| P1-4 无 schema 旧投影 | **关闭。** 直接图纸 JSON 候选被拒，跨图投影不能提供可继承的原文区间。[候选门](F:/codist/src/codist/review_checks.py:1881) · [历史投影用例](F:/codist/tests/test_doc_review_run.py:3982) |
| P1-5 缺直接前驱 | **原反例关闭，冲突处理未关闭。** 缺归档时，已验直接前驱可使 T01 继承、T02 实派；无可用前驱时两项均 `missing`。复用要求注册身份与内容、pin、宿主 exec SHA、原文 SHA／长度及执行重放均通过。同版双入口冲突仍被跳过。[有无前驱对照](F:/codist/tests/test_doc_review_run.py:3934) |
| P1-6 历史策略 | **生产分支已修，固定收据未交齐。** 前驱入口先验宿主 SHA，缺 `delta_policy` 走旧分支，未知值被拒。历史 `inherited` 已按 `is_s4` 分流，本轮从真正作答祖先重新按 S4 判断。[历史策略](F:/codist/src/codist/review_checks.py:1792) · [历史继承边](F:/codist/src/codist/review_checks.py:1814) |
| P2-1 `.raw` 缺失与篡改 | **原反例关闭，组合反例未关闭。** 显式传 raw 与省略 raw 两组，均实测只读一次；单独缺文件为 `missing_snapshot`，字节不符为 `stale`。缺文件叠加错版 exec 仍误派。[快照读取](F:/codist/src/codist/review_checks.py:1773) |
| P2-2 删计划换预算 | **预算反例关闭，残缺计划未关闭。** 完整 delta 计划预算不符时，空／非空继承集合均零传输，只报 `/input/shard_plan`。只删 `pair_shard` 仍可派题。[预算对照](F:/codist/tests/test_doc_review_run.py:5653) |
| P3 负例回放收据 | **关闭。** 错版归档和缺归档两例都锁定重放失败、缺失任务键、finding 码及 `/coverage/tasks` 路径。[错版归档](F:/codist/tests/test_doc_review_run.py:5358) · [缺归档](F:/codist/tests/test_doc_review_run.py:5373) |

S4 改判表中，`alpha"},` 跨对象逗号仍为不可核，等价转义、代理对、数组重数和宽引文的原有断言仍在。点名的四条里，逗号、任务 pin `2.0`、旧投影保持关闭；上游 AC 的对象比较正确，历史来源绑定仍可改变结果。[S4 批准](F:/codist/dispatch/M10/approval-s4.md) · [逗号负例](F:/codist/tests/test_doc_review_run.py:5171)

本轮只读，探针使用内存制品、账本和传输桩，未调用外部评审。独立复量为 `review_checks.py` **1933/1937**、`doc_review.py` **495/500**、`review_store.py` **1202/1293**，测试文件 **5854 行、23 项**。**23/23、159/159、`git diff --check` 退出 0** 引用督导收据；本轮未运行测试套件，当前环境也未能独立取得工作树模式的 `diff --check` 退出码。[R30 收据](F:/codist/dispatch/DRW-0056/T02/report-r30.md)