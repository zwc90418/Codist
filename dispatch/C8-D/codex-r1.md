## P1-1　`drawing_inputs` 在运行时跨层加载了四个 service 检查器

`arch check` 返回 0 error，独立 AST 扫描也未发现静态越层边。但按生产入口遍历 `drawing.CHECK_MODULES` 并调用 `drawing_inputs.load_checker`，实际加载了 `checklist`、`drawing_relations`、`prd_revision`、`ownership` 四个 service 模块。加载动作发生在 io 层。扫描器只枚举 `Import` 和 `ImportFrom`，因此空白名单也报不出这些边。§3 所称“任何新的越层导入都会直接报错”已有可复现的反例。[动态加载点](F:/codist/src/codist/drawing_inputs.py:27) · [生产检查器清单](F:/codist/src/codist/drawing.py:86) · [扫描范围](F:/codist/src/codist/arch_layers.py:306) · [rev21 注记](F:/codist/arch/ARCH-0001.rev21.md:399)

最小改法：把检查器绑定移到 service 编排层，优先使用显式导入，让现有门禁看得见真实依赖。`drawing_inputs` 只保留输入装载。§3 将门禁保证限定为它实际覆盖的导入形式。

## P2-1　六个模块归 service 有依据，但五个仍绕过 io 直接读盘

`drawing_task` 经 `run_debt.load` 读取 RUN-DEBT 后判定，符合 §3。其余五个也都有依赖外部事实的判定入口，尤其 `review_model.axes` 用注册和账本事实计算评审轴，`drawing_arch_pin` 用 ARCH 与图纸事实判定 pin 和模块归属。未发现应把这六个模块整体留在 domain 的理由。[drawing_task](F:/codist/src/codist/drawing_task.py:117) · [review_model](F:/codist/src/codist/review_model.py:479) · [drawing_arch_pin](F:/codist/src/codist/drawing_arch_pin.py:418)

问题在于机器块明确要求 service “读写经 io 层”，而五个模块仍自行 `read_text` 或 `read_bytes`。其中 `drawing_relations` 直接读 dry-run 记录，`review_model` 直接读里程碑计划，`drawing_arch_pin` 直接读 ARCH 正文。改归层消除了导入告警，未消除这些直接读取。[层合同](F:/codist/arch/ARCH-0001.rev21.md:1078) · [checklist](F:/codist/src/codist/checklist.py:624) · [drawing_relations](F:/codist/src/codist/drawing_relations.py:341) · [sources_model](F:/codist/src/codist/sources_model.py:118) · [review_model](F:/codist/src/codist/review_model.py:311) · [drawing_arch_pin](F:/codist/src/codist/drawing_arch_pin.py:91)

最小改法：保留六项归层与 `service → io`，后者确实已载于 §3。把五处模块的文件访问交给 io reader，判定留在原处。分期迁移时，在 rev21 注记中逐项列明仍存在的直接读取，区分已搬代码的 V2、已拆分的 V4 与仍有 `argparse` 的 V7。[§3 允许表](F:/codist/arch/ARCH-0001.rev21.md:366) · [V7 现存实例](F:/codist/src/codist/milestones.py:31)

## P2-2　49 条例外中，C8-B 搬代码归还了 7 条，文档写成了 17 条

按 Git 版本复算，`3d4310e` 有 49 条，`6a01949` 仍有 42 条，本次工作树才降为 0。49 条的实际去向是 **32 条由补层图解决，10 条由六个模块改归层解决，7 条由 C8-B 搬代码解决**。当前说明把 10 条声明变更计成了代码修复，会误导后续复核。[rev21 变更说明](F:/codist/arch/ARCH-0001.rev21.md:18) · [C8-B 派工边界](F:/codist/dispatch/C8-B/prompt.md:3)

最小改法：两份 ARCH 同步写成 `49 = 32 + 10 + 7`，并将本次差分写成 `42 → 0`。

## P2-3　`drawing_inputs` 把一条业务判据藏在了空字典里

`load_milestone_ranks` 在发现任意两个里程碑互不可达时返回 `{}`。下游把 `{}` 当成“读不到已确认划分”，最终产生 `E_ENTRY_REF_NO_DEPENDENCY`。因此，即使本图与目标的先后关系可证，计划中另有一对并行里程碑，也会使这条引用被拒。io 已经决定了哪些计划可作证据，且调用方无法区分读取失败与次序判定失败。[io 层的全序判定](F:/codist/src/codist/drawing_inputs.py:145) · [空结果的解释](F:/codist/src/codist/drawing_selfproof.py:1306) · [finding 出口](F:/codist/src/codist/drawing_selfproof.py:1516)

最小改法：io 返回读到的 `after` 关系，将闭包与先后判定移入纯函数。若合同确实要求整个计划构成全序，就明确报告“存在并行里程碑”。另外三个新增模块中，`clock`、`drawing_readers` 的读取职责成立，`plan_inputs` 装载后调用 `fold`，`plan_model` 仍是无读盘的 domain。

## P2-4　“增长仍拒”漏写了比较基准和已有审批上限

46 条基线均无 `due`，新文件超过 400 行也确实会被拒。已有文件则按登记行数比较。例如 `drawing.py` 实测 1468 行，登记基线为 2059 行，在内存中将实测值改成 1469，`arch_ratchet.check` 返回 `[]`。另有 5 条既有增长审批，超过登记行数但仍在审批上限内只产生 warning。[基线](F:/codist/arch/ratchet.json:46) · [增长判据](F:/codist/src/codist/arch_review.py:285) · [新文件判据](F:/codist/src/codist/arch_ratchet.py:15)

最小改法：按 C8-A 保留原 `lines` 和 `approval` 的裁定，将说明写为“超过登记基线且无覆盖该行数的审批才拒绝，新文件超过 400 行拒绝”。[C8-A 合同](F:/codist/dispatch/C8-A/prompt.md:19)

## P3-1　§2.1 的标题已标明 67 行快照，范围句仍写“全部 67 个模块”

逐行对照后，编号表确有 67 行，四行归层改动与机器块一致。rev21 的 103 个 `existing` 与磁盘模块集合完全相等，新增模块也恰为所列四个。标题解释了差额，紧接着的范围句却仍用现在时声称覆盖“全部 67 个模块”。机器块的确认理由还把 `clock` 之外的三个 io 模块写成了“两个”。[§2.1 范围](F:/codist/arch/ARCH-0001.rev21.md:240) · [确认理由](F:/codist/arch/ARCH-0001.rev21.md:2588)

最小改法：将范围句限定为“以下为历史编号表的 67 个模块”，并在确认理由中列出四个新增模块名。

其余核对通过：两份 ARCH 字节一致，PRD rev34 的 pin 与注册表相符。时钟例外按提交从 `12 → 8 → 0`，`src/codist` 中指定的三种直接读钟调用仅出现在 `clock.py`，文件字节与 `CLOCK_SEAL` 相符。[读钟实现](F:/codist/src/codist/clock.py:10) · [字节封印](F:/codist/src/codist/arch_clock.py:20)

REVIEW: blocked