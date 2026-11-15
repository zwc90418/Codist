五项核心检查通过；发现 **1 条 P2、1 条 P3**，均涉及配套说明。全程只读，未运行测试套件、未执行 Git 写操作。

本轮对象：`docs/MILESTONES.draft.md`，17833 字节，SHA-256：
`2580a737570149d76508b384236705693200bd7d023b9a91200786a1131182bb`。

**1. REQ 覆盖：通过。**

独立解析 PRD 与里程碑机器块，结果为：

```text
PRD req_id 数量 / 唯一数量：152 / 152
sum(req_refs) / 并集数量：152 / 152
遗漏：[]
重复（含同一里程碑内部）：[]
PRD 之外的 REQ：[]
```

各里程碑数量依次为：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

证据：[PRD 机器块](/F:/codist/prd/PRD-0001.md:88)、[里程碑分配](/F:/codist/docs/MILESTONES.draft.md:99)。

**2. `after` 依赖：通过。**

实际依赖是一条完整链：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

悬空、自指、环均为空。M1…M6、M5B、M5C 的 `after`、`from_state`、`to_state` 与[已确认投影](/F:/codist/docs/plan.milestones.json:7)逐字一致。

投影将需求归属存于 `requirement_milestone`；按此结构比较，原有 139 条归属无变化，只有原 M7/M8 改名为 M8/M9。两者标题和起止状态也保持不变。新增 M7 接 M6，M8 接新 M7，M9 接 M8，与[正文边界](/F:/codist/docs/MILESTONES.draft.md:39)一致。

账本最后一次确认是 [seq235、plan rev22](/F:/codist/ledger/current.jsonl:235)，本次仍是待确认的 rev23。

**3. M7 的 from/to_state：通过。**

逐条对照 [M7 目标状态](/F:/codist/docs/MILESTONES.draft.md:325)：

| REQ／PRD 证据 | 目标状态对应说法 |
|---|---|
| [REQ-140](/F:/codist/prd/PRD-0001.md:1748) | 四类 worker；类型映射在正文第 41 行明确 |
| [REQ-141](/F:/codist/prd/PRD-0001.md:1759) | 三轴派发、stage 由工具给 |
| [REQ-142](/F:/codist/prd/PRD-0001.md:1770) | 提交合同；阶段序列、进入 reviewing 在正文第 42 行展开 |
| [REQ-143](/F:/codist/prd/PRD-0001.md:1781) | 提交门只关制品类 |
| [REQ-144](/F:/codist/prd/PRD-0001.md:1792) | 只读干跑成功路径 |
| [REQ-145](/F:/codist/prd/PRD-0001.md:1803) | 按类型通道、优先级探针、`dispatch.deferred` |
| [REQ-146](/F:/codist/prd/PRD-0001.md:1814) | 三层预算 |
| [REQ-147](/F:/codist/prd/PRD-0001.md:1825) | 类型 md 注入 |
| [REQ-148](/F:/codist/prd/PRD-0001.md:1836) | 收据契约 |
| [REQ-149](/F:/codist/prd/PRD-0001.md:1847) | worker 只申请不自裁 |
| [REQ-150](/F:/codist/prd/PRD-0001.md:1858) | 激活前置与幂等 |
| [REQ-151](/F:/codist/prd/PRD-0001.md:1869) | 配置决定的自评审边界 |
| [REQ-152](/F:/codist/prd/PRD-0001.md:1881) | 教学门 |

**仍缺的 REQ：无。** 目标是里程碑摘要，具体约束由引用的 PRD 承接。

没有把 M8 的 tick 调度、重试裁决或 M9 的三遍代码评审写入 M7。三层预算与自评审边界本来就是 REQ-146/151，不属于越界增加。

[from_state](/F:/codist/docs/MILESTONES.draft.md:324)承认已有全局通道、探针和 `codist.next` 阶段判定，与 [M6 终点](/F:/codist/docs/MILESTONES.draft.md:284)、[next 实现](/F:/codist/src/codist/next.py:496)、[通道探针实现](/F:/codist/src/codist/review_channel.py:977)相符。现有 [DispatchSpec](/F:/codist/src/codist/dispatch.py:63)仍缺 worker 类型等新合同字段；未搜到提交门或 `worker-receipt` 实现。

**4. 上游 pin：通过；Python API 调用有环境限制。**

题目指定的两条 `py -c` 均实际尝试，均返回：

```text
No installed Python found!
```

按允许的 PowerShell 替代路径解析全部 `ledger/*.jsonl`，打印结果：

```text
ARCH_MAX_REV=19
ARCH_HASH=9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d
PRD_MAX_REV=33
PRD_HASH=133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5
```

这些值与草案两组 pin 逐字一致。[seq244](/F:/codist/ledger/current.jsonl:244)注册 PRD rev33；[seq245](/F:/codist/ledger/current.jsonl:245)注册 ARCH rev19，并引用相同的 PRD rev33/hash，三方一致。

另核实：

- PRD 工作机器块与 rev33 快照逐叶比较，差异为零。
- ARCH 工作文件与 rev19 快照文件 SHA-256 相同。
- PRD rev32→33 仅变更 revision、confirmation。
- ARCH rev18→19 除 PRD pin 外，还变更 revision、title、confirmation；组件、模块、层、ADR 等未变。因此题面的“只把 PRD pin 换掉”只能理解为架构实质内容不变。

**钉 rev18 会触发 `E_MS_ARCH_STALE`。** [源码](/F:/codist/src/codist/milestones.py:404)取已注册 ARCH 最大版本，发现 `18 < 19` 即报错；该判据在确认门执行，普通 `check` 不执行它。`latest_revision` 的取最大值逻辑见[读取面](/F:/codist/src/codist/review_store.py:1049)。以上不是声称 Python API 已成功运行。

**5. `scale_hint` 自洽：通过。**

[机器字段](/F:/codist/docs/MILESTONES.draft.md:377)为 `mode=target_count`、`target=11`、`derived_count=11`，实际也是 11。

独立解析得到 152 REQ、178 AC；[旧投影](/F:/codist/docs/plan.milestones.json:243)确为 `percent=10`、`derived_count=10`。新增 M7、顺延两项后数量增加一，未合并旧里程碑。

三分边界在[来源讨论](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)已有记录，2026-11-16 的决定由[派工合同](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:10)记载。rationale 没有把 152/178 伪装成能数学推出 11 的公式，也未发现虚构拆分。

**另外核对**

- **正文一致。** [开头及历史表说明](/F:/codist/docs/MILESTONES.draft.md:3)明确现行是 11 项、152 REQ，六行表仅为历史快照；rev23 的 M7/M8/M9 归属与机器块一致。
- **输出与流水相容。** `01-ms-check.out`、`03-arch-check.out` 均为零字节；成功且无 findings 时，[milestones check](/F:/codist/src/codist/milestones.py:847)和 [arch check](/F:/codist/src/codist/arch.py:72)允许空输出、exit 0。propose 输出 rev33／152 条；[doctor 输出](/F:/codist/run/04-doctor.out:1)列出六片 skill 和 32 条命令核对成功。与[最终四条流水](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:31)的 exit 0 一致；中途 exit 2 也被保留，未冒充最终结果。
- **ARCH hold 未解除。** [原始证据](/F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.json:7)显示：无 `now` 时两条 HOLD；示例时点下为 `kind=grant, impact=major`。JSON 与 TXT 展示转换一致，均无 U+FFFD。现行源码按计划里程碑与授权范围的**交集**判命中，因此 M5C/M6 授权可以放行整份计划的确认门，但不授予 M7/M8/M9 派工权限，见[判据](/F:/codist/src/codist/arch_impact.py:991)。
- **正式确认条件。** 必须用真实确认时点传入 `now`，不能复用示例时间；现有 [GRANT-M5C-M6-2026-11-12](/F:/codist/arch/grants/GRANT-M5C-M6-2026-11-12.json:3)范围是 M5C/M6，截止 `2026-11-30T23:59:59+08:00`，到达截止时刻即不可用。此外还须通过最终字节的评审记录门。
- **旧记录的适用性。** 旧三轮 Markdown 已进入 `superseded-rev32-pin/`，新[题面](/F:/codist/dispatch/MILESTONES-REV23/review-task-r1.md:19)明确标注作废。旧“最新 ARCH=18”“旧哈希与当前字节相同”“registration 已通过”均不能沿用；覆盖和边界结论本轮重新核实成立。现存 [机器评审记录](/F:/codist/reviews/MILESTONES.rev23.review.json:12)仍绑定旧哈希 `a2c0e895…` 和 32/18 pin，尚未完成本轮更新；这符合题面“本轮评审后再绑定”的待办，但正式确认前必须重新生成，不能只改旧记录的哈希。

## Findings

| severity | id | path | message |
|---|---|---|---|
| P2 | MS23-PIN-01 | [prompt.md:14](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:14)、[prompt.md:92](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:92) | 活跃合同仍要求 pin 32/18，更正段还把当前证据描述为旧版本对，与定稿及已覆盖更新的证据不一致。追加定稿补记：明确旧 pin 指令失效，现行是 33/19，并更新证据对应关系。 |
| P3 | MS23-09 | [prompt.md:90](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:90)、[arch_gate_probe.py:54](/F:/codist/dispatch/MILESTONES-REV23/work/arch_gate_probe.py:54) | “只读／未改任何仓库文件”仍不准确：脚本第 59、70 行写入两份证据。改为“只读被评制品与账本，仅写指定证据文件”，同步生成的 note。沿用旧轮未解决的措辞问题。 |

五项核心检查通过，无 P0/P1；保留一条 P2 说明不一致和一条 P3，正式确认仍需更新评审绑定并按真实时点重判授权。
VERDICT: PASS-WITH-NOTES