**结论：`fail`，P1-1 仍未关闭。** 当前代码已拒绝缺少报告行、日志行或收据的情况，也已拒绝重复的 `actual_exit`；但另一条命令的日志仍可被认作本门禁的调用行。

**具体反例（静态推演，未运行）：** 取 `tests/test_supervisor_wake.py:28` 的 red 门禁 `C-01`，保留有效的 `.out`、报告行、收据和时间戳。仅把 `tests/test_supervisor_wake.py:124` 构造的唯一日志行中第三列从 `SAME_CMD` 改为 `other-command`，其余列不变。此时 `gates.log` 没有 `SAME_CMD` 的调用行，但 `_parse_red_records` 在 `src/codist/supervisor_wake.py:79` 仍会收录该行：`run/01-C-01.out` 既匹配门禁 ID，又出现在报告里，两个条件任一成立就不再要求命令相等。收录后的元组只有路径、哈希和退出码，三者均未变，因此 `_verify_red_evidence` 会在 `src/codist/supervisor_wake.py:102` 返回成功。

其余指定项核对如下：
- `src/codist/supervisor_wake.py:54` 的 `_out_actual_exit` 扫描到首个空行。第 58 行把合法值和解析失败的同名字段都计入列表，第 59 行仅在恰有一项时返回该值。因此 `actual_exit: 1` 后跟 `actual_exit: invalid` 返回 `None`。
- `src/codist/supervisor_wake.py:84` 拒绝缺失或命令、退出码不符的收据；第 88 行确实以 `err or not report_recs or not log_recs` 拒绝；第 95、96 行核对文件和收据哈希，第 97 行拒绝 `actual is None`、`actual == 0` 或 `actual != expect`。第 330 行将验收错误转为 `red_evidence_missing`。
- `tests/test_supervisor_wake.py:333` 起列出了全部八项：`dup_actual_exit_invalid`、`no_gates_log_line`、`no_receipt_gate`、`out_exit_zero`、`all_exit_zero`、`no_actual_exit`、`bad_hash`、`too_new`。第 337 行逐项执行，第 344、345 行分别断言 tick 结果和唤醒包的触发原因都是 `red_evidence_missing`。其中第 122 行的缺日志用例保留的是**另一输出路径、退出码为 0** 的行，不覆盖上述“路径相同、命令不同”的反例。

本轮只读当前工作树，未运行测试、修改文件或写账本；未复核 P1-2。

```json
{"verdict":"fail","p0":0,"p1":1,"p2":0,"p3":0}
```