P0=0 / P1=0 / P2=2

1. **P2：REQ-69 理由仍保留错误的“六条检查”摘要。**  
   [JSON:1807](F:/codist/reviews/PRD-0001.rev17.review.json:1807)及 [Markdown:76](F:/codist/reviews/PRD-0001.rev17.review.md:76)仍写 `created_by / authority / invoke / e2e / 模块 / 证据`，与正文实际六项不对应。新增 `obligations[]` 已完整补齐，因此原遗漏不再构成 P1；但旧摘要应改为 `created_by / task_accepted / prd_registered / 步骤命令 / wiring 入口 / e2e 签名`，避免同条记录自相矛盾。

2. **P2：“拆成 N 条”缺少回归断言。**  
   当前 86 条的 N 均符合 `max(AC 数, 正文义务数, 2)`，但[测试](F:/codist/tests/test_review_record.py:148)未校验 N。内存中逐条改为“拆成 999 条”，**86/86 仍通过原子性测试**；仅修改 REQ-69 时，整个 `ReviewRecordShapeTest` 也 **10/10 通过**。建议增加 N 与上述公式的一致性断言。

已核，证据在[评审记录](F:/codist/reviews/PRD-0001.rev17.review.json:1496)及[测试](F:/codist/tests/test_review_record.py:90)：**86 split / 0 keep**，全部有 owner/due；正文切分独立核对无遗漏，`obligations[]` 全部逐字对应，REQ-50/53/69 上轮遗漏均已补齐；保留 REQ、AC、完整签名和完整判据，仅把业务解释换成模板，**86/86 被拒绝**。原状形状测试 **10/10 通过**；全部变异仅在内存中进行，未重跑全量 1629 项。