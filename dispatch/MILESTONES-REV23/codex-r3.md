五项核心检查通过；上一轮 P2 已解决，剩余 1 条 P3，按合同允许记录不改。

本轮只读取证，未写文件、未跑测试套件、未做 Git 写操作。草案为 **17833 字节**，重算 SHA-256 与 r1/r2 记录一致：`2580a737570149d76508b384236705693200bd7d023b9a91200786a1131182bb`。当前 `py` 不可用，以下门禁结论来自源码、输入及已有输出核对，未冒称重跑 API。

**1. REQ 覆盖：通过。**

独立解析 [PRD 机器块](/F:/codist/prd/PRD-0001.md:88)及[里程碑机器块](/F:/codist/docs/MILESTONES.draft.md:99)：

- PRD：152 条、152 个唯一 `req_id`；178 条 AC。
- `sum(req_refs)=152`，并集大小 152。
- 漏项 `[]`；重复 `[]`；越界 `[]`。
- 各节点计数：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

**2. `after` 与既有状态：通过。**

11 个节点形成单链：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

悬空、自指、环均为空。与[已确认投影](/F:/codist/docs/plan.milestones.json:7)逐字段比较，M1…M6、M5B、M5C 的 `after/from_state/to_state` 全部逐字一致；既有需求归属仅发生原 M7/M8 → M8/M9 的顺延。账本最后确认仍是 [seq235、rev22](/F:/codist/ledger/current.jsonl:235)。

**3. M7 的 from/to_state：通过，无遗漏、无写超。**

[起点及目标状态](/F:/codist/docs/MILESTONES.draft.md:324)与[正文展开](/F:/codist/docs/MILESTONES.draft.md:41)，逐条对应 [PRD REQ-140…152](/F:/codist/prd/PRD-0001.md:1748)：

| REQ | M7 对应内容 |
|---|---|
| 140 | 四类 worker 与类型映射 |
| 141 | 三轴派发，stage 由工具给 |
| 142 | 固定阶段序列、提交合同与 reviewing |
| 143 | 提交门仅关制品类 |
| 144 | 只读干跑完整成功路径 |
| 145 | 按类型通道、优先级探针、deferred |
| 146 | 三层互不抵扣预算 |
| 147 | 类型 md 注入 |
| 148 | worker-receipt 收据契约 |
| 149 | worker 只申请、不自裁 |
| 150 | 激活前置、版本绑定与幂等 |
| 151 | 配置决定自评审边界 |
| 152 | 收口教学增量与冷启动复跑门 |

起点保留已有通道、探针和工具判阶段能力，与现有实现相符。正文明确将 tick／重试裁决归 M8、代码三遍评审归 M9；预算接口及自评审边界属于 REQ-146/151，不构成越界。[来源讨论](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)也明确采用这三项边界。

**4. 上游 pin 与 ARCH 门：通过。**

遍历 `ledger/*.jsonl`，最新注册确为 [PRD seq244：rev33](/F:/codist/ledger/current.jsonl:244)、[ARCH seq245：rev19](/F:/codist/ledger/current.jsonl:245)。独立重算内容哈希：

- PRD：`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`
- ARCH：`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`

均与草案 pin、账本、注册快照一致；ARCH 内嵌 PRD pin 也一致。[确认门源码](/F:/codist/src/codist/milestones.py:404)明确对 `revision < max(registered)` 报 `E_MS_ARCH_STALE`，故 ARCH 18 会被拒绝；普通 `check` 不执行此确认门。

当前 33/19 影响面记录唯一、`level=none`。复核 ARCH 18/19 的组件、模块、层、ADR 等内容无差异；重算 diff 与记录一致，`diff_sha256` 匹配。按 [放行分支](/F:/codist/src/codist/arch_impact.py:1296)及[标签分支](/F:/codist/src/codist/arch_impact.py:1365)，两种 `now` 情形均应得到：

`findings=[]`、`gate={"kind":"none","impact":"none"}`

这与现有 [JSON](/F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.json:5)、[TXT](/F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.txt:3)完全相符。[流水](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:31)保留最终四条验收命令的 `EXIT 0` 及重采记录；01/03 输出为空，02 显示 rev33／152 条，04 显示 skills 核对结果。以上不等于正式 `confirm` 已完成。

**5. `scale_hint`：通过。**

[机器字段](/F:/codist/docs/MILESTONES.draft.md:377)为 `mode=target_count、target=11、derived_count=11`，与实际 11 个节点一致。152 REQ／178 AC 数量准确；旧投影确为 `percent=10、derived_count=10`。新增 M7、顺延两个节点，没有为迁就百分比合并里程碑，rationale 自洽。

**上一轮 findings 复核**

- **MS23-PIN-02：已解决。** 两份最新证据已对应当前 33/19、`level=none`。[定稿补记](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:107)明确取代旧“更正”段的证据和 major-hold 结论，写明不需要 grant；同时明确 pin 为 33/19、ARCH 18 不得再钉。因此前文旧值不再构成现行指令。归档目录的 [README](/F:/codist/dispatch/MILESTONES-REV23/superseded-rev32-pin/README.md:3)明确标注“历史，不是当前结论”，并逐项限定旧报告、三轮评审和门证据的用途。
- **MS23-09：未解决，保留 P3；接受记录不改。** [合同第 56 行](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:56)明确规定“P3 记录不改”。probe 确实写两份指定证据文件，因此“未改任何仓库文件”不准确；未见其改写被评制品或账本，不升级严重级别。

## Findings

| severity | id | path | message |
|---|---|---|---|
| P3 | MS23-09 | [arch_gate_probe.py:54](/F:/codist/dispatch/MILESTONES-REV23/work/arch_gate_probe.py:54) | “未改任何仓库文件”与第 59、70 行写入证据文件不符，该措辞也进入两份输出；按合同保留记录。 |

五项核心通过，P0/P1/P2 均为 0，仅余合同允许记录不改的 P3。
VERDICT: PASS-WITH-NOTES