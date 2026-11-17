CONCLUSION: fail
FINDINGS: 4

| severity | id | path:line | 证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P1 | R17-02 | [drawings/DRW-0003.md:1121](/F:/codist/drawings/DRW-0003.md:1121) | C-03 声称证明六种情形；实际测试只比较码表与 `docs/DRAWING-CODES.md`，不读取 `codes.md`，不执行六种路径。 | C-01 调用 `confirm` 已修正，但六种情形的行为验收仍未恢复；码表全绿不能证明实际拒绝输出有码及 fix。 | 保留 C-03 码表回归，补六种情形对应的行为证据，并让 X-01 明确引用；重复收口按幂等成功验收。 |
| P1 | R17-03 | [drawings/DRW-0003.md:375](/F:/codist/drawings/DRW-0003.md:375) | `drawing.py:911` 的 `stage=list` 分支在第 917 行返回；冻结门在第 941 行。`test_milestone_frozen.py:132` 还明确断言 list 不因冻结拒绝。 | EP-04／W-09／C-08 签名虽然一致，却不会经过声明的冻结门；T07/X-04 仍是假断言。 | 用隔离副本上真正经过注册／冻结门的入口，统一 EP-04、相关 wiring 和 C-08；保留新 revision 被拒且不写事件的负例。 |
| P1 | R17-04 | [drawings/DRW-0003.md:588](/F:/codist/drawings/DRW-0003.md:588) | W-14 声明 EP-03 → `closure#main`；实际 `ledger.py:68` 调用 `ledger_store.verify`。正例只运行 ledger，负例也不运行 closure。 | closure 即使消费校验结果，也不是 ledger CLI 的下游调用符号；更换目标没有修复假边，`resolution_by:T02` 仍建立在假边上。 | 按真实 ledger 调用链表达外部符号及归属。若当前 `@7` 无法表达纯外部消费，应明确解决契约缺口，不能用本地消费者伪造入口出边。 |
| P2 | R17-05 | [dispatch/DRW-0003/dry-run.md:342](/F:/codist/dispatch/DRW-0003/dry-run.md:342) | 新段仍把 62F／5E 称为“外部漂移 red”；原日志 `run/dryrun/T07-C-04.out:744` 明确包含本图 rev17 的 `E_PLACEHOLDER_MISSING`。 | 未跑状态已诚实披露，但旧失败的归因仍未纠正。 | 追加明确更正：旧结果包含本图记录缺失、外部问题及尚未逐项确认的失败；记录落地后固定输入复跑，再逐项归因。 |

NOTES:

- R17-01 已修复：指定用例内部断言 `confirm` 退 2、账本无事件；外层 unittest 期望 0 正确。
- 结构核对通过：26 步均有 `do/intent/expect`，22 个交付物均有 infrastructure，15 条负例码均在闭集。scope、原交付物及断言 ID 未删除，但 T03 的断言语义仍存在上述削弱。
- PRD rev33／`133accf1…`、ARCH rev19／`9377c816…` 与账本 seq244、245 一致；8 个模块的层归属和本图层依赖与 ARCH 相容。
- 第二轮表格与 `dryrun2/summary.json` 一致：**21 项通过、5 项未跑**。EP-04 被 C-08 引用，但尚无执行收据。
- R17-05／R17-06 的补跑可以安排在图纸评审记录落地后，**无需作为本次静态评审的前置**；C-06/C-07 本身没有必须等待评审的技术依赖。后置不等于完成，最终验收前仍须补齐收据。当前失败主要来自上述图纸语义缺陷，不能仅靠记录落地消除。
- 本轮只读，未运行测试、未修改文件、未使用 Git。