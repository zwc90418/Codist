# 独立只读评审（第三轮）：DRW-0003 / T03 的最后一轮

你是独立评审者，只读。仓库根：`F:\codist`。第二轮只剩：
- P1：`_print_fix` 用了 `ledger_codes.LEDGER_CODES` 但没 import → NameError；
- P2：`codes.md` 总表第 2 行仍漏“判据全绿”前提。

已修：
1. `closure.py` 的 import 行补 `ledger_codes`（同一行，行数仍 585）；新增
   `test_print_fix_covers_ledger_codes`，对 `E_SEGMENT_TAMPERED`/`E_HEAD_MISMATCH`/`E_LEDGER_BUSY`
   断言 stderr 有 `fix:`。
2. `codes.md` 总表第 2 行改成“`confirm` 判据全绿时退 0 幂等；证据失败先退 2”。

请核对：
- 三个账本码的 `_print_fix` 不再 NameError、确有 fix；
- 总表与 §3.2(a)/§3.6 口径一致；
- 行数仍 585/418，rev7 例外仍成立；
- 有没有新 P0/P1。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
