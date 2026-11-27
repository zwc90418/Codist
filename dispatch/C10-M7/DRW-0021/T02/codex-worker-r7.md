DRW-0021/T02 r7 已修复 r5 复审的两条 P1。

- 提交门用 `casefold()` 匹配评审 scope。`ARCH.JSON`、`arch.json`、`ARCH` 上的未决争议都会阻塞 `reviews/arch.json`，后续绑定当前报告的小写裁决可放行。[submit.py](F:/codist/src/codist/submit.py:264)
- 裁决只关闭报告内的 finding。同 `fid` 的外部 `argued` P1 按 `open` 处理，仍触发 `E_SUBMIT_OPEN_FINDING`。[回归测试](F:/codist/tests/test_worker_contract.py:2510)

两条新测试、`Lifecycle` 12 项、`Submit` 38 项、18 项逐项验收及 r1 指定回归 239 项全部通过。`py` 未识别解释器，实跑使用 Python 3.12.9。

首次红测的夹具重复启动了同一派工。修正夹具后，旧实现稳定复现三个子用例错误放行。r7 收据与日志已落盘，保留 r1–r6。[收据](F:/codist/dispatch/DRW-0021/T02/receipt.md:140) · [红测证据](F:/codist/dispatch/DRW-0021/T02/run/r7-re-red.out:73)

STATUS: done