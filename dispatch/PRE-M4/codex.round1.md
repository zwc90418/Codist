P0=0 P1=1 P2=3

[P1] 判据1：#39“校验器缺两条码”只有前半得到证明，整条勾选关闭不成立。  
依据：[TODO.md:90](/F:/codist/docs/TODO.md:90)、[todo-triage.md:49](/F:/codist/dispatch/PRE-M4/todo-triage.md:49) 的原要求还包含“machine 的 run 必须断言内容”。但所引 `E_RED_NO_EXPECT` 只检查 red 步骤是否填写 `expect`，见 [drawing_checks.py:232](/F:/codist/src/codist/drawing_checks.py:232)；machine 检查只核 run 存在并列入 evidence，见 [drawing_task.py:277](/F:/codist/src/codist/drawing_task.py:277)。引用的测试也未证明后半要求。  
处置：阻塞。该条保留未关闭，或补齐后半要求的真实关闭证据；同步清账统计。

[P2] 判据1：两处测试数量写旧，但对应功能证据存在。  
依据：[todo-triage.md:11](/F:/codist/dispatch/PRE-M4/todo-triage.md:11) 写 `NewRevisionPinsLatestTest` 有 6 个用例，实际静态数为 **8**；[todo-triage.md:19](/F:/codist/dispatch/PRE-M4/todo-triage.md:19) 写 amend 有 19 个用例，实际为 **20**。同样错误出现在 [TODO.md:35](/F:/codist/docs/TODO.md:35)、[TODO.md:44](/F:/codist/docs/TODO.md:44) 和生成脚本第 84、125 行。  
处置：不阻塞关闭结论；校正文档和脚本中的数量。

[P2] 判据2：交接表把 DRW-0004 rev5 的 schema 误写成 `@6`。  
依据：[HANDOFF_TWO_MACHINES.md:55](/F:/codist/docs/HANDOFF_TWO_MACHINES.md:55) 写 `@6`；实际 [DRW-0004.md:5](/F:/codist/drawings/DRW-0004.md:5) 为 `codist/drawing@5`，注册产物 `drawings/DRW-0004.rev5.json` 同为 `@5`。revision 5、hash `713236ae…` 和 seq151 均正确。  
处置：不阻塞；交接表改为实际 schema `@5`。

[P2] 判据5：新派工文仍把不存在的 rev5 review 路径列作证据候选。  
依据：[prompt.md:45](/F:/codist/dispatch/PRE-M4/prompt.md:45) 引用了 `reviews/DRW-0004.rev5.md`；文件存在性检查为 false。[TODO.md:167](/F:/codist/docs/TODO.md:167) 和 [todo-triage.md:64](/F:/codist/dispatch/PRE-M4/todo-triage.md:64) 已如实说明不存在，并改指真实 A3 报告，未伪造关闭记录。  
处置：不阻塞已有关闭证据；派工文补明该路径不存在及实际记录位置。

判据1的 26 条逐项复核如下，编号沿用清账表；“通过”仅表示关闭证据可只读复核，不表示本轮执行了测试：

- **#1 REQ-37：通过，数量有上述 P2。** [test_prd_revision.py:727](/F:/codist/tests/test_prd_revision.py:727) 起覆盖旧 revision、新 revision 钉旧 PRD、钉最新 PRD。
- **#2 七条新码：通过。** `src/codist/codes.py:61`、`drawing_codes.py:151/165/168/171/174/177` 均有对应码；`tests/test_drawing_codes_have_fix.py:34` 检查 fix。
- **#3 六块实现：通过。** `prd_checks.py:218`、`checklist.py:37`、`drawing_schema.py:34`；`test_drawing_relations.py:88/141/200`、`test_milestones.py:84/94` 有对应检查。
- **#4 DRW-0001 重出：通过。** `drawings/DRW-0001.md:187` 为 rev28，REGISTRY 与账本 seq154 一致。
- **#5 里程碑初次划分确认：通过。** plan 有 M1–M6 全序和 90 条归属；账本有 17 条确认事件。后续 PRD rev17 尚未确认已另列欠账，未混成已完成。
- **#7 REQ-40：通过。** `test_skip_resume.py:74/129/210/244/380` 覆盖复活、事件形状、依赖改指、跨图及顺序；确为 5 类、31 用例。
- **#8 五码及预算码：通过。** `drawing_codes.py:299` 起五个码齐全；`flow_model.py:32` 包含 `BLOCK_AMEND_BUDGET`；`PRD-0001.md:407` 已取消字面数量。
- **#9 drawing amend：通过，数量有上述 P2。** `test_drawing_amend.py:60/107/139/248/321` 有版本、范围、冻结、事务及 CLI 证据；本轮 `amend --help` exit 0。
- **#10 PRD 回溯：通过。** 同 #1；本轮 `prd_revision scan --help` exit 0。
- **#11 REQ-36：通过。** `test_multi_drawing.py:49/89/132` 覆盖跨图依赖、环及拓扑顺序。
- **#16 plan 认领：通过。** `DRW-0001.md:3024/3036` 移交 plan_model/plan；`DRW-0004.md:179/323` 有相应入口和步骤。
- **#32 切段透明需求：通过。** `PRD-0001.md:676/1841` 为 REQ-47/AC-63；`test_ledger_read.py:18` 有切段前后消费者一致性用例。
- **#35 历史读取需求：通过。** 同 REQ-47/AC-63，需求与验证命令均存在。
- **#36 recovered 发起者：通过。** `PRD-0001.md:687` 定义角色及幂等键；`test_ledger_recover.py:113/264/279` 有对应断言。
- **#37 环境谓词：通过。** `checklist.py:212` 实现；`test_contract_checklist.py:258` 检查真假两态。
- **#38 空段语义：通过。** `PRD-0001.md:709/1868` 已认领；`test_ledger_e2e.py:170` 有空 current 幂等用例。
- **#39 校验器两条码：不通过。** 见上述 P1。
- **#40 import 迁移规则：通过。** `PRD-0001.md:720/1877` 定义 REQ-51/AC-67。
- **#41 import_only 判定器：通过。** `scope_drift.py:192` 的判定入口存在；`test_scope_drift.py:58/61/266/297` 覆盖正反例及只读 CLI。
- **#44 claims 条款级：通过。** [A2/report.md:15](/F:/codist/dispatch/M3/A2/report.md:15) 的 1129／738／391 与正式 JSON 一致；`test_claims_strict.py` 确为 47 用例；本轮 strict 检查 exit 0。
- **#48 REQ-74：通过。** `test_drawing_reopen.py:142/361/376/425` 覆盖解冻、任务类别、受理内容冻结、模块回收；`DRAWING-CODES.md:239` 登记三码；注册证据为 seq150/151。
- **#49 --help 弱证据：通过。** `DRW-0004.md:136/779` 已换为真实 `check --stage list`。
- **#51 §9.3 错误码映射：通过。** `M2-EXECUTABILITY-DESIGN.md:423` 起明确列出码与检查落点。
- **#52 CLI 家族：通过。** `test_entry_relabel.py:348/369/375` 覆盖不同子命令及旗标；`DRAWING-CODES.md:225` 明写同 CLI 家族。
- **#53 CLI 家族重复项：通过。** 同 #52；A6a 和 A6a-fix 报告均存在，后者第 246 行记录无未处置 P0/P1。
- **#54 REQ-74／弱证据重复项：通过。** 同 #48/#49；[A3/report.md:15](/F:/codist/dispatch/M3/A3/report.md:15) 有实现、测试及评审记录，注册事实由账本补证。

判据2其余数字核对：

- 静态 `^\s*def test_`：**1808**；与 TODO 第 7 行、triage 第 73 行一致。
- TODO 相对 HEAD：**56/44 → 30/70**，新增勾选 **26**。
- `ledger/current.jsonl`：**165** 条；第 164、165 行均为 `milestone.closed M3`。
- `milestones.confirmed`：共 **17** 条；最新为第 **85** 行、plan **rev6**、`prd_rev=16`。
- `docs/plan.milestones.json:59`：钉 PRD **rev17**。
- 交接 §0 第 45 行、§1 第 57/58 行：**1808／165／1808** 一致；第 64 行保留 **149／1270** 历史快照。
- REGISTRY 与账本一致：DRW-0001 **rev28/seq154**、0002 **rev25/seq157**、0003 **rev16/seq158**、0004 **rev5/seq151**。
- **`plan --check` 本次未复现 exit 0**：实际 Python 3.12 执行在 `ledger_store.py:386` 打开 `ledger/.lock` 时因只读权限失败，exit 1。历史 exit 0 记录在 `dispatch/M3/B6/report.md:44`；不能将历史记录当成本次通过。

判据3：**无 P0/P1/P2**。  
依据：[design-notes.md:10](/F:/codist/dispatch/PRE-M4/design-notes.md:10) 明确 (a) 留 M4 首轮，验收在第 29 行；第 43 行为督导“不接”决定；第 58、64 行为 G-1 留 M4+、按需升契约。[设计文档:376](/F:/codist/docs/M2-EXECUTABILITY-DESIGN.md:376) 明写“设计件：未完成”，第 384 行只是摘要及引用。没有宣称已改图纸、closure 或 arch 契约。  
处置：无需修改。

判据4：**无 P0/P1/P2**。  
依据：开始及结束的 `git status --porcelain` 均只出现三份允许文档和 `dispatch/PRE-M4/`；`git diff --stat` 为三份已跟踪文档、106 增／52 删。逐份 diff 及原文比对确认：26 条关闭项全部保留原文；[apply-todo.py:23](/F:/codist/dispatch/PRE-M4/tools/apply-todo.py:23) 只换勾选并追加说明，`replace_once` 用于状态段和欠账表，没有替换这 26 条历史正文。交接旧数字保留；设计文档 §8 之外逐字一致，§8 仅第 7 条追加状态及新增第 13 条。  
处置：无需修改。

判据5其余路径：用户列出的 **19 个应存在路径全部存在**，另核 `dispatch.md`、`prompt.md`、`tools/apply-todo.py` 均存在；使用逐路径 `Path.is_file()` 核验。唯一不存在路径是上述 rev5 review，A3 替代记录真实存在。

本轮未修改文件，未运行全量测试、注册或 closure。

结论：**需修**。阻塞项为判据1的 #39；三个 P2 均不阻塞。