r3 的 2 条 P1、2 条 P2 均已关闭；本轮静态复核未发现新问题。

- **P1｜签字副本**：`verify_run_evidence` 与 `latest_completed_round` 均以原报告为基准；原结论为 `fail` 时，改为 `pass` 或 `pass-with-notes` 都会触发 `E_REVIEW_RECORD_STALE`。测试以 `fail → pass` 覆盖了两个入口。
- **P1｜PRD 版本**：图纸版本须为正整数；JSON 与 Markdown 共用机器块版本校验。反例在有效夹具下覆盖了显式 `prd=None`、浮点版本及 Markdown 回退时缺失版本。
- **P2｜已清状态**：四种状态与 `review.py` 一致，测试逐一断言已清 P1 不产生 `fail`。
- **P2｜混合引用**：`tests/test_review_schema.py:242` 的反例紧跟双锚点正例，执行时有效 PRD 尚未改写，排除了哈希失配导致误通过的可能。

行数均未超限：`review.py` 2099/2102，`review_schema.py` 974/976，`review_inputs.py` 136/400，`review_report.py` 399/400。未修改文件，未运行测试套件。

SUMMARY: P0=0 P1=0 P2=0 P3=0 VERDICT=pass