五项核心检查通过；旧 pin 冲突已解决。但发现 **1 条新的 P2：ARCH 门禁证据已落后于当前影响面记录**。原 P3 保留。

只读取证，未写文件、未跑测试套件、未执行 Git 写操作。定稿仍为 17833 字节，SHA-256 与上一轮一致：

`2580a737570149d76508b384236705693200bd7d023b9a91200786a1131182bb`

**1. REQ 覆盖：通过。**

独立解析 [PRD 机器块](/F:/codist/prd/PRD-0001.md:88)与[里程碑机器块](/F:/codist/docs/MILESTONES.draft.md:99)，得到：

- PRD：152 条、152 个唯一 `req_id`；178 条 AC。
- `sum(req_refs)=152`，并集大小 152。
- 漏项 `[]`；重复 `[]`；越界 `[]`。
- 各节点计数：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

**2. `after` 与既有状态：通过。**

11 个节点形成单链：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

悬空、自指、环均为空。与[已确认投影](/F:/codist/docs/plan.milestones.json:7)比较，M1…M6、M5B、M5C 的 `after/from_state/to_state` 逐字一致；既有 139 条需求归属仅发生原 M7/M8 → M8/M9 的改名。账本最后确认仍为 [seq235、rev22](/F:/codist/ledger/current.jsonl:235)。

**3. M7 的 from/to_state：通过，无遗漏、无写超。**

[起点描述](/F:/codist/docs/MILESTONES.draft.md:324)保留已有通道、探针与阶段判断能力，与 [DispatchSpec](/F:/codist/src/codist/dispatch.py:63)、[阶段判断实现](/F:/codist/src/codist/next.py:496)相符。[目标状态](/F:/codist/docs/MILESTONES.draft.md:325)及[正文展开](/F:/codist/docs/MILESTONES.draft.md:41)逐条承接如下：

| PRD 需求 | M7 对应内容 |
|---|---|
| REQ-140 | 四类 worker、类型映射 |
| REQ-141 | 三轴派发、stage 由工具给 |
| REQ-142 | 阶段序列、提交合同、进入 reviewing |
| REQ-143 | 仅制品类适用提交门 |
| REQ-144 | 只读干跑完整成功路径 |
| REQ-145 | 按类型通道、优先级探针、deferred |
| REQ-146 | 三层互不抵扣预算 |
| REQ-147 | 类型 md 注入 |
| REQ-148 | worker-receipt 收据契约 |
| REQ-149 | worker 只申请、不自裁 |
| REQ-150 | 激活前置、版本绑定与幂等 |
| REQ-151 | 配置决定自评审边界 |
| REQ-152 | 教学增量与冷启动复跑门 |

权威条文见 [REQ-140 起](/F:/codist/prd/PRD-0001.md:1748)。M8 的 tick／重试裁决、M9 的代码三遍评审被明确排除；预算与自评审接口本身属于 REQ-146/151，不构成越界。

**4. 上游 pin：通过；ARCH 门禁证据另有 P2。**

遍历 `ledger/*.jsonl`，最新注册为 [PRD seq244](/F:/codist/ledger/current.jsonl:244) 的 rev33、[ARCH seq245](/F:/codist/ledger/current.jsonl:245) 的 rev19。重算机器块内容哈希得到：

- PRD：`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`
- ARCH：`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`

均与定稿、账本及 ARCH 内嵌 PRD pin 一致。工作文件也与已注册快照一致。

[源码](/F:/codist/src/codist/milestones.py:404)明确以 `revision < max(registered)` 产生 `E_MS_ARCH_STALE`，因此 ARCH 18 会被该判据拒绝。此判据属于 `arch_gate_report`，普通 `check` 不执行它。

现有四条输出与 [gates.log 最后四次 EXIT 0](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:31)相容；但不能据此推出当前 ARCH 确认门结果。当前环境 `py` 返回 `No installed Python found!`，上述门禁结论来自源码与输入核对，未冒称 API 已重跑。

**5. `scale_hint`：通过。**

[字段](/F:/codist/docs/MILESTONES.draft.md:377)为 `mode=target_count、target=11、derived_count=11`，实际节点也是 11。152 REQ／178 AC 数量准确；旧投影确为 `percent=10、derived_count=10`。本次新增一个节点、顺延两个节点，没有合并既有里程碑；拆分边界也见[来源讨论](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)。

**上一轮 findings 复核**

- **MS23-PIN-01：已解决。** [补记](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:109)明确废止第 14 行旧指令，第 135 行将前文全部 32/18 表述限定为历史，因此第 45、48、59 行也不再构成活跃 pin 指令。第 40 行已由第 79 节纠正，不能解释为确认门通过。[baseline](/F:/codist/dispatch/MILESTONES-REV23/run/baseline.md:1)是派工时快照，可保留。旧三轮记录确在归档目录。不过，补记中的“判定结论不变”存在下述新问题。
- **MS23-09：未解决，保留 P3；接受“记录不改”。** [合同第 56 行](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:56)明确允许该收口方式。probe 的两处 `write_text` 仅写指定证据文件，未发现其改写被评制品或账本；不准确的是“未改任何仓库文件”的措辞，无依据升级为 P1/P2。

## Findings

| severity | id | path | message |
|---|---|---|---|
| P2 | MS23-PIN-02 | [prompt.md:126](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:126)、[05-arch-gate.json:14](/F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.json:14) | 补记与证据仍宣称当前为 `major hold`、依赖 M5C/M6 grant；但当前 [33/19 影响面记录](/F:/codist/arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json:41)已为 `level=none`。独立重算其 diff 哈希与记录一致，ARCH 两版内容哈希匹配账本，相关结构无差异。按 [level_state](/F:/codist/src/codist/arch_impact.py:806)、[放行分支](/F:/codist/src/codist/arch_impact.py:1296)及[标签分支](/F:/codist/src/codist/arch_impact.py:1365)，当前该门应为 `kind=none, impact=none`。旧证据可作历史，不能继续代表当前状态。需由 worker 重采两种 now 情形、更新补记并复审。 |
| P3 | MS23-09 | [prompt.md:90](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:90)、[arch_gate_probe.py:54](/F:/codist/dispatch/MILESTONES-REV23/work/arch_gate_probe.py:54) | “只读／未改任何仓库文件”仍与第 59、70 行写证据文件不符。按合同保留记录，不升级。 |

五项核心通过，P0/P1=0；仍有新 P2 证据时效问题及既有 P3，尚未满足合同要求的 P2 归零收口条件。
VERDICT: PASS-WITH-NOTES