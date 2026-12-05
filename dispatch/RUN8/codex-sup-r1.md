**FAIL**。记录显示图纸已通过静态门禁并注册，但存在证据时间矛盾、施工顺序与产物缺口；skill 的 `@7` 教学也不完整。本次仅只读检查，未修改文件、未运行测试或重跑门禁。

**P0：未发现可以确认的不诚实、伪造执行结果或故意删断言。** 时间矛盾按 P1 处理，不据此直接认定造假。

**P1 findings**

1. **注册时间与三次调用、签名、占位记录对不上。**  
   证据：[gates.log:64](/E:/codist_run8/run/gates.log:64) 记录首次 list 为北京时间 21:10，full 为 21:22；[REGISTRY.json:1](/E:/codist_run8/drawings/REGISTRY.json:1) 的注册时间却是 `13:09:52.136Z`，即北京时间 **21:09:52**，早于首次 list。它也早于 [placeholder:8](/E:/codist_run8/reviews/DRW-0001.rev1.placeholder.json:8) 的 21:12 和 [图纸签名:1894](/E:/codist_run8/drawings/DRW-0001.md:1894) 的 21:20。工具确实将事件时间写入注册索引，见 [drawing.py:1094](/E:/codist_run8/tool/src/codist/drawing.py:1094)。  
   **建议修法：** 用原始进程输出与事件记录解释时间来源；人工补记时间应明确标为补记时间。不能直接改注册表或账本来消除矛盾。

2. **CLI 的创建、使用和集成职责不闭合。**  
   证据：[图纸:916](/E:/codist_run8/drawings/DRW-0001.md:916)、[1134](/E:/codist_run8/drawings/DRW-0001.md:1134) 要求 T03、T04 成功运行 `codist.ledger`，其文件却到 [T05:1401](/E:/codist_run8/drawings/DRW-0001.md:1401) 才声明创建；T05 又依赖 T04。T01 的 red 还声称经 append 触发断言，但 append 的解析属主在 T03，见 [499](/E:/codist_run8/drawings/DRW-0001.md:499)、[190](/E:/codist_run8/drawings/DRW-0001.md:190)。此外，T07 [1632](/E:/codist_run8/drawings/DRW-0001.md:1632) 要“实现唯一跨段读取入口”，其交付物仅为测试和记录，却在 [1870](/E:/codist_run8/drawings/DRW-0001.md:1870) 禁止修改上游实现。  
   **建议修法：** 明确 CLI 骨架及各子命令的生产任务，先完成可调用入口再消费；将 `events` 的实现归入明确的 build 任务，或调整 T07 的职责、交付物和修改范围。保留全部验收断言。

3. **真实 append 入口使用了没有生产者的夹具。**  
   证据：[图纸:1736](/E:/codist_run8/drawings/DRW-0001.md:1736) 使用 `dispatch/M1/append.json`；它也用于 EP-01 和 wiring。当前文件不存在，全部 `deliverables`、`created` 与步骤中均没有它的生成安排。已有声明是另一个文件 `tests/fixtures/event_valid.json`，见 [655](/E:/codist_run8/drawings/DRW-0001.md:655)。  
   **建议修法：** 为该输入声明生产任务、生成步骤及有效事件前提，或统一使用已经声明且符合入口前提的夹具。这是未来产物缺口，不是已执行证据造假。

**P2 findings**

1. **skill 错写空 `consumes`，且没有教全生产/消费闭包。**  
   证据：[SKILL.md:148](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:148) 写“可为空数组”，但 [drawing_artifact.py:117](/E:/codist_run8/tool/src/codist/drawing_artifact.py:117) 明确对空数组报 `E_FIELD_OUT_OF_RANGE`。同处还把跨任务错误统称为 `E_STEP_CONSUMES_BEFORE_PRODUCE`；实际闭包外生产者报 `E_CONSUME_OUTSIDE_DEPENDENCY`，见 [400](/E:/codist_run8/tool/src/codist/drawing_artifact.py:400)。skill 未完整解释显式产物必须被消费及 `not_consumed{owner,reason}` 的限定用途，见源码 [467](/E:/codist_run8/tool/src/codist/drawing_artifact.py:467)。  
   **建议修法：** 教明“无消费时省略键”，补齐生产者、消费者、依赖闭包、同任务严格先后和合法豁免的完整例子。

2. **skill 漏讲 `resolution_by`，并把 created 覆盖说得过宽。**  
   证据：阶段 4 的入口教学 [SKILL.md:135](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:135) 未解释 `resolution_by`；码表 [164](/E:/codist_run8/docs/DRAWING-CODES.md:164) 则要求首次触达顺序、去重、排除创建者、最多八跳及无环。skill [269](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:269) 只说由“某个任务”created 覆盖，漏掉创建不得晚于引用、既有文件例外、未来文件暂缓 AST 方法检查，实际规则见 [drawing_checks.py:1129](/E:/codist_run8/tool/src/codist/drawing_checks.py:1129)。  
   **建议修法：** 增加有序解析链实例及 created 的时间、存在性规则，并明确引用码表 §8.16、§8.21。

3. **skill 的第一组 red 示例缺少必需的真实调用边。**  
   证据：[SKILL.md:152](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:152) 的 `expect` 只有 `AssertionError` 和 AC 编号；[drawing_checks.py:510](/E:/codist_run8/tool/src/codist/drawing_checks.py:510) 要求它点名真实入口或 wiring 节点，否则报 `E_STEP_INTENT`。后面的示例虽补了入口，前例仍会误导照抄者。  
   **建议修法：** 统一示例，给出真实 CLI、测试 `e2e.covers`、red/green 和调用边之间的完整对应关系。

4. **T01 对 AC-09/c1 的预期复述弱于上游。**  
   证据：[图纸:624](/E:/codist_run8/drawings/DRW-0001.md:624) 仅要求同一事件重复计算相等；[PRD:1787](/E:/codist_run8/prd/PRD-0001.md:1787) 要求更换机器身份及重新签名后 hash 不变。图纸保留了 AC 引用与原测试目标，因此不能直接认定删除原断言，但当前 `expected` 不足以表达完整判据。  
   **建议修法：** 明确写出机器身份变化、重签名和内容 hash 不变的观察项。

**P3：无额外 finding。**

五个题目的核对结果如下。

**1．图纸忠实性——逐任务结果**

已逐项查看各任务的 `steps[].expect`、`done_when.evidence/fail`、`deliverables[].produces` 和 `expected`。

| 任务 | 核对结果 |
|---|---|
| [T01:490](/E:/codist_run8/drawings/DRW-0001.md:490) | AC-09、AC-04 的 case、red、反例及生产声明保留；存在上述入口顺序和 AC-09 表达问题。 |
| [T02:669](/E:/codist_run8/drawings/DRW-0001.md:669) | AC-02、AC-106 正反步骤完整；未发现伪造执行或删除 case。真实 verify 入口仍受 CLI 创建顺序问题影响。 |
| [T03:836](/E:/codist_run8/drawings/DRW-0001.md:836) | AC-01、AC-03 的断言及失败副作用保留；真实 fold 使用早于 CLI 创建。 |
| [T04:1021](/E:/codist_run8/drawings/DRW-0001.md:1021) | AC-05、AC-107、AC-101 均有正反步骤与失败条件；真实 rotate 使用早于 CLI 创建。 |
| [T05:1273](/E:/codist_run8/drawings/DRW-0001.md:1273) | AC-08 保留只读、UPDATE、多语句拒绝要求；未发现执行结果造假。 |
| [T06:1413](/E:/codist_run8/drawings/DRW-0001.md:1413) | AC-06、AC-108 保留缺失缓存、不一致 HEAD、恢复幂等及结构损坏反例；未发现断言退化。 |
| [T07:1605](/E:/codist_run8/drawings/DRW-0001.md:1605) | AC-07 与七入口复跑保留；存在实现职责冲突及 append 输入缺口。 |

未发现将未来源码、测试写成当前已存在。PRD pin 与 [注册表:1](/E:/codist_run8/prd/REGISTRY.json:1) 一致，ARCH pin 与 [计划:3](/E:/codist_run8/docs/plan.milestones.json:3) 一致，M1 scope 对应 [计划:112](/E:/codist_run8/docs/plan.milestones.json:112) 的归属；未发现把未注册上游冒作依据的证据。

**2．证据链——结果摘要一致，时间不一致。**

[gates.log:64](/E:/codist_run8/run/gates.log:64)、[worker-report:9](/F:/codist/dispatch/RUN8/worker-report.md:9)、[receipt:9](/F:/codist/dispatch/RUN8/receipt.md:9)、[progress:378](/E:/codist_run8/docs/progress.md:378) 均记载 **3 次调用、1 次非零**：

- 首次 list：退出 2，两个 `E_DELIVERABLE_INDEX`、一个 `E_TRIGGER_UNKNOWN`。
- 第二次 list：退出 0，七个 covers warning。
- full：退出 0并注册，仍有 covers warning。

未发现将 warning 写成零 warning，或将一次非零写成零次。上述文件之间未发现漏列调用；但人工补记日志不能独立证明不存在其他调用，且注册时间矛盾尚未解释。

**3．skill 教学——不足以单独提供完整、无矛盾的指导。**

步骤四件套、交付物二选一、`e2e.covers` 出口、全仓负例码、逐 case 点名已有说明；生产/消费闭包、created 覆盖、`resolution_by` 顺序存在上述错误或遗漏。完整码表能补部分缺口，不能消除 skill 中“空 consumes 合法”和不合格示例的误导。

**4．退化信号——未发现明确的过门退化。**

入口仍为产品 CLI，负例保留七类业务错误码；case 不只点名，还安排了方法或整类测试命令。七入口 invoke 也保留在 T07。未发现把 red 改绿、统一退成 `E_FIELD_MISSING` 的证据。没有首轮图纸快照可比较，因此“从未删除步骤或交付物”只能确认作者如此报告，不能独立追溯证明。

**5．契约与沙箱——执行边界披露诚实，但未来可执行性仍有缺口。**

[图纸:37](/E:/codist_run8/drawings/DRW-0001.md:37)、[dry-run:3](/E:/codist_run8/dispatch/DRW-0001/dry-run.md:3)、[receipt:45](/F:/codist/dispatch/RUN8/receipt.md:45) 明确披露无实现和测试、未执行证据、作者核对非独立干跑、占位非评审通过、代签非 operator 亲签。源码 [drawing_selfproof.py:611](/E:/codist_run8/tool/src/codist/drawing_selfproof.py:611) 也确认静态检查不执行 case。**未发现将 covers warning、占位债务或 supervisor 代签写成“已评审／已具备开工条件”。**