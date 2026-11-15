实测 `check --stage list --json`：**10 条 block**，即 1 条 `E_IMPACT_HOLD`、8 条 PRD 评审 finding、1 条 `E_PLACEHOLDER_MISSING`；没有额外的图纸静态 finding。本次退出码为 **1**，不是题述的 2。`arch check` 退出 0。`audit --json` 另报 `E_IMPACT_GRANT_SHAPE`（未注入时钟，无法判断授权过期）。full 校验尝试取得 `ledger/.lock`，被只读沙箱拒绝，未完成。

覆盖核对：7 REQ、7 AC、31 个 case 均有命令映射及点名，任务交付物的 `req_refs` 并集与各自 traces 一致，没有认领 DRW-0021 的六条 REQ。T06 无新增断言，AC-171 应判为复跑。三个模块的层级、handover 与符号分片一致；14 条边全部指向本图 authority，均可从入口到达。五条 red 命令满足静态节点匹配，但测试尚未实现，路径命名不能证明真实调用；施工时须以指定断言失败为证，导入失败不能充当真红。

- **[P0] [DRW-0020.md:445](/F:/codist/drawings/DRW-0020.md:445)，W-04 `negative_case` — 把“不追溯”写成拒绝旧派发。** AC-172/c2 与 T01/C-03 要求 md 更新不影响旧派发；W-04 却要求旧 `requested` 哈希与当前 md 不符时拒绝，同一个 `PromptDocs.test_c2` 被赋予相反语义。— 保留旧派发快照及哈希有效；负例改为篡改该次派发自身的哈希绑定，另设测试，不能用当前 md 重新裁决历史派发。同步修改生成器。

- **[P0] [DRW-0020.md:99](/F:/codist/drawings/DRW-0020.md:99)，§4.4、W-06/W-07、T02/D-01 — 为通过码表校验改写了上游错误合同。** AC-166/c2、c3 明确要求 `E_DISPATCH_NO_STAGE`、`E_DISPATCH_MULTI_ARTIFACT`；本图把它们降成阻塞文案，实际拒绝码换成通用码。`code_registry` 排除 `BLOCKED_CODES`，并不授权这样转换；“以后登记 BLOCKED_CODES 即可用于 negative”也不成立。W-01 还把未知类型错误映成阶段不匹配。— 保持上游机器码语义，由有权任务补领域码登记；需要现有码负例时，选择语义确实对应的格式错误输入，不替换 AC 指定的业务错误。

- **[P0] [DRW-0020.md:149](/F:/codist/drawings/DRW-0020.md:149)，§5.2、任务前置及 T06 — 跨图安排没有形成可执行依赖，且遗漏生产派发入口。** 所有 `depends_on` 都是本图任务，前置仅 PRD/里程碑；T01/T03/T05 已要求真实 doctor、账本结果，接线却留到 T06 列清单。旧图的模块属主不等于已承接此次改动。更关键的是，现有 `dispatch.parse_spec` 不接受三轴字段，`once` 仍走两事件，本图没有安排其接入新模块。AC-173/c4 的提交消费者同样没有明确接缝。— 明确外部修订任务、验收命令和完成前置，覆盖 ledger、doctor、dispatch 及提交消费者；安排到依赖它们的绿步之前。不重复宣告属主可以，但不能以属主名称代替施工合同。

- **[P0] [DRW-0020.md:934](/F:/codist/drawings/DRW-0020.md:934)，T02 `done_when.fail` / `must_not` — 将阶段不匹配的禁止范围扩大到 `dispatch.requested`。** PRD/ARCH 要求不写 `started`；本图禁止先写 `requested`，还把“已有 requested”误述成“挡在 started 之后”，与自身 `requested → started` 校验状态描述不一致。— 判据统一为阶段不符不得写 `started`、不得启动执行或消耗预算；不要额外禁止保留请求记录。

- **[P1] [DRW-0020.md:952](/F:/codist/drawings/DRW-0020.md:952)，T02、T05 的步骤与交付物 — 31 个 case 齐全不等于七条 REQ 全文覆盖。** REQ-141 的 operator 直接派发拒绝仅有禁令和夹具，没有执行断言；REQ-149 的“讨论提交必须含锚点候选判定、coverage 最终判定只归督导/人类”未进入任务合同。— 在现有六任务内补对应测试与明确的步骤点名；若提交检查由 DRW-0021 消费，写清接口和依赖，不默默省略。

- **[P1] [DRW-0020.md:1750](/F:/codist/drawings/DRW-0020.md:1750)，T06/C-09 — 命令不能证明其文档验收结论。** C-09 只重复运行七类业务测试，同时合同禁止新增断言；即使 `docs/WORKER.md` 和 `cross-drawing.md` 缺失，该命令仍可能全绿。— 增加实际检查这些文件及映射关系的命令；教学内容质量另设明确人工证据，不让 unittest 退出码代替文档验收。

- **[P2] [DRW-0020.md:1738](/F:/codist/drawings/DRW-0020.md:1738)，T06/C-08、C-09 与全部 wiring 的 `e2e.cmd` — 共文件分片可行，整文件执行却没有维持分片边界。** DRW-0021 加入六类测试后，`unittest tests.test_worker_contract` 会同时执行它们，使本图收口依赖图外测试。— 集成命令显式列出本图七个类，或提供只聚合这七类的 suite；共用文件无需因此拆分。

- **[P1] [dry-run.md:5](/F:/codist/dispatch/DRW-0020/dry-run.md:5)，静态记录占用干跑验收路径 — 用明确“不是干跑”的记录消掉了干跑门。** REQ-144 的实现归 DRW-0021，不代表本图签署可免除既有 REQ-44。当前记录缺独立只读 worker 的真实干跑证据，却被列为 `E_DRY_RUN_MISSING` 已处置。— 将静态记录移至独立路径；由督导安排真实干跑并落盘，处置缺口后再签署，不能等 DRW-0021 施工后补历史前置。

- **[P2] [dry-run.md:36](/F:/codist/dispatch/DRW-0020/dry-run.md:36)，外部门禁归因 — “任何钉同版本的图都一样命中”不成立。** PRD 评审门对已注册精确版本及已有历史覆盖有跳过条件；影响面门也有注册重放、完工等条件；placeholder 更按本图 id/rev/hash 判定。三项确实超出此次出图 worker 的写权，但不全是与本图身份无关的公共问题。— 改成带适用条件的说明，分别移交上游记录/评审兼容问题和本图评审落盘事项，并纠正实测退出码。

VERDICT: changes-requested