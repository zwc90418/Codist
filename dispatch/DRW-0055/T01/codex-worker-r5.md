**T01 r5 容量门禁通过。** `src/codist/review.py:833` 从 2096 行压回 **2090 行**，相对 HEAD `+8/-8`、净增 0。压缩前后 AST 一致，r4 行为、错误码和拒绝顺序均未变。

- `arch check` 只剩原有三条棘轮红：`channel_adapter`、`supervisor_judge`、`worker`，不含 `review.py`。
- 指定测试：3 项通过，worker 182 项（1 skip），其余 54 项通过。图纸检查 `pass`，exit 0；因 `py` 未登记解释器，两道门禁使用现有 Python 3.12.9 原参复跑。
- 四组测试对照及禁写文件未动。逐项等价说明与完整证据见 `dispatch/DRW-0055/T01/report-r5.md:1`。