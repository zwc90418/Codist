发现 **3 条 P2**；未发现 P0/P1。全程只读，未运行测试或 `drawing check`，未写文件或提交。

1. **P2：包初始化段把 RUN9 的现象写成了必然判定。**  
   [DRAWING-CODES.md:170](/F:/codist/docs/DRAWING-CODES.md:170) 写“不给它编造 `__init__#...` 假边时……会同时触发上面两条”，并称该端点“本身也不是合法端点”。实际 [_check_modules:190](/F:/codist/src/codist/drawing_relations.py:190) 存在共享 `path_prefix` 豁免；[_wiring_node_ok:1408](/F:/codist/src/codist/drawing_checks.py:1408) 按已声明模块接受 `module#symbol`，也接受裸模块节点，[1513](/F:/codist/src/codist/drawing_checks.py:1513) 会把两者计入模块可达。代码没有针对 `__init__` 的特殊禁令。建议将“两码同时出现”限定为 RUN9 中该声明完全没有接线、没有入口可达的情况；保留“不单列包初始化、不造假边”的指导。

2. **P2：“点名边”的要求缺少 red 限定，误涵盖 green。**  
   [DRAWING-CODES.md:384](/F:/codist/docs/DRAWING-CODES.md:384) 写“`expect` 负责点名一条边……对不上就报 `E_STEP_INTENT`”。实际 [_check_step_intent:510](/F:/codist/src/codist/drawing_checks.py:510) 仅在 `intent == "red"` 时检查边匹配；[484](/F:/codist/src/codist/drawing_checks.py:484) 对 green 检查零退出码和可观察结果。建议开头明确“对 red 步”；原有码表行已正确包含 green，无须改表。

3. **P2：review skill 未说明 `review run` 成功仍不产生语义放行结论。**  
   [codist-review/SKILL.md:25](/F:/codist/skills/codist-review/SKILL.md:25) 将“生成报告”指向 `review run`，仅在离线情况下要求评审者本人写报告。但 [_run_report:955](/F:/codist/src/codist/review.py:955) 固定生成空 coverage、`independence_declared=False` 的运行记录；[915](/F:/codist/src/codist/review.py:915) 明确真实结论由后续 rubric 任务产生，[check_release_basis:943](/F:/codist/src/codist/review_schema.py:943) 会拒绝该记录放行。建议补一句：在线 `run` 成功也只是运行记录，语义评审仍须由评审者完成。

其余核对结果：

- [入口/wiring 说明:387](/F:/codist/docs/DRAWING-CODES.md:387) 包含 `invoke`、`e2e.cmd`、独立词及整条命令相同路径；两个反例与源码一致。两个 JSON 样板在所述真实入口/wiring 前提下，均满足两项检查。
- [drawing skill:41](/F:/codist/skills/codist-drawing/SKILL.md:41) 仅新增两行指路；[review skill:28](/F:/codist/skills/codist-review/SKILL.md:28) 属于最低义务说明，没有复制字段表或 schema。两片分别 95、69 行。
- 最后一次 diff 为三个允许文件共新增 96 行、删除 0 行；原有码表逐字未改，受限目录及其它 skill 无已跟踪改动。`git status` 另有未跟踪的 `dispatch/` 脚本和运行记录，无法据此证明整个工作区只有三个文件变化，也无法归因于本轮。

P0=0 P1=0 P2=3