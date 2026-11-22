**复审不通过。** r2 P1-6 的 `rejected-overengineering` 归类成立：**不应把 `milestone_confirm` 加入无条件放行名单**。本轮仍有可从内联代码直接判定的误放行、误冻结和校验异常。以下仅为静态结论；未调用工具、未运行测试、未改文件或 Git。

**r2 逐项复核**

| r2 项 | 判定 | 依据 |
|---|---|---|
| P1-1 以普通受理冒充 align | 原误放行已修；两参数契约未闭环 | `src/codist/alignment.py:154` 现在只选注册图中的 `kind=align`。但无 `drawings` 时永不清图，`tests/test_alignment_flow.py:564` 已把该行为写成预期。 |
| P1-2 未核对变化覆盖 | **部分修复** | 保留旧认领时，锥外 align 不会清图；删掉旧认领后，`src/codist/alignment.py:162` 仍能把任意 align 当作覆盖证据。 |
| P1-3 无效 `@2` 未全冻 | 原例已修；畸形记录仍有异常路径 | `src/codist/impact_points.py:362` 检查 `problems`；`tests/test_alignment_flow.py:980` 确认夹具确实是非强制 `@2` 且产生 `E_IMPACT_SHAPE`。但门禁调用前仍会解析未经保护的锥字段。 |
| P1-3 之后的 P1-4：grant 跳过 pending | 原例已修 | `src/codist/impact_points.py:385` 先判冲突；命中 grant 不会消掉 `pol`。`tests/test_impact_cone.py:805` 起的改动区分了两个错误码。 |
| P1-5 已收口图跳过非 complete 冻结 | 原例已修 | `src/codist/impact_points.py:370` 对两个常规点位直接冻结，不再取决于 `drawing_closed`。 |
| P1-6 里程碑确认无条件放行 | **驳回原意见** | REQ-98 明定 major 阻塞确认；REQ-153 要求改删版本对过四点位强门；AC-181 c1 的豁免列表没有里程碑确认。设计第 198 行在这一点上不能覆盖已注册 PRD。 |
| P1-7 `if True` 内旧符号漏检 | 原例已修；符号判定未闭环 | `ast.walk` 能找到该定义，但既漏掉其他真实绑定，又把局部同名误当顶层符号。 |
| P2-1 部分对齐后仍冻结全锥模块 | 完整、模块互斥的样例已修 | `tests/test_alignment_flow.py:855` 同时断言 `m1` 放行、`m2` 冻结；缺失一张 pending 图的模块证据时仍会反向误放。 |
| P2-2 历史认领导致普通升版误冻结 | 原例已修 | `src/codist/alignment.py:87` 比较前后版本，`tests/test_alignment_flow.py:1105` 走真实 amend；但读不到前版时不能可靠判断删除。 |
| P2-3 不可哈希 `retires.kind` | 已修 | `src/codist/alignment.py:250` 先判字符串再查闭集；回归包含数组、对象、空值、数字。 |
| P2-4 悬空终端链接被当作已删 | 原例已修 | `src/codist/closure.py:955` 检查原路径的 `is_symlink()`；回归在支持的环境使用真链接，否则使用替身。 |

**P1 — 错误放行或错误收口**

1. **`complete` 被当成了解除 major 的通道。** `src/codist/impact_points.py:379` 在 pending 清空时直接放行 `milestone_close`；`src/codist/impact_points.py:386` 在 `pol` 为空时直接放行常规派工或注册。两处都不要求 `level != "major"`，也不要求命中 REQ-98 的解除通道。有效 `major + complete`、未收口的锥外图、无 grant，即可得到空 hold。**无对齐冲突只应解除对齐门，不应替独立 major 门作出放行决定。**
2. **最新图能自行缩小要证明的覆盖范围。** `src/codist/alignment.py:155` 用最新图的认领与一阶变化求交，而不是用锥钉住的旧、新认领确定义务。若该图因旧版认领一个已删除 REQ 入锥，新版去掉该认领，只新增锥外 align，则 `need_r/need_a` 可同时为空；第 162 行退回全部 align，第 165 行空集包含关系为真。受理无关任务即可清掉整图。二阶任务已不在最新图时也有同样的空集退路。应保留旧侧义务，并要求能关联到该义务的退役或对齐证据。
3. **派工豁免相信调用方的类型，而非被派任务。** `src/codist/arch_impact.py:1315` 仅在 `task_kind is None` 时查注册图；显式传 `task_kind="align"`，普通任务也会在 `src/codist/impact_points.py:355` 提前放行。即使自动查询，`src/codist/arch_impact.py:1278` 也只取 `/` 后的 ID，不核对前缀与 `drawing_id` 一致。唯一判定入口应以同一已注册任务的完整标识确定类型，不能让提示字段授予豁免。
4. **已有 align 可替无关的普通升版取得豁免。** `src/codist/impact_points.py:355` 检查的是候选图里“存在 align”，不是“本次 amend 引入或修改了对齐工作”。上版已有 align，本版原样携带、只新增普通 build 或改变其范围，仍会在缺记录检查前放行；直接传 `reason="align", block=None` 连存在性检查也会跳过。应核对本次修订差集，而不是整图的历史标签。
5. **`absent_symbol` 仍可为真实存在的顶层符号签收。** `src/codist/alignment.py:325` 不识别 `for` 目标。例如模块级 `for old_fn in (replacement,): pass` 执行后仍绑定可调用的 `old_fn`，扫描却返回不存在，`src/codist/closure.py:962` 不产生 gap。这与是否进入 `if` 是两个不同问题；收口需要按 Python 绑定语义检查。
6. **`additive_only` 接受了不在许可清单中的既有条款改动。** `src/codist/alignment.py:300` 允许既有 REQ 的 `source_refs` 任意尾增，也允许其 `acceptance` 尾增一个**早已存在**的 AC。后一例没有新增 REQ、没有新增 AC、没有追加 `cases`，却不产生拒绝理由。应验证新增关联确实对应本次新建条款，而不是把“列表前缀没变”等同于“契约纯增量”。
7. **注册图 JSON 的内容绑定有条件失效。** `src/codist/arch_impact.py:1259` 在事件无 `json_hash`、只有 `drawing_hash` 时，只比较 JSON **自报的** `drawing_hash`，不从读到的内容重算。改动任务 `kind` 或 traces 而保留这个字段，文档仍会进入任务类型和 pending 判定。相比之下，第 1268 行的 Markdown 回退确实重算哈希。对这种事件应验证内容，无法验证则不能授予豁免。
8. **缺少 pending 图文档时，可能错误释放共享模块。** `src/codist/arch_impact.py:1286` 静默略过读不到的图；`src/codist/alignment.py:175` 随后把缺文档视为空模块集。若已对齐图 A 与仍 pending 的图 B 共享 `m`，仅 A 文档可读，第 177 行会从 `rem_m` 删除 `m`，使第三张图对 `m` 的普通派工放行。**未读到 B 的模块表，不是 B 不使用 `m` 的证据。**
9. **缺失前版文档时，删除锥内认领不可见。** `src/codist/alignment.py:89` 在 `prior_block is None` 时只返回候选图现存引用。记录后新建的图曾认领 `REQ-01`，下一版删掉该认领；若前版注册文档无法读取，候选图又没有其他冲突，则第 225 行查不到本次删除，唯一影响面判定会放行。既有图无法取得可信前版时，应报告无法证明差集，而不是按新增图处理。

**P2 — 误冻结、异常和回归证据**

1. **AST 扫描跨越词法作用域。** `src/codist/alignment.py:320` 无差别进入函数和类。顶层 `old_fn` 已删，仅在 `def helper()` 内有同名局部函数，也会阻塞退役；`Other.old_fn` 同样不应证明模块顶层 `old_fn` 存在。应遍历同一作用域里的控制流，只在匹配点分名称时进入相应类体。
2. **畸形锥可在返回约定拒绝码前抛异常。** `src/codist/arch_impact.py:1285` 对 `first_order/second_order` 直接调用 `.get()`；例如 `first_order` 为非空 JSON 数组会抛 `AttributeError`。第 1318 行在调用 `alignment_gate` **之前**求值 `_cone_drawing_docs(...)`，所以已有校验 findings 也不能保护该路径。应先返回无效记录的门禁结果，再为有效 complete 锥加载图纸。
3. **合法 JSON 路径可让收口异常退出。** `src/codist/alignment.py:31` 接受含 NUL 的路径字符串；`src/codist/closure.py:951` 的 `resolve()` 在异常处理之外。该输入能通过 retires 形状检查，随后产生路径异常而非 `E_ALIGN_RETIRE_REQUIRED`。注册应拒绝 NUL，收口也应把路径解析失败转为 gap。
4. **注册和收口用不同基线复核同一个 `additive_only`。** `src/codist/drawing_prd.py:88` 优先取该图过去所钉的 PRD；`src/codist/closure.py:912` 取全局最近较低 PRD。图从 rev1 跳钉 rev3、某条款在 rev2 改动而 rev3 恢复时，注册比较 1→3 可通过，收口比较 2→3 却拒绝。两处应使用同一个可复核的版本对。
5. **两参数 `pending(cone, events)` 不再实现设计第 194 行的语义。** `src/codist/alignment.py:149` 没有 `drawings` 就不会认定任何图已对齐。保守处理比猜类型安全，但 `tests/test_alignment_flow.py:564` 明确表明：同一已受理状态，两参数结果仍 pending，三参数结果已清。应把注册快照改为必需输入并同步设计和消费者，或补足可从事件验证的类型与覆盖证据。
6. **混合任务回归没有证明“只受理 align 即解冻”。** `tests/test_alignment_flow.py:928` 先受理 build，第 930 行再受理 align，正例实际上是“两者都受理”。把实现改回“混合修订必须全部受理”，这组断言仍能通过。应从同一未受理快照分两支，分别只受理 build、只受理 align。
7. **里程碑正例没有隔离所声称的条件。** `tests/test_alignment_flow.py:997` 先写入包含 `M1` 的 grant，第 1003 行又未传 `milestone`。该断言只证明“存在 grant 且没有指定目标时返回空 hold”，不能单独证明“无 grant 的具体里程碑不因 pending 本身被挡”。应在写 grant 前指定里程碑，并断言 pending 非空；另测独立 major 门仍能拒绝。这一证据缺口**不改变**对 r2 P1-6 的 PRD 裁定。
8. **补丁越出已列写集。** 设计第 191 行未列 `src/codist/declarations.py:106` 和 `tests/test_impact_cone.py:805`，完整 diff 却修改了两者，后者还改变了既有派工预期。修改可以有技术理由，但内联材料未给出批准扩写集的记录；应补上授权及 PRD 对照，不能把修改后的旧断言算作未变的独立证据。

**行数与证据边界。** 按内联行号及所给全文件行数，`alignment.py` 为 **340/340**，`impact_points.py` 为 **400/400**，`closure.py` 为 **1439/1440**，分别余 **0、0、1** 行，三项均合规。`arch_impact.py` 只给出当前总行数，不能据此证明相对基线净增 ≤ 0。所列历史测试位置是旁证，不是本轮执行收据；P1-6 的裁定依据是已注册 PRD，而非假定测试已通过。

P0=0 P1=9 P2=8 P3=0
CONCLUSION: fail