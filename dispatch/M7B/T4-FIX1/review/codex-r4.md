**r4 复审不通过。** r3 的多数具体反例已修，但仍有三类影响主流程的问题：退役声明可以指向与旧义务无关的目标；普通任务可以在无人接手时撤掉认领；同一任务 ID 消失后重新出现，可以继承失效的受理。以下“放行”指所示判定函数返回空 `hold` 或不报 `gap`，不推断完整 CLI 已提交。

仅使用内联材料做静态推导；未调用工具、运行测试、修改文件或写 Git。所示修改路径在授权写集内；按给定行数，`alignment.py` 为 339/340 行。

**r3 逐项复核**

| r3 项 | r4 判定 | 依据 |
|---|---|---|
| P1-1 旧侧归属 | 部分闭环 | 已声明前缀不再附加默认路径，多模块且无归属时也返回空集；但无法解析的模块名仍会生成猜测路径。见 F1。 |
| P1-2 文件精确匹配 | 部分闭环 | `custom_a.py/unused` 已拒；无扩展名的具体文件仍被当作目录。见 F2。 |
| P1-3 普通任务变更 | 部分闭环 | `src/codist/alignment.py:57` 遍历新旧 ID 并集，删除和类型切换原例均已拒；认领移交仍不核对接收方。见 F3。 |
| P1-4 身份与后继 | 原项闭环 | `src/codist/impact_points.py:356` 传入参数 ID；`src/codist/arch_impact.py:1335` 对 align 取当前头；`src/codist/alignment.py:52` 比较三个 ID 和相邻 revision。后继版本的测试仍有假阳性，见 Q3。 |
| P1-5 受理绑定内容 | 部分闭环 | 连续存在的任务实质修改会推进受理门槛；消失后以原内容重现不会。见 F4。 |
| P1-6 新图缺块 | 原项闭环 | `src/codist/alignment.py:219` 在有待查图或任务时拒绝 `block=None`，不再依赖新旧图分类。 |
| P1-7 点分赋值 | 原项闭环 | `src/codist/alignment.py:295` 构造属性链，第 325 行核对赋值目标；模块级 `Box.old_fn = …` 能被检出。 |
| P1-8 跳过机器收据 | 原项闭环 | `src/codist/closure.py:913` 在三个机器分支前拒绝 `self_skipped`，第 921 行另拒单 case 跳过。另有独立的收据类型问题，见 F8。 |
| P1-9 漏传模块 | 原项闭环 | `src/codist/arch_impact.py:1327` 区分未传与显式空集；派工从注册图恢复，无法恢复传 `None`；旧路径第 1342 行仍使用原默认值。 |
| P1-10 PRD 缺摘要 | 无前图 pin 的原例闭环 | `src/codist/drawing_prd.py:101` 保留缺摘要版本，第 126 行先选版本再取摘要，不会跳过 rev2。前图 pin 分支仍有同类错误，见 F6。 |
| P2-1 未变任务重复冻结 | 原项闭环 | `src/codist/alignment.py:156` 仅在实质内容变化时更新时间。完整快照下，无关 T03 不会使 T02 重新待受理。 |
| P2-2 已对齐图旧模块 | 原项闭环 | `src/codist/alignment.py:186` 同时计入已对齐图的新旧模块；`tests/test_alignment_flow.py:1390` 断言完整剩余集合为 `["alpha"]`。 |
| P2-3 一次性事件迭代器 | 原项闭环 | `src/codist/drawing_prd.py:186` 先物化，随后两项检查使用同一批事件。下层仍复制列表，但不再耗尽原生成器。 |
| P2-4 纯模块锥 | 原项闭环 | `src/codist/alignment.py:191` 保留纯模块锥，第 196 行将模块纳入清账条件。混合锥仍可丢失无归属模块，见 F7。 |

**P1：误放行或错误收口**

- **F1｜未知模块名仍能生成退役目标。** `src/codist/alignment.py:95` 在 `t_mods` 与旧图模块表没有交集时回退到 `t_mods`；第 96 行再为表外名字构造默认文件名。把多模块夹具旧任务的唯一归属线索设为 `authority_of=["ghost#run"]`，旧图并未声明 `ghost`，但 `src/codist/ghost.py` 仍成为有效退役路径。应区分“旧文档给出了具体文件”与“只有不能解析的模块名”；后者不能清账。
- **F2｜无扩展名文件仍接受子路径。** `src/codist/alignment.py:98` 把末段没有 `.` 当作目录证据。旧目标是具体文件 `bin/worker` 时，`absent_file("bin/worker/unused")` 会命中，即使 `bin/worker` 仍在。应只对可证明是目录的目标做后代匹配；其余目标精确匹配。
- **F3｜普通任务可撤掉无人接手的认领。** `src/codist/alignment.py:45` 只要求新 REQ/AC 集是旧集合的子集。旧 build 仍存在、只撤掉仍有效的 `AC-04`，另加一个只认领 `AC-01` 的 align，第 60 行即认定存在新工作，`src/codist/impact_points.py:358` 返回空 `hold`。应逐项证明撤出的认领已交给候选 align，或有可核验的条款退役依据。
- **F4｜任务消失再出现，仍继承旧受理。** `src/codist/alignment.py:154` 只更新本版出现的 align，不从 `prev_sub` 删除已消失或已变为非 align 的 ID。按“rev2 新增 T02 → 受理 → rev3 无 T02 → rev4 原样重建 T02”代入，即使四版快照齐全，第 156 行也不会把门槛推进到 rev4，第 176 行遂接受 rev2 的收据。应比较相邻版本的完整 align 任务表，把重新出现视为新工作。这是收据消费者的反例，不依赖正常 amend 能否删除冻结任务。
- **F5｜同一文件里任意不存在的符号，都能替另一项旧义务作退役证明。** `src/codist/alignment.py:101` 只比较谓词种类和路径，不比较符号或字面量。沿用 `tests/test_alignment_flow.py:1383`，把 `beta.py` 上的 `old_b` 换成一个从未存在的名字：第 179 行的清图结果不变；即使 `old_b` 仍在，`src/codist/closure.py:961` 检查的也是那个无关名字。旧侧已有具体目标证据时，应绑定该目标，不能只绑定文件。
- **F6｜前图 pin 分支仍先过滤、后选版本。** `src/codist/drawing_prd.py:109` 先丢弃没有可解析 PRD pin 的前图事件，再于第 118 行取最大图纸 revision。若图 rev1 有 PRD rev1 pin、图 rev2 已注册但无可用 pin、当前图 rev3 对应 PRD rev3，就会直接选择图 rev1 的 pin，甚至不进入第 123 行的注册 PRD 回退。若 PRD rev3 恢复为 rev1 内容、而 rev2 实质不同，就可能错误证明 `additive_only`。应先确定最近前图，再对**该图**决定使用可信 pin、走既定回退，或拒绝证明。
- **F7｜混合锥会释放没有归属证据的模块。** `src/codist/alignment.py:181` 从空模块集开始；当唯一一张图已对齐且没有剩余任务，第 182 行和第 191 行都不执行。若该图新旧版只声明 `alpha`，锥另含独立模块 `beta`，返回的模块仍是空集，第 196 行判整个锥已清。应只释放有已对齐归属证据的模块；没有任何图能解释的 `beta` 不能随最后一张图一起消失。
- **F8｜布尔值能冒充实跑退出码。** `src/codist/closure.py:916` 和 `src/codist/closure.py:921` 用普通相等比较退出码。对合法的 `expect_exit=0`，机器收据 `actual_exit=False` 会被判为通过，command 和单 case 均如此。应先要求实际退出码为非布尔整数，再比较值；不能把错误类型的收据当作成功执行证据。

**P2：误冻结、资源与回归证据**

- **Q1｜显式目录前缀不接受目录本身已退役。** `src/codist/alignment.py:98` 对 `src/codist/pkg/` 仅做 `startswith`，所以整目录已删除时，合法声明 `absent_file("src/codist/pkg")` 反而不命中；给声明加尾 `/` 又过不了第 25 行的路径校验。目录匹配应同时接受规范化后的目录本身和边界内后代。这与 F2 的误放行方向相反。
- **Q2｜每次判门都重新扫描并加载锥内全部历史版本。** `src/codist/arch_impact.py:1296` 收集锥前、锥后所有 revision，第 1297 行为每版调用一次从头扫描事件的加载器；第 1337 行在尚未确定该阻塞点需要 `pending` 前就执行。设账本有 E 个事件、相关图有 R 个版本，单次判门仅版本选择就要做 O(E×R) 次事件检查，另有重复读盘验哈希。应一次建注册索引，只加载 pin、当前头和判定所需的锥后版本；无需 `pending` 的分支不应预加载历史。
- **Q3｜当前头后继的回归断言不能检出门禁退化。** `tests/test_alignment_flow.py:1603` 直接重放原 `cand_d1`。它不仅 revision 错，任务内容也与当前头完全相同；即使移除后继 revision 检查，仍会因没有实质新 align 工作而拒绝。应让同一候选带一个实质新增 align，仅改变 revision，并成对断言“当前 revision 拒绝、当前头 + 1 放行”。

**P3：审计记录**
- **C1 保留。** `src/codist/drawing.py:811` 仍把操作员选择的 `align` 折为 `scope` 或 `None`。按上一轮口径，这是旧事件契约的审计限制，单计一项，不作为本次失败原因。

P0=0 P1=8 P2=3 P3=1
CONCLUSION: fail