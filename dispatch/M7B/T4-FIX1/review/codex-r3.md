**复审不通过。** r3 修掉了“缺钉住图仍清图”“rev1 新图直接冒充 align amend”和“跳过的 case 算通过”等原反例，但仍有三处直接影响主流程：无归属证据的退役声明可以清账，普通任务变更可以夹带进 align 豁免，受理事件没有稳定绑定到被受理的任务内容。

仅审查所给源码、diff 和断言；未调用工具、未运行测试、未改文件或 Git。下文区分“唯一判定入口返回空 hold”与“完整 CLI 已成功提交”，不把前者当作后者。

**r2 逐项复核**

| 项 | 判定 | 静态依据 |
|---|---|---|
| A1 | 原项闭环 | `src/codist/alignment.py:154` 对有 pin 但无旧图直接保留 pending；事件和文档缺少所需 PRD revision 分别在第 135、154 行被拒。 |
| A2 | 未闭环 | 已改为逐条核对，也不再合并新版 `gamma`；但无法定位旧条目时仍扩大路径集合，且文件路径可被当成目录。见 P1-1、P1-2。 |
| A3 | 未闭环 | 标题不再单独算新工作；现有普通任务的直接步骤修改也会被拒。但任务删除、旧 align 改普通任务仍漏检。见 P1-3。 |
| A4 | rev1 原例已修；身份绑定未闭环 | `src/codist/alignment.py:49` 拒 rev1，但未证明候选块与查得的前版属于同一图。见 P1-4。 |
| A5 | 定义头部原项闭环 | `src/codist/alignment.py:296` 扫描定义头部；第 309 行仍隔离函数、类与 lambda 的体。另有独立的点分符号漏检，见 P1-7。 |
| A6 | 内容验哈希已修；基线选择未闭环 | `src/codist/drawing_prd.py:137` 核对所选机器块，但选择器可能先跳过真正应比较的版本。见 P1-10。 |
| A7 | 原误释放已修 | `src/codist/alignment.py:186` 保留 pending 图新旧模块并集；反方向仍会误冻只属于已对齐图的旧模块。见 P2-2。 |
| A8 | 既有图原项闭环 | `src/codist/alignment.py:223` 拒绝既有图缺候选或前版；新图缺候选时仍不能证明跨图依赖安全，见 P1-6。 |
| A9 | cases 原项闭环 | `src/codist/closure.py:919`、`src/codist/closure.py:921` 分别拒绝整组和单 case 的跳过收据。`file` 分支仍有同类问题，见 P1-8。 |
| B1 | 单次修改正例已修；版本关联未闭环 | `tests/test_alignment_flow.py:1393` 覆盖修改旧 align 后立即受理，但未覆盖之后再注册一版。见 P1-5、P2-1。 |
| B2 | 原项闭环 | `src/codist/closure.py:945` 对 `absent_file` 终端链接直接报 gap；第 949 行将解析产生的 `RuntimeError` 转为 gap。 |
| B3 | 两参兼容已修；“返回全锥 pending”仍有例外 | `src/codist/alignment.py:114` 不再要求第三参，但只有模块、没有图和任务时会丢掉模块。见 P2-4。 |
| B4 | 所要求的断言已补 | `tests/test_alignment_flow.py:1063` 取一次事件快照，先正断言 `is_cleared`，再断言具体 `M1` 被 major 门拒绝。前者注入图文档，后者经正式加载器；这是静态断言核对，不是运行收据。 |

**P1 — 误放行或错误收口**

1. **无法定位条目时，退役目标扩大为全图。** `src/codist/alignment.py:97` 在 `chosen` 为空时返回旧图所有模块路径。旧图同时含 `alpha`、`beta`，某旧 REQ 的任务没有 `_task_mod_ids` 能识别的归属时，单凭 `beta` 的退役声明就能通过第 178 行；这不能证明该 REQ 属于 `beta`。此外，第 81 行即使已有明确 `path_prefix`，也会加入猜测的 `src/codist/{mid}.py`。应只接受有旧侧证据支持的路径；多模块归属不明时保留 pending。
2. **具体文件的“子路径”也算命中退役目标。** `src/codist/alignment.py:101` 对所有目标都允许前缀匹配。旧目标明确为 `src/codist/beta.py` 时，声明 `absent_file` 为 `src/codist/beta.py/unused` 即可命中；这个子路径不存在与 `beta.py` 是否已退役无关。文件目标必须精确匹配，仅对明确的目录前缀允许后代路径。
3. **align 修订的任务差集只遍历候选侧。** `src/codist/alignment.py:54` 看不到被删除的旧普通任务；旧任务原为 align 时，也不检查它在候选中是否变成 build。两种情况只要另有一个新增 align，第 55 行就返回真，`src/codist/impact_points.py:358` 给出空 hold。已受理任务冻结门不能保护未冻结任务。应遍历新旧 ID 并集，并核对允许的类型迁移、删除及认领移交。
4. **可以用图 A 的注册身份为图 B 的候选取得豁免。** `src/codist/arch_impact.py:1326` 按参数 `drawing_id` 取前版，`src/codist/impact_points.py:356` 也按该参数判断是否已注册；`src/codist/alignment.py:49` 却不比较两个块的 `drawing_id`。传已注册 A 的 ID，候选使用未注册 B 的 ID、rev2、保留 A 的任务并新增 align，唯一入口即可返回 align gate。应绑定参数 ID、候选 ID、前版 ID，并验证候选是当前注册头的合法后继。
5. **锥后新 ID 使用首次出现时间，不是当前任务内容的受理时间。** `src/codist/alignment.py:141` 用 `setdefault` 保存首次注册顺序，第 158 行对新 ID 永远优先用这个顺序。给 `pending` 的历史若为“rev2 加入 T02 → 受理 T02 → rev3 扩大 T02 的认领”，第 175 行会用旧受理证明 rev3 新增的义务。这个反例针对收据消费者，不断言正常 amend 能修改冻结任务。应将受理绑定到任务实质摘要或可核验的任务版本。
6. **新图缺候选块时，跨图依赖仍被当成空集。** `src/codist/alignment.py:63` 对 `block=None` 返回空引用，第 220 行又对非既有图直接放行。因此 minor、complete、仍有 pending 图时，查询一个新 ID 而不提供候选块，可以得到空 hold；门没有证据证明新图不依赖 pending 图。应在存在待检查跨图目标时拒绝缺候选的注册查询。
7. **显式点分赋值可被签为符号已不存在。** `src/codist/alignment.py:321` 对 `Box.old_fn` 只进入 `Box` 类体查 `old_fn`。若源码先定义 `class Box: pass`，随后在模块级执行 `Box.old_fn = replacement`，这是源码中可静态定位的绑定，但第 324 行不处理该属性赋值，`src/codist/closure.py:961` 不报 gap。应识别明确的点分赋值目标；不需要执行被审源码。
8. **跳过的 file 收据仍可通过“实跑”门。** `src/codist/closure.py:917` 只看 `actual is True`。传入同时含 `self_skipped=True` 和 `actual=True` 的 file 收据，第 1010 行不会报 gap。与 A9 一样，这是消费者确定可接受的输入，不推断 runner 一定生成它。应对所有机器收据先统一拒绝跳过，再判各类型结果。
9. **派工查询漏传模块，被解释为已证明不触及 pending 模块。** `src/codist/arch_impact.py:1301` 默认 `modules=()`；第 1325 行从注册图恢复任务类型，却不恢复模块。若第三张图的普通任务使用正在冻结的共享模块，只传正确图 ID 和任务 ID，第 204 行的模块交集就是空，minor 门可放行。未提供应与“已核验确实为空”区分；优先从注册图恢复，恢复不了则传 `None`。
10. **先过滤缺摘要事件、再取最大版本，会退到错误但哈希正确的旧 PRD。** `src/codist/drawing_prd.py:99` 构建 `reg_prd` 时丢弃缺哈希事件，第 127 行才取 `max`。无可用前图 pin 时，若 rev1 有摘要、rev2 已注册但缺可用摘要、rev3 恢复为 rev1 的内容，就会用可信的 rev1 证明 rev3“等价”，掩盖 rev2→rev3 的实际修改。应先确定应比较的版本，再为**该版本**找可信摘要；摘要缺失不能改选更早版本。

**P2 — 误冻结、异常与契约缺口**

1. **未变的旧 align 被要求重复受理。** `src/codist/alignment.py:139` 在每次注册时更新所有携带任务的 `dm_all`。锥前旧 T02 在 rev2 实质修改并受理，rev3 只增加无关任务、原样携带 T02；第 158 行却将门槛推到 rev3，原本已清的图重新 pending。与 P1-5 相反：应更新的是**实质内容变化时间**，不是每次出现时间。
2. **只属于已对齐图的旧模块可能永久多冻一个。** `src/codist/alignment.py:185` 对已对齐图只取最新模块。直接代入 `tests/test_alignment_flow.py:1382` 的夹具：初始 `rem_m={alpha,beta}`，`al_m={alpha,gamma}`，`rm_m={alpha,gamma}`，第 187 行结果仍是 `{alpha,beta}`。`alpha` 应保留，但 `beta` 只属于已对齐图的旧版。现有断言只检查 `alpha` 在集合中。应两侧都计算新旧归属，并断言完整剩余集合。
3. **注册校验可耗尽合法的一次性事件迭代器。** `src/codist/drawing_prd.py:191` 先把 `events` 转成列表供 `_check_prd_event` 使用，随后把原迭代器传给 `check_align_tasks`；`src/codist/drawing_prd.py:98` 再转列表时已为空。相同事件用列表能验证，用生成器却会误报缺前版。应在入口只物化一次，并让两项校验及所有 align 任务共享同一快照。
4. **两参查询对纯模块锥不保守。** `src/codist/alignment.py:180` 将 `rem_m` 初始化为空；若锥有模块但无图、无任务，第 181 行不执行，返回空模块，第 193 行还判 cleared。这与“两参返回全锥 pending”的说明不符。若这种形状非法，应明确拒绝；否则无快照时应保留其模块，不得静默清空。

**P3 — 审计记录**
- **C1 仍在。** `src/codist/drawing.py:811` 继续将操作员的 `align` 理由折成 `scope` 或 `None`。兼容旧事件格式可以保留，但该提交参数不能复核操作员实际选择；按上一轮口径计一项 P3。

所示改动路径均在授权写集内；按给定行数，`alignment.py` 为 336/340，`impact_points.py` 为 400/400，`closure.py` 为 1438/1440。计数按独立发现，不重复计入逐项复核表。

P0=0 P1=10 P2=4 P3=1
CONCLUSION: fail