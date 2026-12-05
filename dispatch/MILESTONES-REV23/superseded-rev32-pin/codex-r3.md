五项核心检查通过；上一轮两条 P2 已解决。本轮发现一条 P3 措辞问题：**P0=0、P1=0、P2=0、P3=1**。

全程只读，未跑测试、未做 Git 写操作。本环境 `py` 返回 `No installed Python found!`；以下采用独立 JSON 解析、集合比较及源码核对，未声称重新执行 Python 门禁。

**1. REQ 覆盖：通过。**

独立解析 [PRD 机器块](/F:/codist/prd/PRD-0001.md:86)与[里程碑机器块](/F:/codist/docs/MILESTONES.draft.md:91)：

- PRD rev32：152 条需求、152 个唯一 `req_id`、178 条 AC。
- `sum(req_refs)=152`，并集大小为 152，与 PRD 全集相等。
- 遗漏完整清单：**无**。
- 重复完整清单：**无**，包括同一里程碑内部重复。
- PRD 之外的 REQ 完整清单：**无**。

各里程碑数量：M1=32、M2=24、M3=17、M4=12、M5=7、M5B=7、M5C=3、M6=30、M7=13、M8=2、M9=5。

**2. `after` 依赖：通过。**

11 个节点形成以下单链，无悬空、自指、环：

`M1 → M2 → M3 → M4 → M5 → M5B → M5C → M6 → M7 → M8 → M9`

与[已确认投影](/F:/codist/docs/plan.milestones.json:7)逐字段比较，M1…M6、M5B、M5C 的 `after`、`from_state`、`to_state` 均逐字一致。原 M7/M8 顺延后的状态保持一致；既有 139 条需求按改名映射比较，归属差异为空。

[账本](/F:/codist/ledger/current.jsonl:235)最新确认计划为 rev22、10 个里程碑。新增 worker M7、督导顺延 M8、代码评审顺延 M9，与[正文边界](/F:/codist/docs/MILESTONES.draft.md:39)一致。

**3. M7 的 `from_state/to_state`：通过。**

逐条对照 [PRD 的 REQ-140…152](/F:/codist/prd/PRD-0001.md:1746)与 [M7 目标状态](/F:/codist/docs/MILESTONES.draft.md:325)：

| REQ | 权威需求要点 | `to_state` 对应说法 |
|---|---|---|
| REQ-140 | 四类 worker、制品与写权映射 | 四类 worker；正文补明类型映射 |
| REQ-141 | 三轴派发、工具给定阶段 | 三轴派发且 stage 由工具给 |
| REQ-142 | 阶段序列、提交合同 | 提交合同；正文补明阶段序列与 reviewing |
| REQ-143 | 制品类提交门 | 提交门（只关制品类） |
| REQ-144 | 代码 worker 只读干跑完整路径 | 只读干跑成功路径 |
| REQ-145 | 按类型通道、优先级探针、退避 | 按类型 agent 通道与优先级探针及 `dispatch.deferred` |
| REQ-146 | 三层预算互不抵扣 | 三层预算 |
| REQ-147 | 可选类型 md 内联注入 | 类型 md 注入 |
| REQ-148 | 机器收据契约 | 收据契约 |
| REQ-149 | worker 权限边界 | worker 只申请不自裁 |
| REQ-150 | 版本绑定的激活前置与幂等 | 激活前置与幂等 |
| REQ-151 | 配置决定自评审、报告权限边界 | 配置决定的自评审边界 |
| REQ-152 | 教学增量与复跑收口门 | 教学门 |

**仍缺的 REQ：无。** 这是里程碑目标摘要的覆盖判断，详细验收仍以 PRD 为准。

没有把 M8 的督导 tick 调度或 M9 的代码三遍评审写进 M7。[正文](/F:/codist/docs/MILESTONES.draft.md:48)明确排除两者；预算合同、激活合同、自评审权限本身属于上述 13 条需求。

[`from_state`](/F:/codist/docs/MILESTONES.draft.md:324)与 [M6 目标](/F:/codist/docs/MILESTONES.draft.md:284)相容：已有全局通道和探针，以及 [`next` 阶段判定](/F:/codist/src/codist/next.py:496)。仓库存在 [review 通道实现](/F:/codist/src/codist/review_channel.py:977)，但在 `src/` 未找到新 worker 类型、提交门、`worker-receipt@1` 等实现标识；这也与[来源记录的现状](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:147)一致。草案没有再把散文收据约定误说成完全没有收据。

**4. 上游 pin 逐字一致：通过。**

独立解析 `ledger/*.jsonl` 注册事件，得到：

- [PRD 注册事件](/F:/codist/ledger/current.jsonl:242)：PRD-0001 rev32，`prd_hash=ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`。
- [ARCH 注册事件](/F:/codist/ledger/current.jsonl:243)：ARCH-0001 rev18，`arch_hash=fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a`。

两组 `{id,rev,hash}` 与草案完全一致；ARCH-0001 全部注册事件的最大版本为 **18**，其 `prd` pin 同为 PRD-0001 rev32、同一 hash。

另外，PRD 工作机器块与 rev32 快照逐字段比较无差异；ARCH 工作文件声明 revision=18，且与账本指定的 rev18 快照 SHA-256 相同。未用旧 `REGISTRY.json` 判断最新版本。

**5. `scale_hint` 自洽：通过。**

[机器块](/F:/codist/docs/MILESTONES.draft.md:377)为 `mode=target_count`、`target=11`、`derived_count=11`，实际节点数也是 11。

152 REQ / 178 AC 已独立计数；旧投影为 `percent=10`、`derived_count=10`，与[源码公式](/F:/codist/src/codist/milestones.py:145)的 `ceil(100/10)=10` 一致。三段拆分有[需求讨论](/F:/codist/reqdiscuss/codist/2026-11-15-m7-worker.md:7)及[派工合同](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:10)支持。实际保留既有节点并新增 M7，没有为迁就 percent 而合并里程碑；未发现 rationale 夸大或虚构。

正文 `rev23` 的数量、REQ 归属、M7/M8/M9 边界与机器块一致。开头现行 11 个、152 条需求，与[表前明确标注的历史快照](/F:/codist/docs/MILESTONES.draft.md:7)不矛盾。

`run/01-ms-check.out` 确为零字节。[源码](/F:/codist/src/codist/milestones.py:831)在非 JSON 模式且 findings 为空时不打印内容、返回 0，因此与[流水记录](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:8)相容。空文件本身不能证明完整覆盖；本轮已通过第 1 问的独立多重集合比较复核，额外检查了源码重复归属判据未覆盖的“同一里程碑内部重复”。

**上一轮两条 P2 的复核**

**MS23-07：已解决。**

[补记](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:79)明确区分 `check` 与 ARCH 确认门，并写出了：

- 示例 `now=2026-11-16T02:30:00+08:00`；
- grant ID、来源、M5C/M6 范围；
- 到期时间 `2026-11-30T23:59:59+08:00`；
- major hold 未清、M7/M8/M9 没有单独派工授权；
- 正式确认必须按真实时点重判，回执须记录上述信息。

这些说明与 [`check` 路径](/F:/codist/src/codist/milestones.py:831)、[`confirm` 路径](/F:/codist/src/codist/milestones.py:874)及[授权匹配规则](/F:/codist/src/codist/arch_impact.py:991)一致。

当前 `report.md` 不存在。**评审落盘后再写回执合规，不要求提前写。** [派工模板](/F:/codist/docs/DISPATCH-TEMPLATE.md:27)明确禁止提前创建报告；最终回执是否完整仍应在其产生后验收，本轮不把未来回执算成已完成证据。

**MS23-08：已解决。**

[脚本](/F:/codist/dispatch/MILESTONES-REV23/work/arch_gate_probe.py:47)直接保存返回的 `findings`、`gate`，没有重写其字段。[JSON](/F:/codist/dispatch/MILESTONES-REV23/run/05-arch-gate.json:9)完整保留 `code/severity/path/message/fix`。

独立核对结果：

- JSON 与脚本声明的序列化格式一致。
- 按脚本展示规则从 JSON 重建文本，统一换行后与 `.txt` 全文一致。
- 两份文件的 **U+FFFD 计数均为 0**。
- 无 `now` 时两条 HOLD、示例时点下 grant 放行，与源码及授权文件一致。
- [流水](/F:/codist/dispatch/MILESTONES-REV23/run/gates.log:13)已记录具体脚本命令与 exit 0。

严格说，**TXT 仍是展示转换**：省略 findings 的 `severity`、`fix`，不是完整原始返回；JSON 则保留完整数据。现在转换逻辑可读、原始字段可查，满足上一轮修复要求。这里是静态一致性复核，未执行会写盘的脚本。

## Findings

| severity | id | path | message |
|---|---|---|---|
| P3 | MS23-09 | [prompt.md:90](/F:/codist/dispatch/MILESTONES-REV23/prompt.md:90)、[arch_gate_probe.py:54](/F:/codist/dispatch/MILESTONES-REV23/work/arch_gate_probe.py:54) | “只读；未改任何仓库文件”不准确：脚本第 59、70 行会写入仓库内的两份证据。建议改为“只读被评制品与账本，仅写指定证据文件”，同步更新生成的 note。此措辞不影响门判定及证据内容。 |

五项核心问题通过，上一轮两条 P2 已解决；仅保留一条 P3 措辞问题，不代表正式确认门已通过。
VERDICT: PASS-WITH-NOTES