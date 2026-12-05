P0=0 / P1=1 / P2=1

1. **P1：部分理由仍以 AC 局部摘录替代完整 REQ 义务，尚不能认定逐条复核完成。**

   | 条目 | 仍存在的问题 |
   |---|---|
   | [REQ-50 理由](F:/codist/reviews/PRD-0001.rev17.review.json:1220) | 用“列举了 两”解释拆分；这是重复执行次数。遗漏[正文](F:/codist/prd/PRD-0001.md:709)的“不改 HEAD”及缺失账本/current 时退出 2、报 `E_LEDGER_MISSING`。 |
   | [REQ-53 理由](F:/codist/reviews/PRD-0001.rev17.review.json:1253) | 用“列举了 或”解释拆分；未覆盖[正文](F:/codist/prd/PRD-0001.md:745)的不可达只报 warning、不拒注册、评审必须处置。 |
   | [REQ-69 理由](F:/codist/reviews/PRD-0001.rev17.review.json:1419) | 所列“六条”与[正文六条](F:/codist/prd/PRD-0001.md:935)不对应：遗漏 `task_accepted` 依赖闭包、`prd_registered` 版本、wiring 入口被下游步骤走到；又直接写“拆成 2 条”，未说明分组。 |

   应按正文列出实际独立义务及拆分归属，同步 JSON 与 Markdown；标点、关键词和验证命令不能替代业务理由。

2. **P2：保留引用的模板理由仍能通过测试。**

   对 [原子性测试](F:/codist/tests/test_review_record.py:132)做内存变异：逐条保留 REQ id、AC id、判据前 24 字与完整签名，将业务解释换成统一模板，**84/86 条仍通过**，包括 REQ-13/22/27/43；仅 REQ-69/89 被专门断言拦住。应补已确认正文义务的回归断言，覆盖“引用正确、业务解释被删”的变异。

已核，证据在[评审记录](F:/codist/reviews/PRD-0001.rev17.review.json:873)及[测试](F:/codist/tests/test_review_record.py:90)：当前确为 **86 split / 0 keep**，全部 `supervisor/M4`；四条重点 REQ 已补上轮遗漏义务。实跑形状测试 **10/10 通过**；逐条 split→keep **86/86 变红**，无引用模板 **86/86 变红**。全程只读，变异仅在内存中进行。