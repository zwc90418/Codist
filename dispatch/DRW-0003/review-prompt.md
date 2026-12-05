# 图纸评审：DRW-0003（M2 收口器）与 M2 里程碑切分

你是评审者。只读，不改任何文件。仓库根：`F:\codist`（Windows，`py -3.12`，需要 `$env:PYTHONPATH="F:\codist\src"` 才能跑 `python -m codist.*`）。

## 要读的

1. `drawings/DRW-0003.md`（本轮新图，rev1，未注册）：机器块 + 正文。
2. `drawings/DRW-0002.md`（rev16，刚注册）：新增的 T11「把 ledger_core 的写权移交给 DRW-0003/T01」，以及顶部的 rev16 说明。
3. `docs/plan.milestones.json`（里程碑 rev3：72 条需求，M2 = 18 条）。
4. `prd/PRD-0001.md` 里 REQ-56 / AC-72 的原文（只读这两条即可，用 grep 找）。
5. `src/codist/closure.py` 与 `src/codist/closure_model.py` **不存在**（本图要实现它们）；参考同类入口 `src/codist/drawing.py`、`src/codist/milestones.py`、`src/codist/checklist.py` 的写法。

## 要回答的三类问题

### A. 图纸本身（逐项给结论 + 证据）

1. **可执行性**：把 T01、T02 的每个 step 按顺序读一遍——这些命令在图纸注册后、实现之前跑会怎样？哪些 step 的 `expect_exit` 与其时机矛盾（例如 C-03 期望 2，但 `--json` 下缺判据是否真的退 2）？`prerequisite` 里的谓词（`prd_registered(PRD-0001,13)`、`milestone_confirmed(M2)`、`task_accepted(T01)`）在账本里现在有事实吗？
2. **覆盖与追溯**：`scope` 只有 REQ-56/AC-72，而 T01/T02 的 `traces` 也只认这两条——收口器要用到 drawing/plan/checklist 的既有能力（L0 读图、L1 复跑证据、manual 记录），这些能力没有 REQ 认领会不会让「谁授权它这么做」悬空？AC-72 的原文是否真的被这两条任务完整兑现（逐句对：L0 三向、L1 复跑与 ac_deferred、L2 冻结与 override、六组变异）？
3. **声明与属主**：`authority_of` 的 6 个符号是否都有 wiring 指向（`E_ORPHAN_AUTHORITY`）？`closure_model` 与 `closure` 两个新模块是否与 DRW-0002 已声明的模块冲突？`ledger_core` 的写权现在归谁（看 `src/codist/ownership.py` 的 HANDOVER 表）？
4. **判据可测性**：AC-72 要求的六组变异，本图的 `tests/test_milestone_close.py` 是否足够证明？有没有「变异其实没变」的空跑风险？
5. **文档与合同**：DEC-01/02/03 五段是否齐全、决策是否站得住？不声明 `codist/checklist` 合同的取舍（DEC-02）是不是在绕门禁？

### B. 里程碑切分是否会把图纸卡死（重点）

6. **前置链**：M2 的 `after` 是 M1，而 M1 没有 `milestone.closed` 事件。DRW-0003 靠 DEC-01 的「引导期豁免」开工——这个豁免在代码里真的存在吗（看 `drawing_relations.py`/`drawing_graph.py` 里前置里程碑判定）？如果不存在，本图注册会不会直接被拒？
7. **三张图的顺序**：DRW-0003（收口器，`@2`）→ DRW-0004（自证与严判，`@3`）→ DRW-0005（治理与工具，`@3`）。DRW-0004 要用 L0 的判据（REQ-65）而 L0 在 DRW-0003 的 T02 里实现；DRW-0005 的生成器（REQ-67）与评估器（REQ-68）要读 DRW-0004 的检查结果。**这套依赖用 `depends_on` 写跨图任务能不能表达？收口顺序会不会互相等死？**
8. **18 条 REQ 的覆盖**：M2 的 18 条 REQ 由三张图分担（DRW-0003: REQ-56；DRW-0004: 58/59/62/64/65/69/70/71；DRW-0005: 34/35/36/38/39/63/66/67/68）。按 L0 的三向闭包，M2 收口时是否会因为「某条 REQ 的 AC 没被同一张图的任务认领」而失败？举出具体会失败的组合。
9. **会不会卡住**：有没有哪条 REQ 必须改 PRD/plan 才能完成，而 PRD 每版都要 operator 确认——那会让 M2 在无人值守时卡住？

### C. 结论

- 按 p0/p1/p2 给 findings（p0/p1 会阻塞注册），每条写：位置（文件:行或 JSON 路径）、问题、可执行修法。
- 最后一句明确：**这张图现在能不能签收注册**（能 / 修完能 / 不能）。
