**T04：`propose(fix-only)`，不申请签收。** 七步证据已写入 `dispatch/DRW-0024/T04/report.md:1`，末行为 `STATUS: propose`。

- C-01 真实失败，C-02 至 C-07 全绿。`RV-0007` 不带 `--type` 退出 0；同束移除 break 覆盖后退出 2，首码 `E_REVIEW_BLAST_UNREPORTED`。两次正例输出逐字节一致。
- 102 项定向回归通过；扩展回归还有两份旧夹具因缺现行收据失败。架构门禁退出 0，`review_schema.py` 与 HEAD 逐字节一致。
- 独立 R3 复审未通过：**0 P0 / 6 P1 / 7 P2**，详见 `dispatch/DRW-0024/T04/review-r3.json:2`。

请督导裁定两项：活束换版后，`check --type code` 应按快照核验早期报告，还是判为 stale；以及是否授权修复 ARCH 注册链，确保冻结清单只用于回放、不跳过正式放行检查。