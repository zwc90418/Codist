**FAIL**：现有记录表明图纸通过了 @7 静态注册门，但仍有施工合同冲突和证据时间线不一致；skill 的教学也不完整。未发现足以认定伪造执行结果的证据。本次只读，未修改文件、未运行测试或门禁。

**P0：未发现。**

未发现将未运行测试写成已运行、把 warning 冒充执行通过、将占位评审冒充独立评审。图纸明确说明文件将在施工轮创建，测试尚未执行，见 [DRW-0001.md:33](/E:/codist_run8/drawings/DRW-0001.md:33)。没有首轮图纸快照可比较，因此不能独立证明历史上“从未删过断言或步骤”。

**P1 findings**

1. **注册、签名与调用时间线不一致。**  
   证据：[REGISTRY.json:1](/E:/codist_run8/drawings/REGISTRY.json:1) 的注册时间为 **21:09:52.136+08:00**；[gates.log:64](/E:/codist_run8/run/gates.log:64) 首次失败为 **21:10**，最后 full 为 **21:22**。占位时间是 **21:12**（[placeholder.json:8](/E:/codist_run8/reviews/DRW-0001.rev1.placeholder.json:8)），confirmation 是 **21:20**（[图纸:1894](/E:/codist_run8/drawings/DRW-0001.md:1894)）。登记时间早于首轮失败、占位及签名，与“本次 full 完成注册”的叙述无法直接吻合。  
   **建议：**补充原始调用输出及实际时钟来源；若日志时间是补记时间，应明确标记。保留原记录追加解释，不手改注册表。当前不足以据此认定伪造。

2. **前序任务使用后序任务才创建的真实 CLI。**  
   证据：T03 在 [图纸:911](/E:/codist_run8/drawings/DRW-0001.md:911) 要求执行 `codist.ledger fold`，T04 在 [图纸:1129](/E:/codist_run8/drawings/DRW-0001.md:1129) 要求执行 `rotate`；但 `src/codist/ledger.py` 到 T05 才声明创建（[图纸:1401](/E:/codist_run8/drawings/DRW-0001.md:1401)），且 T05 依赖 T04。T01 的 red 也声称命中尚未交付的 append 入口。这不能靠未来文件允许声明来解决：文件可以未来创建，但必须在使用前具备承载任务。  
   **建议：**把 CLI 骨架及各子命令装配明确分配到首次使用之前，调整任务依赖和写权；保留真实入口验证。

3. **T07 的实现要求与“只集成、不改上游”冲突。**  
   证据：[图纸:1632](/E:/codist_run8/drawings/DRW-0001.md:1632) 要求“实现唯一跨段读取入口”，[图纸:1883](/E:/codist_run8/drawings/DRW-0001.md:1883) 认领 `ledger#events`；但 T07 交付物只有测试和收据（[图纸:1814](/E:/codist_run8/drawings/DRW-0001.md:1814)），`ledger.py` 属 T05，且 [图纸:1870](/E:/codist_run8/drawings/DRW-0001.md:1870) 禁止修改上游实现。作者核对记录还称 T07 “只装配与复跑”（[dry-run.md:14](/E:/codist_run8/dispatch/DRW-0001/dry-run.md:14)）。  
   **建议：**将统一读取及 events 实现交给前序 build 任务，T07 保留全入口验证；或明确重划实现交付物与写权。

4. **真实 append 证据缺少输入夹具的创建责任。**  
   证据：[图纸:1736](/E:/codist_run8/drawings/DRW-0001.md:1736) 使用 `dispatch/M1/append.json`，入口及两条 wiring 也引用它；全文没有对应创建步骤、交付物或 `created`。现有正例夹具声明的是另一个路径 `tests/fixtures/event_valid.json`（[图纸:655](/E:/codist_run8/drawings/DRW-0001.md:655)）。  
   **建议：**明确该输入的内容、生成任务和使用前准备步骤，或统一引用已有声明的夹具；不要删除 append 验证。

**P2 findings**

5. **skill 的生产/消费闭包教学不完整，且字段名有误。**  
   [SKILL.md:148](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:148) 写 `prerequisites`，图纸字段实际为 `prerequisite`；依赖顺序的权威是 `depends_on` 闭包。这里也未解释命令派生消费、`produces[].step` 必须指向 `run.id`、同一步生产和消费不算顺序证据，以及无人消费的处理。合同见 [drawing_artifact.py:11](/E:/codist_run8/tool/src/codist/drawing_artifact.py:11)、[drawing_artifact.py:201](/E:/codist_run8/tool/src/codist/drawing_artifact.py:201)。  
   **建议：**补一个完整生产→消费例子，说明显式/派生消费及 `not_consumed{owner,reason}` 的有限豁免。

6. **skill 完全漏讲 `resolution_by` 顺序。**  
   阶段 4 的入口教学止于 e2e 与 ARCH pin（[SKILL.md:135](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:135)），全文没有 `resolution_by`。码表却要求有序数组按可达链首次触达的外部属主排列，去重、排除创建者，最多八跳（[DRAWING-CODES.md:164](/E:/codist_run8/docs/DRAWING-CODES.md:164)）。  
   **建议：**补两跳以上例子、漏跳/换序反例，并直接链接对应码表。该知识目前必须另查码表，不能声称由 skill 完整教会。

7. **skill 将 created 覆盖简化过度，并遗漏部分结构判据。**  
   [SKILL.md:269](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:269) 只说“被某个任务覆盖”，缺少“不晚于引用任务”、既有文件例外，以及已存在测试的 AST 方法核验；完整要求在 [DRAWING-CODES.md:364](/E:/codist_run8/docs/DRAWING-CODES.md:364)。阶段 4 也没有明确列出 green 的可观察 token 判据、`touches` 闭集及技术选型子集规则（[码表:362](/E:/codist_run8/docs/DRAWING-CODES.md:362)、[码表:365](/E:/codist_run8/docs/DRAWING-CODES.md:365)、[码表:367](/E:/codist_run8/docs/DRAWING-CODES.md:367)）。  
   **建议：**补这些约束及码表入口；不要靠首次门禁失败发现必填合同。

8. **占位记录与进度说明的 schema、里程碑不同。**  
   [progress.md:394](/E:/codist_run8/docs/progress.md:394) 写 `codist/review-placeholder@1`、M8 债务；实际 [placeholder.json:12](/E:/codist_run8/reviews/DRW-0001.rev1.placeholder.json:12) 为 `codist/placeholder@1`，`target_milestone` 为 M1。  
   **建议：**纠正文档中的 schema；明确 M1 是制品归属还是债务目标，若债务目标确为 M8，应通过工具按正确语义生成记录。

**逐题核对结果**

1. **图纸忠实性：未发现伪造执行事实；存在上述 P1 合同冲突。**逐任务检查了四组字段，结果如下。表中行号依次为步骤、`done_when`、交付物、`expected`：

   | 任务 | 文件证据 | 检查结果 |
   |---|---|---|
   | T01 | [图纸:496](/E:/codist_run8/drawings/DRW-0001.md:496)，564、571、619 | 4 case 有 green 命令覆盖；CLI 时序问题见 P1-2 |
   | T02 | [图纸:675](/E:/codist_run8/drawings/DRW-0001.md:675)，743、750、790 | 4 case；封套与签名例外保留 |
   | T03 | [图纸:842](/E:/codist_run8/drawings/DRW-0001.md:842)，921、928、975 | 4 case；授权与 fold 断言保留，见 P1-2 |
   | T04 | [图纸:1027](/E:/codist_run8/drawings/DRW-0001.md:1027)，1139、1146、1208 | 6 case；轮转、越线、锁忙断言保留，见 P1-2 |
   | T05 | [图纸:1279](/E:/codist_run8/drawings/DRW-0001.md:1279)，1336、1343、1375 | 2 case；只读及失败副作用要求保留 |
   | T06 | [图纸:1419](/E:/codist_run8/drawings/DRW-0001.md:1419)，1498、1505、1548 | 4 case；恢复幂等与禁止掩盖损坏保留 |
   | T07 | [图纸:1618](/E:/codist_run8/drawings/DRW-0001.md:1618)，1807、1814、1854 | 2 case及全入口验证保留，见 P1-3、P1-4 |

   58 步全部列入各任务 evidence；21 件交付物均有 `produces` 或 `infrastructure`。13 AC 各由一个任务认领，26 case 均点名并有直接或整类 green 命令覆盖。PRD pin 与 [PRD 注册表:1](/E:/codist_run8/prd/REGISTRY.json:1) 一致，ARCH pin 与 [计划:2](/E:/codist_run8/docs/plan.milestones.json:2) 一致，M1 scope 对应 [计划:112](/E:/codist_run8/docs/plan.milestones.json:112)；未发现使用未注册上游的证据。

2. **证据链：调用结果一致，时间线不一致。**  
   [日志:64](/E:/codist_run8/run/gates.log:64)、[receipt:9](/F:/codist/dispatch/RUN8/receipt.md:9)、[worker-report:9](/F:/codist/dispatch/RUN8/worker-report.md:9) 均记录 `list→2、list→0、full→0`，首轮两个 `E_DELIVERABLE_INDEX`、一个 `E_TRIGGER_UNKNOWN`，即 **3 次调用、1 次非零**。未发现把非零写成零或隐藏最终七条 covers warning；没有独立原始调用流水可进一步排除漏记。时间问题见 P1-1。

3. **skill 教学：不完整。**  
   步骤四件套、交付物二选一、e2e.covers 出口、全仓负例错误码、逐 case 点名均已明确教学（[SKILL.md:129](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:129)、[SKILL.md:162](/E:/codist_run8/plugins/codist/skills/codist-flow/SKILL.md:162)）。生产/消费闭包与 created 覆盖只教了部分，resolution_by 完全遗漏，详见 P2-5～7。

4. **退化信号：未发现所列形式退化。**  
   七个 invoke 保留产品 CLI；负例使用七类具体错误码，锁忙仍为退出 4（[图纸:378](/E:/codist_run8/drawings/DRW-0001.md:378)），没有统一退成 `E_FIELD_MISSING`。26 case 有计划执行命令，不只是点名；T07 也保留全部真实 invoke（[图纸:1731](/E:/codist_run8/drawings/DRW-0001.md:1731)）。这些不消除上述可执行顺序问题。

5. **契约与沙箱现实：未发现冒充已评审或已开工。**  
   [receipt:45](/F:/codist/dispatch/RUN8/receipt.md:45) 明确披露无实现、无测试执行、无独立评审、supervisor 代签及无开工许可；[dry-run.md:3](/E:/codist_run8/dispatch/DRW-0001/dry-run.md:3) 明确作者身份。源码也规定静态检查绝不执行 case（[drawing_selfproof.py:611](/E:/codist_run8/tool/src/codist/drawing_selfproof.py:611)）。covers warning 和占位债务没有被写成行为验收通过。

**P3：建议**后续保留每次门禁的输入 hash、原始 stdout/stderr 和自动时间戳，使“未删断言、调用完整、注册对应本版”的结论可以独立复核。