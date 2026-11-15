**结论：PASS-WITH-NOTES。** 五项核心检查通过；上一轮的 P1 已解决，仍有两项 P2 证据与交接说明问题。

本轮全程只读，未写文件、未跑测试套件、未做 Git 写操作。沙箱内 `py` 返回 `No installed Python found!`，因此使用 PowerShell 独立解析 JSON、读取账本，并按源码复核判据；没有声称重跑 Python 门。

**1. REQ 覆盖：通过。**

独立解析 [PRD 机器块](F:/codist/prd/PRD-0001.md:86)与[里程碑机器块](F:/codist/docs/MILESTONES.draft.md:91)，结果：

- PRD revision=32：152 条需求、152 个唯一 `req_id`、178 条 AC。
- `sum(req_refs)=152`，并集大小=152。
- 遗漏完整清单：**无**。
- 重复完整清单：**无**，包括同一里程碑内部重复。
- PRD 之外的引用完整清单：**无**。

各里程碑数量为：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

**2. `after` 依赖：通过。**

全部节点构成单链：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

无悬空、自指或环。逐项比较[已确认投影](F:/codist/docs/plan.milestones.json:7)，M1…M6、M5B、M5C 的 `after` 数组和 `from_state/to_state` 字符串均完全一致。既有 139 条 REQ 在原 M7→M8、原 M8→M9 的映射后，归属也无差异。

[账本第 235 行](F:/codist/ledger/current.jsonl:235)确认旧计划为 rev22、10 个里程碑。新 M7 插入 M6 之后，符合[正文声明的三段边界](F:/codist/docs/MILESTONES.draft.md:39)。

**3. M7 的 `from_state/to_state`：通过。**

逐条对照 [REQ-140 起的权威需求](F:/codist/prd/PRD-0001.md:1746)与 [M7 目标状态](F:/codist/docs/MILESTONES.draft.md:325)：

| REQ | 需求要点 | `to_state` 对应说法 |
|---|---|---|
| 140 | 四类 worker、制品与写权映射 | 四类 worker；概括性覆盖 |
| 141 | 三轴、stage 由工具给 | 三轴派发且 stage 由工具给 |
| 142 | 阶段序列与提交合同 | 提交合同；阶段细节见正文第 42—43 行 |
| 143 | 制品类提交门 | 提交门（只关制品类） |
| 144 | 代码 worker 只读干跑完整成功路径 | 只读干跑成功路径 |
| 145 | 按类型通道、优先级探针、deferred | 按类型 agent 通道与优先级探针及 `dispatch.deferred` |
| 146 | 三层预算互不抵扣 | 三层预算 |
| 147 | 可选类型 md 内联注入 | 类型 md 注入 |
| 148 | 机器收据契约 | 收据契约 |
| 149 | worker 权限边界、不自裁 | worker 只申请不自裁 |
| 150 | 激活前置、版本绑定与幂等 | 激活前置与幂等 |
| 151 | 配置决定自评审、证据权限边界 | 配置决定的自评审边界 |
| 152 | 教学增量与复跑收口门 | 教学门 |

**仍缺的 REQ：无。** 这里按里程碑目标摘要判断，不要求复写每条 AC；详细验收仍以 PRD 为准。

未发现把 M8 的 tick 调度或 M9 的代码三遍评审纳入 M7。三层预算、激活合同、自评审权限本身属于上述 13 条需求；[正文第 48—55 行](F:/codist/docs/MILESTONES.draft.md:48)明确了边界。

[新的起点状态](F:/codist/docs/MILESTONES.draft.md:324)也成立：

- 与 [M6 目标](F:/codist/docs/MILESTONES.draft.md:284)的“全局通道与探针可用”一致。
- 仓库确有阶段判定实现：[next.py](F:/codist/src/codist/next.py:496)。
- [来源第 53 行](F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:53)与[第 147 行](F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:147)分别证实：已有阶段判定和散文收据约定，缺少派发强制约束与机器 schema。新措辞没有再否定这些既有能力。

**4. 上游 pin 逐字一致：通过。**

独立读取全部 `ledger/*.jsonl` 注册事件：

- [PRD 注册事件](F:/codist/ledger/current.jsonl:242)：PRD-0001 rev32，`prd_hash` 为  
  `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`
- [ARCH 注册事件](F:/codist/ledger/current.jsonl:243)：ARCH-0001 rev18，`arch_hash` 为  
  `fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a`

分别与草案的 [PRD pin](F:/codist/docs/MILESTONES.draft.md:94)、[ARCH pin](F:/codist/docs/MILESTONES.draft.md:372)逐字一致。ARCH 全部注册事件中最新版本为 **18**，该事件内的 PRD pin 同为 rev32、同一 hash。

另核实：PRD 工作机器块与 rev32 快照 `machine` 逐字段一致；ARCH 工作文件与注册事件指定的 rev18 快照文件 SHA-256 相同，[工作机器块](F:/codist/arch/ARCH-0001.md:709)也声明 revision=18。未使用旧 `REGISTRY.json` 判断最新版本。

**5. `scale_hint` 自洽：通过。**

[机器字段](F:/codist/docs/MILESTONES.draft.md:377)为 `mode=target_count`、`target=11`、`derived_count=11`，与实际 11 个一致。

152 REQ / 178 AC 已独立计数；旧投影确为 `percent=10`、`derived_count=10`，按[源码公式](F:/codist/src/codist/milestones.py:145)得到 `ceil(100/10)=10`。

三段拆分有[需求讨论第 7 行](F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)支持，操作员日期与决定记于[派工合同第 10 行](F:/codist/dispatch/MILESTONES-REV23/prompt.md:10)。未发现为了迁就 percent 而合并里程碑，也未发现 rationale 的计数或拆分理由虚构。

**附加核对与 ARCH 放行条件**

正文 rev23 的里程碑数量、REQ 数量及 M7/M8/M9 归属与机器块一致；开头“十一个里程碑、152 条需求”与[rev20 历史快照说明](F:/codist/docs/MILESTONES.draft.md:7)自洽。

`run/01-ms-check.out` 确为零字节，与成功时不打印 findings 的[实现](F:/codist/src/codist/milestones.py:831)相容。[流水第 8—11 行](F:/codist/dispatch/MILESTONES-REV23/run/gates.log:8)记录四项 exit 0；第 6 行记录删掉 REQ-147 后 exit 2。空文件本身不证明退出码，但独立集合比较及源码中的 orphan 判据支持其结果；状态字段的语义完整性则由本次人工对表核查。

**ARCH 证据只能支持“指定时点、依赖授权的 ARCH 子门放行”。**

[独立输出](F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.txt:1)确实包含：

- `now=None`：两项 `E_MS_ARCH_HOLD`，`gate=null`。
- `now=2026-11-16T02:30:00+08:00`：`findings=[]`、`gate.kind=grant`。

源码与授权文件支持这一结果：

- 当前 rev32/rev18 缺影响面记录，按 [fail-closed 规则](F:/codist/src/codist/arch_impact.py:811)作为 major。
- [授权](F:/codist/arch/grants/GRANT-M5C-M6-2026-11-12.json:3)范围为 M5C/M6，到期为 **2026-11-30T23:59:59+08:00**。
- 当前[匹配规则](F:/codist/src/codist/arch_impact.py:991)采用计划里程碑与授权范围相交，因此命中 M5C/M6；没有 `now` 时授权不可用。
- [`check`](F:/codist/src/codist/milestones.py:831)不调用 ARCH 确认门；[`confirm`](F:/codist/src/codist/milestones.py:874)还会检查 ARCH 门及后续评审门。

因此不能据此宣称 major hold 已解除、M7/M8/M9 获得派工授权，或完整 `confirm` 已通过。正式确认应使用实际确认时点重新判定，不能沿用固定历史时间绕过到期。

**这些条件应写入评审记录或回执；遗漏属于 P2 的交接证据不完整。** 本轮任务说明已区分两条路径，但原派工合同仍有混淆，见 Findings。

**上一轮 7 条 findings 复核**

| id | 结论 | 证据 |
|---|---|---|
| MS23-01 | 已解决 | 草案第 325 行补入 REQ-144、145、149 |
| MS23-02 | 已解决 | 第 324 行承认已有 next 判阶段，明确缺机器合同 |
| MS23-03 | 已解决 | 第 325 行改为配置决定的自评审边界 |
| MS23-04 | 已解决 | 第 27—35 行改为“既有十个”及“原 M7/M8” |
| MS23-05 | 已解决 | 第 7—9 行明确历史快照与现行口径 |
| MS23-06 | 已解决 | 本轮材料表第 53 行与根目录四份输出一致 |
| MS23-07 | 部分解决 | 独立证据、`now`、grant 来源已补；原合同第 40 行仍声称 `check` 可证明 `E_MS_ARCH_*` 全清 |

## Findings

| severity | id | path | message |
|---|---|---|---|
| P2 | MS23-07 | [prompt.md:40](F:/codist/dispatch/MILESTONES-REV23/prompt.md:40) | 原合同仍将 `check` exit 0 表述为 `E_MS_ARCH_*` 全清，与独立门证据不一致。补充更正说明；回执记录实际 `now`、grant ID、来源、M5C/M6 范围和到期时间，明确 hold 未清、正式确认需重判。 |
| P2 | MS23-08 | [review-task-r2.md:23](F:/codist/dispatch/MILESTONES-REV23/review-task-r2.md:23)、[05-arch-gate.txt:1](F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.txt:1) | “所列代码的真实输出”不准确：两次直接 `print(arch_gate_report(...))` 应输出 tuple，文件却是六行 `now/findings/gate` 格式，findings 也经过转换；文件还含 117 个 U+FFFD，中文授权来源已损坏。提供实际使用的完整只读命令，以 UTF-8 重新捕获，或明确标注摘要转换方式并保留原始输出。核心 ASCII 判定已由源码和授权文件交叉核实。 |

核心覆盖、依赖、状态边界、上游 pin 与规模均通过，无 P0/P1；保留两项 P2 证据及交接说明问题。
VERDICT: PASS-WITH-NOTES