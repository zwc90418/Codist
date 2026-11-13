**FAIL**：r1 四项 P1 中，两项已修、两项部分修复；另发现 T07 红绿步骤的新冲突。当前 **P0=0、P1=3、P2=4**。本次只读，未修改文件、未运行测试套件或 codist 门禁。

**P0：未发现。**

未发现把未执行测试冒充已执行、把 warning 冒充行为验收通过，或声称已具备开工条件。

**P1 findings**

1. **CLI 承载只修了一部分，报告与机器块不符。**  
   **文件与证据：**[DRW-0001.md:675](/E:/codist_run8/drawings/DRW-0001.md:675) 已将 `ledger.py` 的创建归 T01；但 T03 的 [declarations:1029](/E:/codist_run8/drawings/DRW-0001.md:1029)、T04 的 [declarations:1269](/E:/codist_run8/drawings/DRW-0001.md:1269) 均没有 `modified`，只有 [T05:1429](/E:/codist_run8/drawings/DRW-0001.md:1429) 有。T03/T04 仍要求执行真实 fold/rotate，子命令装配的修改责任没有落实。与 [worker-report.md:21](/F:/codist/dispatch/RUN8/worker-report.md:21) 所称三者均已声明不符。  
   **建议：**补齐首次调用前的子命令装配步骤、修改声明及验证；同步更正报告。

2. **W-01 仍使用无人创建的输入，P1-4 未闭合。**  
   **文件与证据：**[DRW-0001.md:290](/E:/codist_run8/drawings/DRW-0001.md:290) 的 W-01 e2e 仍为 `append --event dispatch/M1/append.json`；全文没有该输入的创建责任。[图纸:680](/E:/codist_run8/drawings/DRW-0001.md:680) 声明的是 `tests/fixtures/event_valid.json`。入口、其他相关 wiring 和 T07 已换路径，但这一处遗漏了。[progress.md:405](/E:/codist_run8/docs/progress.md:405)、[worker-report.md:23](/F:/codist/dispatch/RUN8/worker-report.md:23) 的“删掉”声明不成立。  
   **建议：**统一 W-01 输入路径，保留真实 append 验证，并重新核对报告。

3. **新增：T07 要求先红，再仅靠复跑转绿，缺少转绿动作。**  
   **文件与证据：**[DRW-0001.md:1648](/E:/codist_run8/drawings/DRW-0001.md:1648) 要求已由 T05 交付的 events 因业务断言失败而退出 1；[图纸:1659](/E:/codist_run8/drawings/DRW-0001.md:1659) 下一步仅“复跑 T05 已落地的入口”，却要求包含同一用例的整类测试退出 0，随后同一方法也必须退出 0。期间没有声明装配、修复或故障注入与恢复动作；T07 又禁止修改上游实现。  
   **建议：**把实现所需的红绿证明放回负责实现的任务，或明确合法的集成装配／故障恢复动作；保留 AC-07 断言和全部入口验证。

**r1 四条 P1 的逐项结论**

| 原问题 | 状态 | 核验结果 |
|---|---|---|
| P1-1 时间线 | **已修，限记录一致性** | rev1 placeholder 为 `13:09:34Z`，注册为 `13:09:52.136Z`；rev2 confirmation 为 `13:17:15Z`、placeholder 为 `13:17:18Z`、注册为 `13:17:23.718Z`。见两个 [placeholder](/E:/codist_run8/reviews/DRW-0001.rev1.placeholder.json:8)、[rev2 placeholder](/E:/codist_run8/reviews/DRW-0001.rev2.placeholder.json:8)、[confirmation](/E:/codist_run8/drawings/DRW-0001.md:1921)、[REGISTRY](/E:/codist_run8/drawings/REGISTRY.json:1)。[更正说明](/E:/codist_run8/run/gates.log:70) 明确原三条时刻是手记；[progress](/E:/codist_run8/docs/progress.md:402) 承认 rev1 签署时间晚于注册，没有改称“签前”。真实生成时刻仍缺独立原始记录佐证。 |
| P1-2 CLI 承载 | **部分修** | T01 创建、T05 修改已落实，T03/T04 修改声明缺失。EP-01 可达链的外部属主只有 T03，`resolution_by=["T03"]` 顺序仍正确。 |
| P1-3 T07 越权 | **已修，另有新问题** | 不再认领 `ledger#events`，不再要求实现读取；EP-07 的 `created_by=T05` 与 `ledger#read` 属主一致。T07 保留全部七个 invoke 和七个 e2e。新增红绿冲突见上。 |
| P1-4 输入夹具 | **部分修** | `event_valid.json` 有创建声明，但 W-01 仍残留 `dispatch/M1/append.json`。 |

**P2 findings**

1. **新增负例复用不能证明两条边。**  
   **文件与证据：**[DRW-0001.md:294](/E:/codist_run8/drawings/DRW-0001.md:294) 与 [图纸:489](/E:/codist_run8/drawings/DRW-0001.md:489) 的 W-01/W-14 使用完全相同的缺授权命令，但目标分别是 `artifact_io#check_evidence`、`ledger#main`。[W-14:483](/E:/codist_run8/drawings/DRW-0001.md:483) 又明确拒绝发生在“进入证据核对之前”，因此不能同时证明 W-01 的目标边。源码允许说明包含“同一条命令”便消除复用 warning，并不核验这一语义，见 [drawing_checks.py:1608](/E:/codist_run8/tool/src/codist/drawing_checks.py:1608)。  
   **建议：**给 W-01 提供能够到达证据核对的负例及对应拒绝码。这是新的证据退化信号，不能用“无 warning”消除。

2. **保留 r1：skill 的生产／消费闭包教学不完整。**  
   **文件与证据：**[SKILL.md:148](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:148) 仍写 `prerequisites`，且错误允许空 `consumes` 数组；实际非空约束见 [drawing_artifact.py:117](/E:/codist_run8/tool/src/codist/drawing_artifact.py:117)。命令派生消费、`produces.step` 指向 `run.id`、同一步不算先生产、无人消费豁免也未完整说明。  
   **建议：**后续补完整生产消费实例及准确字段合同；本轮不改 skill。

3. **保留 r1：skill 漏讲 `resolution_by`。**  
   **文件与证据：**[SKILL.md:135](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:135) 的入口教学没有这一字段；[DRAWING-CODES.md:164](/E:/codist_run8/docs/DRAWING-CODES.md:164) 却规定首次触达顺序、去重、排除创建者及八跳上限。  
   **建议：**后续补多跳正例、换序／漏跳反例与码表链接。

4. **保留 r1：skill 的 created 与结构判据教学不足。**  
   **文件与证据：**[SKILL.md:269](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:269) 仍只要求“某个任务”覆盖，未说明“不晚于引用任务”、既有文件例外及 AST 方法核验；也未完整列出 green token、`touches` 闭集与技术选型子集规则，详见 [DRAWING-CODES.md:362](/E:/codist_run8/docs/DRAWING-CODES.md:362)。  
   **建议：**后续补齐规则及定位入口。

r1 的 P2-8 文案问题已修：[progress.md:394](/E:/codist_run8/docs/progress.md:394) 已使用 `codist/placeholder@1`，并明确解释 M1 制品归属与 M8 债务偿还安排。

**P3：证据溯源仍需加强。**

[receipt.md:29](/F:/codist/dispatch/RUN8/receipt.md:29) 明确调用记录为手工追加；现有材料缺每次调用的原始 stdout/stderr、输入 hash 和自动时间戳。因此可以确认现存记录相互一致，不能独立证明没有漏记调用。建议后续逐调用自动保存这些证据。

**其余核验结果**

- **产物闭包：未发现新的显式 `E_ARTIFACT_UNPRODUCED`／`E_ARTIFACT_UNUSED` 风险。**新增 `ledger#main` 有 T07 消费；显式跨任务消费均位于依赖闭包内。这不消除上述 CLI 装配缺口。
- **逐 case、scope、ARCH pin：未发现。**13 AC 各由一个任务认领，26 case 均点名并有直接或整类 green 命令覆盖；58 步全部进入 evidence。PRD／ARCH pin 与登记引用一致，M1 scope 未漂移。
- **调用与版本记录：未发现错计。**日志、receipt、worker-report 均为六次调用、一次非零；保留七条 covers warning，没有把 rev2 写成 rev1。两版注册 hash 与账本 seq 5/6 一致；两份注册 JSON 的实际 SHA-256 也分别匹配账本 `json_hash`。
- **删减退化：未发现。**对比 rev1、rev2 注册快照，未删除步骤、case、断言或交付物；交付物由 21 增至 22，wiring 由 13 增至 14。新增风险是上述负例复用和 T07 转绿动作缺失。