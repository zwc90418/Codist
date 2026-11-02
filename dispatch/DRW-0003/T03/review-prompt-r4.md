# 独立只读评审（第四轮）：DRW-0003 / T03 收尾

第三轮只剩 P2：`E_LEDGER_BUSY` 复用了账本码的 fix，文案说“退出码 4 表示可重试”，而 closure 实际退 2。
已改：`_print_fix` 对 `E_LEDGER_BUSY` 用 closure 自己的文案（“closure 退 2，可重试”），其他账本码不变；
`closure.py` 行数仍 **585**，rev7 例外不变。

请核对：busy 文案是否与 `confirm` 的退出码 2 一致；行数是否仍 585；有没有新 P0/P1。
输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
