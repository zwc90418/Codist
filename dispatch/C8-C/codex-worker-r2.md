C8-C r2 已完成，验收结果见 [report-r2.md](F:/codist/dispatch/C8-C/report-r2.md:1)。

- **P1-1** 用 rev20 层图复现了报错。在内存中应用 rev21 的 `clock → io` 归层和 `service → io` 许可后，`closure → clock` 的报错消失。已验证导入 `closure` 时不会取钟。
- **P1-2** 五个入口统一使用本地日历日。`Z`、`+08:00` 和冻结的默认时钟表示同一瞬间时，RUN-DEBT 到期结论一致。影响面授权保留日内到期精度。
- **P2-1** `drawing.check_file` 从 `now` 派生唯一日期，仍支持单传 `today`。两项冲突时，在读取图纸前抛出 `ValueError`。

定向测试 384 项通过、2 项跳过。`arch check` 前后均为 9 条阻断、6 条警告，输出逐字节一致。