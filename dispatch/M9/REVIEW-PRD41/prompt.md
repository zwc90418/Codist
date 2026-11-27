你是本仓库的独立只读评审者（codex gpt-6.2-astra / high / 只读）。仓库根：F:\codist。**不要运行测试套件**，只做静态评审；可以读任意文件。

待审对象：`prd/PRD-0001.md` 从 **rev40** 到 **rev41** 的增量，用 `git -C F:\codist diff -- prd/PRD-0001.md` 查看。改动只有三处：

1. 顶部新增 rev41 版本记录一行；
2. `REQ-142` 的 statement 尾句：由「input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256」改为「delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256」；
3. `AC-167` 的 criterion 追加 c11、`verify.cases` 追加 c11（`{python} -m unittest tests.test_review_lenses.CrossDispatchPriorTest.test_prior_findings_requires_latest_task_round`）。

动因（供判断口径，不作为豁免）：修复轮在 codist 里是新派发（每次修复换 dispatch id），旧口径只认同派发前报，导致 27 轮代码评审全部退回 baseline 全量重审。操作员 2026-11-27 裁定 A：改为「同一任务最近一份报告」并禁止跳轮。

请判定（逐条给结论，能引用文件/行号就给）：

1. 新口径是否与 `REQ-143`（提交门/类型匹配）、`REQ-08`（退避）、`REQ-06`（状态链归属）、`REQ-127`（评审主体）、`REQ-130`（可复现）冲突；是否需要给其它需求补指回句。
2. 「同任务最近一份、可跨派发、不得跳轮」在机器上是否**可判**且**关得住**：是否存在一条路径能跳过某个中间轮的未结项复核（例如伪造更新时间、指向同轮或更早一轮、跨任务同名任务、只换 sha 不换内容）。如果关得住，请说明靠哪一条；如果关不住，请给出具体漏洞与修法。
3. `AC-167/c11` 指名的用例是否足以覆盖该口径：用例名、所在模块（`tests/test_review_lenses.py` 的 `CrossDispatchPriorTest`）是否存在；该用例必须同时证明「最近一份被接收」与「更早一轮/跳轮被拒」，只证明一半是否够。
4. 300 字上限（REQ-142 statement 现 297 字）、`goal` / `out_of_scope` / `undecided` 是否被误改、REQ/AC 计数（应为 181 REQ / 207 AC）是否变化。
5. 版本记录文本是否与机器块事实一致（不得夸大、不得声称未发生的评审）。

输出格式（严格）：

第一行只写 `VERDICT: pass` 或 `VERDICT: pass-with-notes` 或 `VERDICT: fail`。
然后按 `## P0` `## P1` `## P2` `## P3` 分节，每节列条目；每条格式为 `- <一句话结论>｜证据：<文件:行号 或 命令输出片段>｜建议：<一句修法>`；无条目写 `（无）`。
最后 `## 理由`：不超过 200 字，说明这个增量是否可以注册。
