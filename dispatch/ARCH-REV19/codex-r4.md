fail：12 条历史记录满足新补审判据，但评审记录更新及修复证据仍有 2 项 P2。

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|
| P2 | [ARCH rev19 评审记录](/F:/codist/reviews/ARCH-0001.rev19.review.json:42) | exits 与 materials 未同步更新 | `/exits/3/exit_code` 仍为 **2**，说明仍称 12 条未消费；当前 `run/02-debt-check.out` 已显示“25 条，未清 0 条”。此外，`02-debt-check`、`03-retro-tests`、`07-targeted-tests` 三份输出的实算哈希均与 materials 不符。 | 更新退出码、说明及三项材料哈希，重新核对记录绑定。 |
| P2 | [负例测试](/F:/codist/tests/test_review_debt_retro.py:445)、[关闭证据](/F:/codist/reviews/P2-DEBT.json:73) | 指定边界缺少测试，summary 超出实际证据 | 未见顶层 `/schema`、非 null 非对象 artifact、非空 items 的 COVERAGE 对应负例；rev 字符串及空清单用例只检查 `retro_debt_problems`，未调用 gates，却被 summary 写成“经 gates 均 fail”。summary 写 35 tests，实际输出为 **36 tests OK**。 | 补齐这些边界到 closure 的断言，核对具体错误码与路径；按真实输出修正 summary。 |

独立复算确认：248 条账本哈希链及 HEAD 一致；12 条记录的工作稿字节、机器块哈希、每个 pin、REQ/AC/task 覆盖均成立，实际结论为 **9 fail、1 pass-with-notes、2 pass**。REVIEW-DEBT 保留原有 25 条制品身份；P2-DEBT 原有七条均未改动，指定条目为 closed。

源码已将四类错误传入 closure，并保留授权的裸 owner/due 兼容边界。ARCH 记录的类型、阶段、90022 字节快照、`d1bcb6e4…` 哈希、PRD rev33 pin、15 个 anchors 和空 REQ/AC/task 均核对成立；无需 ARCH rev20。

`py --version` 返回 `No installed Python found!`，因此未执行 Python 的 check、outstanding 或 CLI，也未跑测试套件。空结果由已落盘测试断言及成功输出佐证；CLI 源码确认该成功输出对应 exit 0。

计数：P0=0 P1=0 P2=2 P3=0