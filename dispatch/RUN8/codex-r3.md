**FAIL — P0=0 / P1=1 / P2=4 / P3=2。**  
r2 指定的三条 P1 均已修，但完整复核发现同类 CLI 装配遗漏仍存在于 T02/T06。本次只读，未修改文件、未运行测试套件或门禁。

**r2 三条 P1 复核**

| 项目 | 结论 | 证据 |
|---|---|---|
| T03/T04 CLI 装配 | **已修** | [T03:1038](/E:/codist_run8/drawings/DRW-0001.md:1038)、[T04:1289](/E:/codist_run8/drawings/DRW-0001.md:1289) 均新增 `modified`；骨架仍由 [T01:675](/E:/codist_run8/drawings/DRW-0001.md:675) 创建。EP-01 可达链的外部属主仅 T03，`resolution_by=["T03"]` 正确。 |
| W-01 输入与负例 | **已修** | [W-01:290](/E:/codist_run8/drawings/DRW-0001.md:290) 使用 `event_valid.json`；负例使用独立的 `event_evidence_with_drive.json / E_PORT_PATH`，T01 已声明创建。图纸全文不再出现 `dispatch/M1/append.json`，引用的夹具路径均有创建声明。 |
| T07 红绿矛盾 | **已修** | [C-01:1655](/E:/codist_run8/drawings/DRW-0001.md:1655) 改为 green 验收；AC-07 两个 case、[断言:1894](/E:/codist_run8/drawings/DRW-0001.md:1894)、七个入口的 e2e/invoke 全部保留。另有测试创建说明问题，见 P2-1。 |

**P0：未发现。**

未发现将测试未执行写成已执行、将 warning 冒充行为验收通过，或声称已具备开工条件。

**P1**

1. **CLI 装配遗漏仍存在于 verify/recover。**  
   **文件与证据：**[DRW-0001.md:845](/E:/codist_run8/drawings/DRW-0001.md:845)、[1611](/E:/codist_run8/drawings/DRW-0001.md:1611)：T02/T06 分别创建封套、恢复模块，均未声明修改 `src/codist/ledger.py`。T01 只承诺骨架与 append，T03/T04/T05 的修改理由分别覆盖 fold、rotate、read/query/events，没有任务明确承担 verify/recover 的 CLI 装配；但 [T06/C-07:1522](/E:/codist_run8/drawings/DRW-0001.md:1522) 已要求真实 `codist.ledger recover` 成功，T07 也要求两个入口成功。  
   **建议：**明确 T02/T06 的 CLI 修改责任及首次使用前的装配步骤；若骨架负责预装配，则在 T01 明确路由与后续实现接入合同。保留真实入口验证。

**P2**

1. **T07 首步“复跑已交付 e2e”与测试创建归属不一致。**  
   **文件与证据：**[DRW-0001.md:1655](/E:/codist_run8/drawings/DRW-0001.md:1655) 称复跑 T05 已交付的 EP-07 正例 e2e；但对应测试由 [T07/D-01:1870](/E:/codist_run8/drawings/DRW-0001.md:1870) 在 C-01 生产，并由 [T07:1919](/E:/codist_run8/drawings/DRW-0001.md:1919) 声明创建，T05 未交付该测试。生产者存在，但首步操作说明没有准确描述创建动作。  
   **建议：**改为“创建 AC-07 验收测试，然后验证 T05 已交付入口”，保持纯验收及现有断言。

2. **保留：skill 的生产／消费闭包教学有误且不完整。**  
   **文件与证据：**[SKILL.md:148](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:148) 使用 `prerequisites`，并允许空 `consumes`；[drawing_artifact.py:117](/E:/codist_run8/tool/src/codist/drawing_artifact.py:117) 实际拒绝空数组。命令派生消费、`produces.step → run.id`、同一步不构成先生产证据及无人消费豁免也未完整说明。  
   **建议：**后续补准确字段与完整实例；本轮仅记录。

3. **保留：skill 漏讲 `resolution_by`。**  
   **文件与证据：**[SKILL.md:135](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:135) 未介绍该字段；[DRAWING-CODES.md:164](/E:/codist_run8/docs/DRAWING-CODES.md:164) 要求首次触达顺序、去重、排除创建者及八跳上限。  
   **建议：**后续补多跳正例及漏跳、换序反例。

4. **保留：skill 的 created 与结构判据教学不足。**  
   **文件与证据：**[SKILL.md:269](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:269) 只要求“某个任务”覆盖；[DRAWING-CODES.md:364](/E:/codist_run8/docs/DRAWING-CODES.md:364) 还要求不晚于引用任务，并规定既有文件例外、AST 方法核验。green token、`touches` 闭集、技术选型子集规则也未完整介绍。  
   **建议：**后续补齐规则与码表入口，不在本轮修改 skill。

**P3**

1. **去红后的概括性文案未同步。**  
   **文件与证据：**[DRW-0001.md:31](/E:/codist_run8/drawings/DRW-0001.md:31) 仍称“每个任务先写一条会红的测试”；[worker-report.md:17](/F:/codist/dispatch/RUN8/worker-report.md:17) 同句出现“没有把 red 改绿”和“T07 去红”。快照差异明确显示 T07/C-01 从 red/1 改为 green/0。  
   **建议：**限定为 build 任务，明确 T07 是经评审纠正的纯验收例外，避免使用绝对否定。

2. **调用证据仍缺独立原始流水。**  
   **文件与证据：**[gates.log:70](/E:/codist_run8/run/gates.log:70) 承认 rev1 时刻为手工补记；[receipt.md:18](/F:/codist/dispatch/RUN8/receipt.md:18) 同步披露。现存材料可核对记录一致性，但无法独立排除漏记调用。  
   **建议：**后续逐调用保存输入 hash、原始 stdout/stderr、自动时间戳及退出码。

**其余核验结果**

- **闭包与可达性：**显式跨任务消费均在依赖闭包内；七个入口的声明接线均可达，EP-01 顺序正确。14 条负例命令互不相同，保留具体错误码及锁忙退出 4；这不等于已执行验证。
- **case 与范围：**13 AC、26 case 均由所属任务点名并有直接或整类 green 命令覆盖；58 步全部进入 evidence。M1 scope、PRD/ARCH pin 与登记事实一致。
- **注册与账本：**重算 rev3 机器块 hash 为 `7715a7e1…`，匹配 confirmation、placeholder、REGISTRY 和账本 **seq 7**。三版注册 JSON 的实际 SHA-256 分别匹配 seq 5/6/7 的 `json_hash`。
- **证据计数：**日志、更正段、worker-report、receipt 一致记载 **8 次调用、1 次非零**；当前版本为 rev3，七条 covers warning 保留，未被写成行为验收 pass。
- **退化比较：**rev2→rev3 未删除步骤、交付物或 `expected` 断言；26 case、七组入口验证保留。T07 去红属于修正原矛盾，未发现为过门删除验收要求的证据。