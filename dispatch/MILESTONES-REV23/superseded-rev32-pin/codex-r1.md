**结论：FAIL。** REQ 归属、依赖、上游 pin 和规模计算通过；M7 的目标状态漏写三项需求，另有正文及证据口径不一致。

本次仅只读取证。当前 `py` 返回 `No installed Python found!`，因此使用 PowerShell 解析 JSON、读取账本并按源码复核，未重跑 Python 门或测试套件。

**1. REQ 覆盖：通过。**

独立解析 [PRD 机器块](/F:/codist/prd/PRD-0001.md:86) 和 [里程碑机器块](/F:/codist/docs/MILESTONES.draft.md:87)，得到：

- PRD：revision=32，152 条需求、152 个唯一 `req_id`，178 条 AC。
- 遗漏完整清单：**无**。
- 重复完整清单：**无**，包括跨里程碑重复和同一里程碑内重复。
- PRD 不存在的引用：**无**。
- `sum(req_refs)=152`，并集大小也是 152。

各里程碑数量依次为：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

**2. `after` 依赖：通过。**

全部 11 个节点构成以下串行链；无悬空引用、无自引用、无环：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

逐项比较 [rev22 投影](/F:/codist/docs/plan.milestones.json:7)：M1…M6、M5B、M5C 的 `after` 数组和 `from_state/to_state` 字符串完全一致。按投影的 `requirement_milestone` 还原归属、将旧 M7/M8 分别映射为 M8/M9 后，既有 139 条 REQ 归属无差异。

新 M7 接 M6，M8 接 M7，M9 接 M8，与[正文边界](/F:/codist/docs/MILESTONES.draft.md:35)一致。rev22 身份由 [账本第 235 行](/F:/codist/ledger/current.jsonl:235)的 `object.rev=22` 核实，原计划确为 10 个里程碑。

**3. M7 的 `from_state/to_state`：有问题。**

对照对象是[机器块第 320、321 行](/F:/codist/docs/MILESTONES.draft.md:320)。下表判断目标状态是否有实质对应说法；开头笼统的“REQ-140…152 落地”不能代替逐项描述。

| 权威需求 | `to_state` 对应说法 | 判断 |
|---|---|---|
| [REQ-140](/F:/codist/prd/PRD-0001.md:1746)：四类及制品/写权映射 | “四类 worker” | 有概括 |
| [REQ-141](/F:/codist/prd/PRD-0001.md:1757)：三轴、工具给 stage | “三轴派发且 stage 由工具给” | 有 |
| [REQ-142](/F:/codist/prd/PRD-0001.md:1768)：阶段序列、提交合同 | “提交合同” | 有概括；阶段序列和状态出口未展开 |
| [REQ-143](/F:/codist/prd/PRD-0001.md:1779)：制品类提交门 | “提交门（只关制品类）” | 有 |
| [REQ-144](/F:/codist/prd/PRD-0001.md:1790)：代码 worker 只读干跑 | 无 | **遗漏** |
| [REQ-145](/F:/codist/prd/PRD-0001.md:1801)：按类型通道、探针、deferred | 无 | **遗漏** |
| [REQ-146](/F:/codist/prd/PRD-0001.md:1812)：三层预算 | “三层预算” | 有 |
| [REQ-147](/F:/codist/prd/PRD-0001.md:1823)：类型 md 注入 | “类型 md 注入” | 有 |
| [REQ-148](/F:/codist/prd/PRD-0001.md:1834)：收据契约 | “收据契约” | 有 |
| [REQ-149](/F:/codist/prd/PRD-0001.md:1845)：只申请、不自裁及写权边界 | 无 | **遗漏** |
| [REQ-150](/F:/codist/prd/PRD-0001.md:1856)：激活前置、版本绑定及幂等 | “激活前置与幂等” | 有 |
| [REQ-151](/F:/codist/prd/PRD-0001.md:1867)：配置决定自评审、报告只读 | “codex 自评审边界” | 有对应，但无依据限定为 codex |
| [REQ-152](/F:/codist/prd/PRD-0001.md:1879)：教学增量及复跑收口门 | “教学门” | 有 |

**P1：目标状态遗漏 REQ-144、145、149。** 正文第 39—43 行已经列出这些能力，但机器字段未同步。应明确补入“只读干跑成功路径”“按类型通道、优先级探针及 deferred”“worker 只申请不自裁及权限拒绝留痕”，并把自评审写成配置决定的边界。

**未发现把 M8 tick 调度或 M9 三遍代码评审塞入 M7。** 激活前置和三层预算本来就在 REQ-150、146 内，自评审权限约束也不等于实现三遍代码评审。

`from_state` 也不够准确：

- [M6 的目标状态](/F:/codist/docs/MILESTONES.draft.md:280)已经包含“全局通道与探针可用”。
- [需求来源](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:53)明确已有 `codist.next` 判阶段；缺的是派发记录和 worker 合同中的强制约束。
- [来源第 147 行](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:147)明确已有 `report.md + gates.log` 收据约定，缺的是 schema。

因此应改成类似：“M6 已有全局评审通道与探针；worker 派发尚无类型映射、提交门和机器收据契约，阶段虽由 next 判定，尚未成为派发合同的强制字段。”

**4. 上游 pin 逐字一致：通过。**

读取全部 `ledger/*.jsonl` 注册事件，核得：

- [PRD 注册事件，第 242 行](/F:/codist/ledger/current.jsonl:242)：PRD-0001 rev32，`prd_hash` 为  
  `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`
- [ARCH 注册事件，第 243 行](/F:/codist/ledger/current.jsonl:243)：ARCH-0001 rev18，`arch_hash` 为  
  `fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a`

分别与草案[第 90 行](/F:/codist/docs/MILESTONES.draft.md:90)、[第 368 行](/F:/codist/docs/MILESTONES.draft.md:368)的 pin 完全一致。ARCH-0001 全部注册版本的最大值为 **18**；该事件内 `prd` 也是 PRD-0001 rev32、同一 hash。

另核实：PRD 工作机器块与注册快照 `machine` 逐字段一致；ARCH 工作文件与 rev18 注册快照的文件 SHA-256 相同。[ARCH 机器块](/F:/codist/arch/ARCH-0001.md:709)也声明 revision=18、PRD rev32。未以旧 `REGISTRY.json` 判定最新版本。

**5. `scale_hint` 自洽：通过。**

[机器字段](/F:/codist/docs/MILESTONES.draft.md:373)为 `mode=target_count`、`target=11`、`derived_count=11`，与实际数量一致。

依据[源码推导规则](/F:/codist/src/codist/milestones.py:145)，旧 `percent=10` 确实推出 `ceil(100/10)=10`；旧投影也确实采用此值。152 REQ / 178 AC 已独立计数，三段边界有[讨论记录第 7 行](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)及[派工记录第 10 行](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:10)支持。未发现为迁就 percent 而合并职责的痕迹，也未发现 rationale 中的规模数字虚构。

**附加核对：有不一致。**

- 开头“十一个里程碑，152 条需求全部有归属”正确。
- rev23 正文的 REQ 计数及 M7/M8/M9 归属正确；但[第 23 行](/F:/codist/docs/MILESTONES.draft.md:23)“既有九个里程碑”错误，应为十个，与同节“从 10 变 11”矛盾。
- [开头表格](/F:/codist/docs/MILESTONES.draft.md:7)仍只有六行，M6 写 15 条及旧目标；机器块 M6 为 30 条、“argue 只占位”。应更新完整表，或明确标为历史版本。
- 指定的 `dispatch/MILESTONES-REV23/run/01…04` 四份输出不存在；实际位于根目录 [run/](/F:/codist/run/01-ms-check.out)。01、03 为 0 字节，02 报 152 条需求，04 为 skills 检查输出。[gates.log](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:2)记录了 exit 0，但空文件本身不能证明退出码。
- 按源码手算，REQ 集合、pin、scale 的检查条件与空输出相容；状态字段只检查非空，因此不会发现上述语义遗漏。
- **不能由这份空输出推导全部 `E_MS_ARCH_*` 已清。** [check 分支](/F:/codist/src/codist/milestones.py:831)不调用 [ARCH 确认门](/F:/codist/src/codist/milestones.py:871)。当前还缺 rev32/rev18 的影响面记录，按源码降为 major；现有授权可在显式传入有效 `now` 时因 M5C/M6 交集放行，未传 `now` 则授权不可用。应另外只读调用 `arch_gate_report`，记录注入时间和实际 gate 来源，不能用 `check` 替代此证据。

## Findings

| severity | id | path | message |
|---|---|---|---|
| P1 | MS23-01 | [草案:321](/F:/codist/docs/MILESTONES.draft.md:321) | M7 目标状态遗漏 REQ-144、145、149。补入干跑、按类型通道与 deferred、worker 权限边界的可验证目标。 |
| P2 | MS23-02 | [草案:320](/F:/codist/docs/MILESTONES.draft.md:320) | 起点把已有 next 阶段判定、收据约定说成不存在或由 worker 自报。改为缺少派发合同强制约束及机器收据 schema。 |
| P2 | MS23-03 | [草案:321](/F:/codist/docs/MILESTONES.draft.md:321) | “codex 自评审”无依据缩窄 REQ-151。改为“配置决定通道、模型、rubric；worker 触发但不得改报告或 waive”。 |
| P2 | MS23-04 | [草案:23](/F:/codist/docs/MILESTONES.draft.md:23) | “既有九个”与 rev22 的十个不符，改为十个。 |
| P2 | MS23-05 | [草案:7](/F:/codist/docs/MILESTONES.draft.md:7) | 开头表格仍为旧六里程碑，M6 数量和目标过时。更新为当前十一项，或明确标记历史表。 |
| P2 | MS23-06 | [评审材料表:16](/F:/codist/dispatch/MILESTONES-REV23/review-task-r1.md:16) | 四份门输出引用目录错误。统一材料清单、命令和实际证据路径。 |
| P2 | MS23-07 | [派工合同:40](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:40) | `check` exit 0 不能证明完整 ARCH 确认门通过。补独立只读 ARCH gate 证据，记录 `now` 和授权放行来源。 |

REQ 分配和结构检查通过，但 M7 目标状态存在 P1 覆盖遗漏，必须修正后复审。
VERDICT: FAIL