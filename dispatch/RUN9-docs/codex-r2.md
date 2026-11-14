复审 **0/0/0**，r1 三条 P2 均已修复。全程只读，未跑测试或 `drawing check`，未写文件、改代码或提交。

1. **包初始化：修复通过。** [DRAWING-CODES.md:171](/F:/codist/docs/DRAWING-CODES.md:171) 将“两码同时出现”限定为 RUN9 的“没有任何 wiring”，并明确没有“`__init__` 特殊禁令”。与 [_check_modules:199](/F:/codist/src/codist/drawing_relations.py:199) 的共享 `path_prefix` 兼容、[_wiring_node_ok:1408](/F:/codist/src/codist/drawing_checks.py:1408) 接受符号或裸模块节点、[可达归属:1513](/F:/codist/src/codist/drawing_checks.py:1513) 一致。[文档:178](/F:/codist/docs/DRAWING-CODES.md:178) 仍明确文件级模块声明、包初始化只体现于 `path_prefix`、“不要……单独占一条 `id=__init__`”及禁止假边。

2. **red 限定：修复通过。** [文档:386](/F:/codist/docs/DRAWING-CODES.md:386) 明写“对 `intent: red` 的步骤”，并说明 green 检查零退出码与可观察 token。对应源码 [484](/F:/codist/src/codist/drawing_checks.py:484) 的 green 分支及 [510](/F:/codist/src/codist/drawing_checks.py:510) 的 `if intent == "red"` 边匹配分支。

3. **运行记录与语义结论：修复通过。** [review skill:26](/F:/codist/skills/codist-review/SKILL.md:26) 明写“在线 `run` 成功……也只是运行记录……不能放行”。[_run_report:955](/F:/codist/src/codist/review.py:955) 固定空 coverage，[962](/F:/codist/src/codist/review.py:962) 固定 `independence_declared=False`；[放行检查:943](/F:/codist/src/codist/review_schema.py:943) 分别拒绝这两项。`records=ok` 的说明也与 [_record_findings:1033](/F:/codist/src/codist/review.py:1033) 的“只校验……记录形状”一致。

4. **命令匹配与反例：通过。** [文档:391](/F:/codist/docs/DRAWING-CODES.md:391) 描述入口候选、前缀 token 与整命令相同路径；对应源码 [389](/F:/codist/src/codist/drawing_checks.py:389)、[433](/F:/codist/src/codist/drawing_checks.py:433)。wiring 对应 [441](/F:/codist/src/codist/drawing_checks.py:441) 的 `_mentions(code, module) and _mentions(code, symbol)`。两个反例 [401](/F:/codist/docs/DRAWING-CODES.md:401) 逐字正确：下划线阻止独立词匹配，注释中的 `codist.demo run` 被 [300](/F:/codist/src/codist/drawing_checks.py:300) 去除。

5. **两个 JSON 样板：静态推理通过。** [入口样板:409](/F:/codist/docs/DRAWING-CODES.md:409) 在所述真实入口及相同 `e2e.cmd` 前提下命中命令相等；[wiring 样板:426](/F:/codist/docs/DRAWING-CODES.md:426) 在真实 `ledger#main` 前提下分别命中 `ledger`、`main`。两者均非零退出、含 `-m unittest` 与 `AssertionError`，满足上述意图检查及 [_check_red_is_test:1800](/F:/codist/src/codist/drawing_checks.py:1800)。

6. **skill 边界与行数：通过。** [drawing skill:41](/F:/codist/skills/codist-drawing/SKILL.md:41) 仅新增两行指路；[review skill:30](/F:/codist/skills/codist-review/SKILL.md:30) 只列最低义务，精确形状仍指向 `review_schema.py`。未复制完整字段表、schema 或码表。两片分别 **95、71 行**，均 ≤200。

7. **改动与门禁：通过，存在范围核验限制。** `git diff HEAD` 仅三个允许文件，新增分别为 83/2/17 行，删除均为 0；原有码表行无增删，暂存区无改动，受限目录及其它 skill 无已跟踪差异。新增文案明确禁止假边、要求真实 wiring，并否定 `records=ok` 放行，未发现放宽门禁。`git status` 另有范围外未跟踪的 `dispatch/` 文件；[r1:16](/F:/codist/dispatch/RUN9-docs/codex-r1.md:16) 已记录其存在，无法归因于本轮，因此不能证明整个工作区只有允许范围的变化。

P0=0 P1=0 P2=0