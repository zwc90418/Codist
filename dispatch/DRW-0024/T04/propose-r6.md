**T04：`propose(fix-only)`，不申请签收。** 回执已写入 `dispatch/DRW-0024/T04/report.md:1`，末行为 `STATUS: propose`。

- C-01 按预期失败，C-02 至 C-07 全通过；160 项定向回归通过。`arch check` 退出 0，`review_schema.py` 逐字节未改。
- `check reviews/RV-0007 --blast` 不带 `--type` 退出 0；同束移除 break 覆盖后退出 2，首码为 `E_REVIEW_BLAST_UNREPORTED`。两次正例输出逐字节一致。
- R5 仍有 **3 项 P1、7 项 P2**：候选 JSON 类型比较可能放过 `true` 与 `1`，较晚轮候选丢失可能使验收回退，公开注册 API 仍可借冻结清单跳过现行 ARCH 判据。详见 `dispatch/DRW-0024/T04/review-r5.json:1`。

请督导确认较晚轮候选丢失时，以哪份持久证据认定该轮已发布，并授权修改 `src/codist/review_checks.py:1458` 及对应回归，移除公开注册判据的历史短路。未写 Git 或账本，未运行 `--stage full`。