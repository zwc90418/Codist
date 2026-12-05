**PASS-WITH-NOTES — P0=0 / P1=0 / P2=3 / P3=2。**

r3 的 P1、P2-1 已修；P3-1 部分修复。未发现 rev4 新增阻断问题或删减退化。全程只读，未修改文件、未运行测试套件或门禁。

**r3 指定问题复核**

| 项目 | 结论 | 证据 |
|---|---|---|
| P1：CLI 承载责任 | **已修** | [T02:854](/E:/codist_run8/drawings/DRW-0001.md:854)、[T06:1623](/E:/codist_run8/drawings/DRW-0001.md:1623) 均补 `modified`。八个子命令均有承载任务：T01 创建骨架及 append；T02 verify；T03 fold；T04 rotate；T05 read/query/events；T06 recover。 |
| P2-1：T07 测试创建归属 | **已修** | [首步:1662](/E:/codist_run8/drawings/DRW-0001.md:1662) 明确“创建 AC-07 验收测试并跑 EP-07 正例”，与 [created:1926](/E:/codist_run8/drawings/DRW-0001.md:1926) 一致。c1/c2、[断言:1901](/E:/codist_run8/drawings/DRW-0001.md:1901)、七个入口的 e2e/invoke 全部保留。 |
| P3-1：先红文案 | **部分修** | [正文:31](/E:/codist_run8/drawings/DRW-0001.md:31) 已限定 build 任务并说明 T07 例外；[worker-report.md:17](/F:/codist/dispatch/RUN8/worker-report.md:17) 仍绝对否定“把 red 改绿”。 |

**P0：未发现。**

未发现把未执行测试写成已执行、把 warning 写成行为验收 pass、把 placeholder 冒充评审通过，或声称已具备开工条件。

**P1：未发现未关闭项。**

**P2：保留三项 skill 教学缺口，仅记录。**

1. **生产／消费闭包说明仍有错误和遗漏。**  
   文件与证据：[SKILL.md:148](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:148) 写 `prerequisites` 并允许空 `consumes`；[drawing_artifact.py:117](/E:/codist_run8/tool/src/codist/drawing_artifact.py:117) 实际拒绝空数组。命令派生消费、`produces.step → run.id`、同一步不构成先生产证据及有限豁免也未完整教学。  
   建议：后续补准确字段、依赖闭包规则及完整实例。

2. **遗漏 `resolution_by` 顺序合同。**  
   文件与证据：[SKILL.md:135](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:135) 未介绍该字段；[DRAWING-CODES.md:164](/E:/codist_run8/docs/DRAWING-CODES.md:164) 要求按首次触达外部属主排序、去重、排除创建者并限制八跳。  
   建议：后续补多跳正例及漏跳、换序反例。

3. **created 与结构判据教学不足。**  
   文件与证据：[SKILL.md:269](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:269) 仅要求“某个任务”覆盖；[DRAWING-CODES.md:364](/E:/codist_run8/docs/DRAWING-CODES.md:364) 还要求不晚于引用任务，并规定既有文件例外与 AST 方法核验。green token、`touches` 闭集、技术选型子集规则也未完整说明。  
   建议：后续补齐约束并链接码表；本轮不改 skill。

**P3**

1. **worker-report 的绝对否定仍与修订事实矛盾。**  
   文件与证据：[worker-report.md:17](/F:/codist/dispatch/RUN8/worker-report.md:17) 同句保留“也没有把 red 改绿”和“rev3 的 T07 去红”。注册快照差异确认 T07/C-01 曾由 `red/1` 改为 `green/0`。这是修正验收职责，并非删减验收，但绝对否定仍不准确。  
   建议：改为“未为过门削弱断言；T07 经评审改为纯验收，保留全部 case 与入口验证”。

2. **调用完整性仍缺独立原始流水佐证。**  
   文件与证据：[gates.log:70](/E:/codist_run8/run/gates.log:70)、[receipt.md:20](/F:/codist/dispatch/RUN8/receipt.md:20) 明确 rev1 三条时间是手工补记。现存材料能相互核对，但不能独立排除漏记调用。  
   建议：后续逐调用保存输入 hash、原始 stdout/stderr、自动时间戳及退出码。

**其余核验结果**

- **闭包与接线：**显式跨任务消费均位于依赖闭包内；七个入口的声明接线可达，EP-01 的 `resolution_by=["T03"]` 正确。14 条负例命令互不相同，具体错误码及锁忙退出码 4 均保留。
- **逐 case 与步骤：**13 AC、26 case 均由所属任务点名，并有直接或整类 green 命令覆盖；58 步全部进入 evidence。T07 保留七组 e2e/invoke。
- **范围与上游：**10 REQ、13 AC 与 M1 分配及注册 PRD 一致；ARCH pin 与计划、账本及注册快照一致。
- **rev4 注册一致：**重算机器块 hash 为 `e121dbe65c6bb8bc65fe45082995ae4645da1d9aa83504a9db60ff0e95360e4c`，匹配 confirmation、placeholder、[REGISTRY.json:1](/E:/codist_run8/drawings/REGISTRY.json:1) 和[账本 seq 8](/E:/codist_run8/ledger/current.jsonl:8)。四版注册 JSON 的实际 SHA-256 均匹配对应账本 `json_hash`。
- **证据链：**日志、更正段、worker-report、receipt 一致记载 **10 次调用／1 次非零／当前 rev4**；七条 covers warning 保留，未写成行为验收通过。dry-run 与 progress 最新段也已绑定 rev4。
- **退化比较：**rev1→rev4 未删除步骤、交付物或 `expected` 断言。rev3→rev4 的任务变化仅为 T02/T06 新增修改声明及 T07 首步文案修正，未削弱入口、负例或 case。