**不能派**：rev2 的需求引用基本齐全，但自举、任务顺序、属主交接和最终收据仍有硬冲突，按现合同施工无法证明收口。

| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | [DRW-0002.md:1709](F:/codist/drawings/DRW-0002.md:1709)、[359](F:/codist/drawings/DRW-0002.md:359) | **必须改**：新声明先在 `@1` 注册，再交付升版；干跑也安排在签署之后。 | AC-77 要求新增声明同时升 schema；REQ-44 要求先干跑、后签署。DEC 不能豁免 PRD。 | 拆合法引导阶段；新合同按 `@2` 前滚注册，先完成干跑再签。明确旧 `@1/forced` 的兼容边界。 |
| 2 | p1 | [DRW-0002.md:1131](F:/codist/drawings/DRW-0002.md:1131)、[1194](F:/codist/drawings/DRW-0002.md:1194) | 10 条“先红”命令全部进入最终 evidence；同一命令随后又要求退出 0。 | AC-72 要求最终逐条当场复跑，不能同时满足退出 1 和 0。 | 保留施工红灯记录；最终 evidence 使用能稳定复跑的负例断言。 |
| 3 | p1 | [DRW-0002.md:1067](F:/codist/drawings/DRW-0002.md:1067)、[2366](F:/codist/drawings/DRW-0002.md:2366) | T01 注册口先调用后置检查器；EP-01 又跨越 T02/03/04/05/07 的 authority，会被 T07 自己拒绝。 | REQ-43/AC-59 要检查后置入口；T07 却换成了 M2 的 REQ-58 穿越规则。 | 将完整注册接线放在检查器交付之后；恢复 AC-59 的准确判据，REQ-58 留在 M2。 |
| 4 | p1 | [DRW-0002.md:1693](F:/codist/drawings/DRW-0002.md:1693) | **必须改**：交接漏项。实际重叠符号还包括 `ledger#main`、`prd#main`；按模块判属主时，`dsh_bridge`、`ledger_core` 也冲突。 | 旧图机器块与本图共有六个模块、四个相同 authority 符号；AC-78 要求唯一属主。 | 列全交接表，区分历史 revision 的证据权限与当前写权；不能只删三个符号。 |
| 5 | p1 | [DRW-0001.md:187](F:/codist/drawings/DRW-0001.md:187)、[DRW-0002.md:1111](F:/codist/drawings/DRW-0002.md:1111) | M1 的 AC-02 两图均未认领；AC-61 只落实 kind/静态约束，没有完整状态链验收。 | AC-72 的 L0/L1；AC-61 明确要求拒绝直接 accepted。 | 补 AC-02 的 scope、traces、任务及证据；补 AC-61 的等价离线状态链验收。延期须显式登记。 |
| 6 | p1 | [DRW-0002.md:1989](F:/codist/drawings/DRW-0002.md:1989)、[plan.milestones.json:11](F:/codist/docs/plan.milestones.json:11) | M2 开工要求已有 M1.closed，但生成该事件的 REQ-56 在 M2 首图 0003，形成循环。 | 已确认归属及 [closure.md:85](F:/codist/reqdiscuss/codist/2026-10-23-closure.md:85)。 | 明确收口器引导阶段的开工条件，保留 validator 唯一写事件的权威。 |
| 7 | p1 | [DRW-0002.md:1735](F:/codist/drawings/DRW-0002.md:1735) | **必须改**：AC-65 被转成交付外的“验收轮再跑”；T10 没有对应命令。 | REQ-49/AC-65 要证明安装后、不设 PYTHONPATH、实际命令成功。 | 给 T10 增加明确 C：安装到干净环境，清空 PYTHONPATH，从仓外运行 `codist.plan --check --root …`。 |
| 8 | p1 | [DRW-0002.md:1073](F:/codist/drawings/DRW-0002.md:1073)、[1703](F:/codist/drawings/DRW-0002.md:1703) | **必须改**：固定断言 51 个码，但后续另增 OWNER、DECISION、CHECKLIST 等码；同时擅改 AC-35 验收口径。 | 当前码表确为 48；REQ-25、AC-35、REQ-52 仍是 rev9 权威。 | 登记完整终态码表及归属，同步权威需求，再锁定规模和逐码 fix 收据。 |
| 9 | p1 | [DRW-0002.md:1741](F:/codist/drawings/DRW-0002.md:1741) | **必须改**：新增模块不能登记成“越线存量”。实查是 **8 新增、10 既有**，并非 6/12；拟改文件已有 400、539 行。 | REQ-27；R1 明确新增或恶化阻断，例外须有 owner、到期日。 | 修正基线，缩减/分图或先调整权威需求；单独处理拟改的超线文件。 |
| 10 | p1 | [DRW-0002.md:2533](F:/codist/drawings/DRW-0002.md:2533) | 锚点基线未指定文件路径、生成/更新属主及默认加载规则，声明也无对应落点。 | REQ-60 要求基线提交入仓；AC-78 要求改动路径属主可派生。 | 指定基线产物、授权、更新流程；默认核对，缺失硬拒绝，补首次建基线收据。 |
| 11 | p2 | [DRW-0002.md:1362](F:/codist/drawings/DRW-0002.md:1362)、[1093](F:/codist/drawings/DRW-0002.md:1093) | T02/C06 没注入 forced/writes，却要求其专用拒绝码；T01/X02 仍要求 rev1、事件 +1。 | T02 实际声明没有这两键；本图 rev2 已在账本 seq44 注册，重复校验应不追加。 | 用独立坏图夹具测非法声明；分开首次注册与幂等重放收据，修正 revision。 |
| 12 | p3 | [DRW-0002.md:1725](F:/codist/drawings/DRW-0002.md:1725) | **可接受**：未跟踪凭据不用 `modified` 声明；但文件当前仍存在。 | `git ls-files`、`git log --all -- …` 均为空；忽略规则命中 `.gitignore:10`。 | 施工时删除；分别证明路径不存在、扫描通过、历史未跟踪。不得把“未跟踪”当作“已清除”。 |

只读核验结果：评审对象为 **rev2**，哈希与 confirmation 一致；10 个任务共 64 条 C，每条都有一个命令和整数 `expect_exit`，scope 与任务 traces 的 REQ/AC 集合一致。两图 `--stage list` 均退出 **0**；内存调用现有完整校验函数得到 `findings=[]`。这说明现有校验器尚未覆盖上述冲突。

覆盖方面，M1 的 **32 条 REQ 已全部进入两图 scope**；0002 的 23 条均属 M1，机器块没有残留 REQ-59/AC-75。0001 另外认领了 M3 的 REQ-06。按 M1 REQ 展开得到 **41 条 AC，目前两图只认领 40 条，缺 AC-02**。

**即使 0002 按现稿“完工”、001 rev24 重钉 rev9 并修清单中的五条 p1，仍不能直接宣布 001 收口：**

- **REQ-03 的拒绝留痕仍欠实现**：001 明说 `capability.denied` 不做，0002 也未接手，见 [DRW-0001.md:152](F:/codist/drawings/DRW-0001.md:152)。
- **原审关闭集超过那五项**：真实持锁收据、测试拼接字符串绕过直读门禁、其他 C 指错断言模块等仍须逐项关闭；见 [reviewer-1.md:154](F:/codist/dispatch/DRW-0001/review-rev23/reviewer-1.md:154)、[reviewer-2.md:217](F:/codist/dispatch/DRW-0001/review-rev23/reviewer-2.md:217)。不能用问题清单的摘要代替原审关闭集。
- **L1 必须重新证明**：修正红灯 evidence、注册副作用断言和属主交接后，复跑两图证据及 AC verify；逐条交齐 M1 的 **12 条 manual AC** 判定记录，包含谁、何时、依据。AC-02、AC-61、AC-65 不能用静态单测或计划代替。
- **M1 的 L2 仍欠 0003**：必须由收口器完成六组变异、重算 `evidence_digest`、追加 `milestone.closed` 并落实冻结/override。

**0003 对 M1 正式关闭仍是硬依赖；001 自身 close 是派生谓词，不必等待 `milestone.closed`。** 001 满足自身证据、scope AC 和评审关闭条件后可以先收口；M1 则还须补齐 AC-02 等整体缺口并完成 L2。

**如果只能改三处，改这三处：**

1. **重排 T01/T07 与自举流程**：合法升 schema、先干跑后签署、检查器完成后再接完整注册口，消除自身门禁拒自身。
2. **重写属主交接与证据合同**：覆盖六个共享模块，修正红灯 evidence、非法声明夹具、重复注册断言，并把 AC-65 接进 T10。
3. **补全 M1 收口缺口及权威口径**：处理 AC-02、AC-61、拒绝留痕、码表与规模偏差，同时解开 0003 与 M1.closed 的引导循环。