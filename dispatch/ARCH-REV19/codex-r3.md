**pass：本轮限定范围内无 P0/P1/P2/P3；不需要 ARCH rev20。**

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

本轮 findings 为空。核验结果：

- **记录成立**：机器轴为 `arch/delta/已完工`；快照实测 90022 字节，SHA256 与记录、注册事件一致；pin 精确匹配注册时 PRD rev33。15 个锚点成立，pin-only 空 scope 合法。brief 378 字，无提前宣称 r3 通过。materials 当前实际 **17 项**，全部哈希匹配。
- **修复成立**：静态核对确认四字段 pin 严格集合校验、指定混合清单中的 artifact 形状错误及空清单 COVERAGE 均传至 closure；`@1` 回退证据路径、placeholder 两项限制成立。注册索引使用 `verified_events()`，当前及差分基线的注册哈希校验已补齐。
- **真实债务未被豁免**：独立复算与[落盘输出](/F:/codist/run/02-debt-check.out:1)一致，仍有 12 条历史图纸拒绝项；ARCH rev19 的 `/items/22` 不在其中。248 条账本哈希链复算通过。`arch check` transcript 为 exit 0，记录如实保留 `review_debt check` exit 2。

**应另派，不计本轮 findings**：[形状过滤分支](/F:/codist/src/codist/review_debt.py:1693)仍不传顶层 `/schema` 错误；全为无 artifact 的旧格式条目、且 owner/due 合法时，条目 SHAPE 与 COVERAGE 也会被过滤。可用相应内存文档按 `validate → retro_debt_problems → legacy_debt_problems` 分支复现。属于本轮明确排除的旧格式及其它形状传播问题，应另开债统一处理。

全程未修改文件、未运行测试套件。`py` 返回 `No installed Python found`，未重跑 `arch check`、`review check`、`review_debt check`、`gates()` 或 `ledger verify --full`；采用 Node 只读解析、哈希复算及源码核对。存档测试输出为 24 tests / OK，不代表本轮执行。

计数：P0=0 P1=0 P2=0 P3=0