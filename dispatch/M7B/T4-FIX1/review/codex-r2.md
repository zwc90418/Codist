**复审不通过。** 常规目标不再因 `major + complete` 自动放行，派工也不再相信调用方自报的 `task_kind`。但仍有可从内联代码直接推出的误放行：旧认领证据缺失时可以缩小对齐义务，新图可以借 `reason="align"` 跳过依赖检查，未绑定注册哈希的旧 PRD 可以充当退役证明。

本次仅审查内联材料；未调用工具、未运行测试、未改文件或 Git。以下将“原反例已修”与“整条规则已闭环”分开判定。

**r1 逐项复核**

| r1 项 | 判定 | 依据 |
|---|---|---|
| P1-1 `complete` 解除 major | 原缺陷已修 | `src/codist/impact_points.py:380`、`:387` 对 major 回落到原影响面门；不应把 `milestone_confirm` 加入无条件放行名单。清空后的收口回归仍有证据缺口，见 B4。 |
| P1-2 最新图缩小覆盖义务 | **未闭环** | 已读取的钉住图会参与求并集，但部分旧认领不可见、退役路径属于无关模块时仍可清图，见 A1、A2。 |
| P1-3 自报派工类型 | 已修 | `src/codist/arch_impact.py:1280` 核对任务前缀，`:1325` 无条件以注册任务覆盖提示字段。 |
| P1-4 携带历史 align 冒充本次工作 | **部分修复** | 原样携带旧 align、只新增 build，以及 `block=None` 的原例均被拒；仍可夹带既有普通任务的无关修改，见 A3。 |
| P1-5 顶层绑定漏检 | **部分修复** | `for` 目标已识别，但定义头部在外层产生的绑定仍漏检，见 A5。 |
| P1-6 `additive_only` 放过旧条款改动 | 原两例已针对修复 | `src/codist/alignment.py:273` 比较含 `source_refs` 的元信息，`:276` 要求尾增 AC 为本版新建。两条反例已有断言；`:260` 的等价快路未在材料中展开，不能把断言当作执行收据。 |
| P1-7 注册图 JSON 只验自报哈希 | 已修 | `src/codist/arch_impact.py:1258` 只在有事件 `json_hash` 时采信 JSON；Markdown 回退重算 `drawing_hash`。 |
| P1-8 缺 pending 图释放共享模块 | 原缺文档例已修；**规则未闭环** | `src/codist/alignment.py:173` 回退全锥；但 pending 图最新版可读、模块已改时仍会误释放，见 A7。 |
| P1-9 缺前版看不见删除 | 有候选图的原例已修 | `src/codist/alignment.py:207` 拒绝缺可信前版；唯一入口缺候选图时仍绕过差集证明，见 A8。 |
| P2-1 AST 跨词法作用域误冻 | 原例已修 | `src/codist/alignment.py:308` 仅为匹配的点分名称进入类体，不再把 `helper` 内局部定义或 `Other` 的成员当成顶层同名符号。 |
| P2-2 畸形锥加载时抛异常 | 原例已修 | `src/codist/arch_impact.py:1289` 在加载前检查记录状态，`:1291` 对阶次与图纸列表判型。 |
| P2-3 NUL 路径使收口异常 | NUL 原例已修 | `src/codist/alignment.py:26` 拒控制字符；`src/codist/closure.py:944` 捕获 `ValueError`。另有受支持解释器上的链接环异常，见 B2。 |
| P2-4 注册、收口选不同 PRD | 版本选择原例已修 | 两门现共用 `previous_prd_block`，跳钉 1→3 的对照已写；共用选择器不等于共用**可信内容**，见 A6。 |
| P2-5 两参数 `pending` 契约 | **部分修复** | 最新快照已改为必需参数，所示消费者已迁移；设计同步未见，见 B3。 |
| P2-6 混合修订受理正例不隔离 | 已修 | `tests/test_alignment_flow.py:932` 建立独立分支，分别只受理 build、只受理 align，并检查真实派工门。 |
| P2-7 里程碑正例不隔离 | 原例已修 | `tests/test_alignment_flow.py:1027` 在写 grant 前断言 pending 非空，再指定 `M1`；`:1042` 另证 major 拒绝确认。 |
| P2-8 写集越权 | 已闭环 | 本轮派工明确授权 `declarations.py` 和该处 T4 断言。修改后的旧测试区分两种拒绝码，不作为未变的 AC-179 c1–c5 证据。 |

**P1 — 误放行或错误收口**

- **A1｜缺钉住图时，保留一项认领即可掩盖另一项删除。** `src/codist/alignment.py:143` 把缺失的 `pdoc` 当空集；`:145` 只在交集**完全为空**时拒绝。若钉住图认领两个被改条款，最新图只保留第一个，已受理 align 也只覆盖第一个，`:159` 仍清图。`tests/test_alignment_flow.py:1203` 只测了“全部丢失”。旧侧无法核验时应保留 pending，或从其他已核验证据恢复完整义务。
- **A2｜一个无关模块的退役声明能抵消全部缺失条款。** `src/codist/alignment.py:141` 合并旧图和最新图的全部模块路径，`:159` 用一次 `any(...)` 消掉全部 `miss_r/miss_a`。旧义务属于 `alpha`，候选图新增无关模块 `gamma`；只声明删除 `gamma` 的文件，也能给已从候选图移除的 `alpha` 条款清账。应逐项绑定退役证据与钉住的旧任务或模块，不能只证明“路径属于这张图”。
- **A3｜修改 align 标题即可夹带普通任务变更。** `src/codist/alignment.py:49` 将 align 的任意字节变化算作新工作，却只排除**新 ID** 的非 align 任务。改一个未冻结 align 的标题，同时扩大既有未冻结 build 的无关工作范围，即可在 `src/codist/impact_points.py:355` 取得提前豁免。应区分实质对齐变更与描述变更，并检查既有普通任务的无关差集；不应一概禁止为对齐所必需的重钉或移交认领。
- **A4｜新图可冒充 align amend，跳过待对齐依赖。** 对未注册的 rev1 候选图，`src/codist/alignment.py:43` 只要求“存在 align”。向唯一判定入口传 `reason="align"`，即使同图还有 build，且 `depends_on` 指向 pending 图，`src/codist/impact_points.py:358` 也先返回空 hold，根本不到跨图检查。这违反 AC-181 c2。amend 豁免应绑定同一已注册图的可信前版；新图必须经过依赖门。
- **A5｜定义头部的外层绑定仍可被签为不存在。** `src/codist/alignment.py:297`、`:326` 跳过整个函数定义，而不仅是函数体。模块级 `def helper(arg=(old_fn := replacement)): pass` 会在定义 `helper` 时把 `old_fn` 绑定到模块，扫描却返回不存在，`src/codist/closure.py:956` 不报 gap。应按求值作用域扫描默认值、装饰器等定义头部，同时保留函数体隔离。
- **A6｜两门共用的“上一版已注册 PRD”没有内容绑定。** `src/codist/drawing_prd.py:117` 在无注册版本证据时退回 `curr_rev - 1`；`:120` 读文件后只检查 `machine` 是字典，不核对其 ID、revision 或注册摘要。把前版文件中的机器块替换成当前条款，两门就可能把实际修改判为等价。应按注册事件或前图的可信 PRD pin 加载并核验内容；不能核验即拒绝 `additive_only`。
- **A7｜pending 图最新版移除共享模块，会提前释放旧模块。** `src/codist/alignment.py:163`、`:169` 只从**最新**图计算剩余模块。若钉住时 A、B 共用 `m`，A 已对齐，B 尚未对齐但最新版已从 `m` 改为 `n`，`:171` 会把 `m` 从 pending 模块中删除，第三图对 `m` 的普通派工随即放行。应保留 B 的钉住模块义务，直到有 B 自己的对齐证据。
- **A8｜缺候选图的既有图注册查询仍然 fail-open。** `src/codist/alignment.py:206` 仅在 `block is not None` 时证明条款差集。对记录后新建、历史上认领锥内 REQ 的图，以其 ID、互斥模块调用 `drawing_register`，既不传候选块也没有上下文时，无法知道下一版是否删除认领，仍可得到空 hold。应返回“缺候选、不能证明差集”，而不是把查询结果当作注册许可。
- **A9｜cases 的跳过收据可被当作实跑通过。** `src/codist/closure.py:916` 对 command 明确拒绝 `self_skipped`，`:919` 的 cases 分支却只检查 `setup_failed` 和各 case 的退出值、代码。给该判据一个带 `self_skipped=True` 且退出值匹配的 case 收据，仍返回真；与 AC-181 c3 的“实跑通过”不符。应在整组和逐 case 层拒绝跳过收据。此结论针对所示收据消费者，不推断未展示的 runner 一定产生该组合。

**P2 — 误冻结、异常与证据缺口**

- **B1｜门允许修改旧 align，pending 却永不承认该工作。** `src/codist/alignment.py:49` 接受同 ID 的 align 修改；`:124` 只记录 `tids - pre_tasks`，`:139` 又要求 ID 在该记录中。锥形成前已有、尚未受理的 align，经合规 amend 增补覆盖并在新版受理，仍不能清图。受理证据应关联本次任务版本，而非要求任务 ID 首次出现。
- **B2｜链接环仍能使收口异常退出。** `src/codist/closure.py:942` 对终端链接也先调用 `resolve()`；在项目支持的 Python 3.12 上，链接环可引发 `RuntimeError`，不在 `:944` 的捕获列表中。对 `absent_file`，终端链接本身已足以判定“仍存在”；其他解析失败应统一转为 `E_ALIGN_RETIRE_REQUIRED`。
- **B3｜`pending` 破坏性签名变更未给出设计迁移证据。** `src/codist/alignment.py:93` 已要求第三参数；所示消费者已更新，但本轮写集与 diff 没有同步 r1 指出的设计第 194 行。仍按设计调用的消费者会得到 `TypeError`。应补获授权的设计修订，并明确最新快照和钉住快照各自缺失时的行为。
- **B4｜major 收口反例仍未证明走到“pending 已清空”分支。** `tests/test_alignment_flow.py:1053` 注册候选并受理任务，`:1055` 就断言 `E_IMPACT_HOLD`。若 pending 实现退化为“永不清图”，该断言照样通过。应在同一快照先断言 `alignment.is_cleared(...)` 为真，再断言具体 `M1` 被独立 major 门拒绝。

**P3 — 审计可读性**

- **C1｜提交时丢失操作员实际选择的 amend 理由。** `src/codist/drawing.py:811` 把 `reason="align"` 改传为 `"scope"` 或 `None`。不应靠理由字段授予豁免，但仅凭该提交参数也不能区分“执行了 align amend”与普通修订。若为兼容旧事件契约，应另留可复核的原始操作理由。

**规模核对。** `alignment.py` 为 338/340，余 2 行；`impact_points.py` 为 400/400；`closure.py` 为 1433/1440，余 7 行；`arch_impact.py` 从 1567 降到 1558，净减 9 行。所列规模门合规，不抵消功能缺陷。末尾计数按独立发现 A1–A9、B1–B4、C1 统计，不重复计入 r1 对照表。

P0=0 P1=9 P2=4 P3=1
CONCLUSION: fail