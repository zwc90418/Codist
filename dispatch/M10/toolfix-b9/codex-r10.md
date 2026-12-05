已恢复 `check_file` 的 `now` / `today` 一致性校验。日期冲突会在读文件、进入事务前抛出原文案的 `ValueError`。注册仍按锁内 `tx.moment.date()` 判定 RUN-DEBT 到期。

已恢复缺文件子用例，并调整了三处日期测试输入。五项指定判据全部通过。移除新校验后，恢复的子用例按预期失败。受保护文件的 SHA-256 前后一致。

[交付报告](F:/codist/dispatch/M10/toolfix-b9/report-r10.md)

STATUS: done