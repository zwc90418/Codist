**结论：fail。rev2 修复了夹具声明与 expected 绑定，但 wiring 负例尚不能全部认定自洽。** 本次仅只读解析、比较文件与计算摘要；未运行测试、门禁或注册命令。以下按你列出的 r1 八项复核。

| r1 finding | r2 判定 |
|---|---|
| P1-01 wiring 错配 | **部分修复，保留 P1**。明显跨命令错配已修，但 W-01、W-03、W-12 仍有问题，见下文。 |
| P1-02 夹具未声明 | **关闭**。当前实际引用 **11 个**夹具，全部进入对应任务 created：T01/T02/T03/T04/T06 分别为 3/3/2/2/1 个。W-11、W-13 不使用夹具。 |
| P2-01 expected.run | **关闭**。13 个 AC 均绑定对应整模块 run；[T07](/E:/codist_run7/drawings/DRW-0001.md:2319) 为 C-04／EP-13。 |
| P2-03 progress | **部分修复，保留 P2**。总览正确、run5 已标历史，但详细表仍过期。 |
| P1-03 错误码闭集 | **保留为工具合同 P1**，无法由图纸修复；不要求作者伪造业务码。 |
| P2-04 CLI invoke／测试 e2e | **撤回原建议**。源码确实要求二者签名一致。 |
| P2-05 AST 文档 | **保留为合同文档 P2**，不是图纸修复项。 |
| P2-02 日志补注 | **保留 P2**。插件入口缺自动日志，首次失败原始输出仍缺失；不构成篡改证据。 |

**P0：未发现。**

**P1 findings**

1. **P1-01：缺字段负例仍未全部绑定目标边的实际责任。**  
   [W-01](/E:/codist_run7/drawings/DRW-0001.md:371) 把“事件缺 hash”归给 `canonical#content_hash`，但本图 [D-02](/E:/codist_run7/drawings/DRW-0001.md:753) 明确由 `ledger_shapes#validate_envelope` 负责封套字段闭集。缺字段被封套校验拒绝，并不能证明哈希边被覆盖。  
   [W-03](/E:/codist_run7/drawings/DRW-0001.md:401) 使用“缺 content 字段”，却未定义要求该字段的内容请求合同；参照实现的 [content_hash](/E:/codist_run7/tool/src/codist/canonical.py:41) 接受任意 JSON 值。  
   [W-12](/E:/codist_run7/drawings/DRW-0001.md:536) 声称缺 SQL，但命令实际给 `--sql` 传入非空文件路径，图纸未说明该参数会读取并解包 JSON。因此不能直接认定这是“缺 SQL”输入。  
   这些是图纸自身的边／输入合同问题，**不能全部归因于错误码闭集**。需明确字段所属边及参数解释，再设计负例。

2. **P1-03：业务拒绝码被图纸错误码闭集排除——工具合同缺陷。**  
   [drawing_checks.py:1624](/E:/codist_run7/tool/src/codist/drawing_checks.py:1624) 强制 negative.error_code 属于 `DRAWING_CODES`，而 [ledger_codes.py:7](/E:/codist_run7/tool/src/codist/ledger_codes.py:7) 已登记的三个账本码均不在其中；[码表说明](/E:/codist_run7/docs/DRAWING-CODES.md:375) 又要求填写“真实返回”的码。合法业务负例会因此被误拒。**作者不能修改工具／skill，这项不能要求其通过图纸修复，更不能换填虚假业务码。**

**P2 findings**

1. **P2-03：progress 详细视图仍与注册事实冲突。**  
   [总览](/E:/codist_run7/docs/progress.md:8) 已正确写 rev2 已注册、未开工，[历史标注](/E:/codist_run7/docs/progress.md:361) 也存在。但 [图纸／任务表](/E:/codist_run7/docs/progress.md:138) 为空，[验收合计](/E:/codist_run7/docs/progress.md:258) 仍写“0 条已由任务认领，126 条待出图”；应与当前 13 条已认领同步，或明确标成历史快照。

2. **P2-02：入口日志能力不一致，首次失败证据无法完整复核。**  
   [插件入口](/E:/codist_run7/plugins/codist/bin/codist.cmd:9) 直接退出，[工具入口](/E:/codist_run7/tool/bin/codist.cmd:23) 才追加 gates.log。现有 [五条补注](/E:/codist_run7/run/gates.log:64) 明确标识 `not an invocation`，没有冒充自动收据；rev2 原始输出也已保留。仍缺 rev1 首次失败原始输出，不能独立核实其全部诊断位置与数量。归因于**插件／入口缺陷及证据留存缺口**，不是账本篡改。

3. **P2-05：AST 说明遗漏冷启动豁免。**  
   [DRAWING-CODES.md:359](/E:/codist_run7/docs/DRAWING-CODES.md:359) 无条件要求测试方法按 AST 存在；[实现](/E:/codist_run7/tool/src/codist/drawing_checks.py:1132) 明确只检查已存在文件，允许 created 覆盖尚未创建的测试。这是合同文档差异，不应要求作者预写测试来迁就文档。

4. **新增：skill 给出的字段写法会被 schema 拒绝。**  
   [skill:136](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:136) 示例使用 `arch.id`，[合同](/E:/codist_run7/tool/src/codist/drawing_schema.py:51) 要求 `architecture.arch.arch_id`；[skill:251](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:251) 要求任务 `scope.modules/scope.path_prefix`，但 [TASK_KEYS](/E:/codist_run7/tool/src/codist/drawing_schema.py:33) 不允许 task.scope。这属于明确的“照教程写会失败”缺口；rev2 已采用合同允许的表达。

**P3 记录与关闭依据**

- “13 个 fixtures”应改为 **13 条负例、11 个文件夹具**；[progress:376](/E:/codist_run7/docs/progress.md:376) 的数量不准确，但未发现当前引用夹具漏声明或归错任务。
- 撤回 P2-04：[check_selfproof](/E:/codist_run7/tool/src/codist/drawing_selfproof.py:1838) 确实比较 invoke 与 e2e 签名；[_step_runs_edge](/E:/codist_run7/tool/src/codist/drawing_checks.py:417) 接受 e2e 作为候选，不能绕过前者。普通 CLI 与测试包装入口如何共同表达，仍缺清晰教程；这不证明所有 CLI 表达方式都绝对不可行。
- D-21 的 [豁免](/E:/codist_run7/drawings/DRW-0001.md:2292) 有 owner/reason，与两份 rev2 输出一致，保留 warning 即可。

忠实性核对通过：rev1→rev2 的 **64 个 steps、traces、done_when、must_not、deliverables 完全相同**；26 个 PRD case 的命令、退出码和 green 点名均保留，expected 从 7 项细化为 13 项。未发现删除 case／断言、篡改 red/green 或宣称测试已执行。

注册证据也一致：重新计算的 rev2 drawing_hash 与给定值相同；两版快照字节摘要匹配账本 json_hash，注册时间和版本匹配；账本六条事件的 seq、prev_hash、hash 均自洽，PRD／ARCH 内容摘要及计划 pin 匹配。**未发现手改痕迹，但摘要一致不能单独证明历史上绝无手工修改。**

**fail — P0：0 / P1：2 / P2：4。其中图纸自身 P1 为 1 项，另 1 项为作者无法修改的工具合同缺陷。**