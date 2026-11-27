**复审结论**

- r5 的 **P1-1 已修复**。`_report()` 会将 `reviews/./arch.json` 等路径解析为规范路径，`_gate_findings()` 对完整路径、文件名和 stem 统一使用 `casefold()`。因此 `reviews/ARCH.JSON`、`arch.json`、`ARCH` 上的未决争议都会阻塞 `reviews/arch.json`。小写 `arch` 的合法关闭裁决在匹配当前报告摘要时可以放行。见 `src/codist/submit.py:137`、`src/codist/submit.py:264`。

- r5 的 **P1-2 已修复**。外部 findings 通过 `external=True` 解析，`argued`、`closed`、`fixed`、`resolved`、`cleared`、`waived` 都会被归为 `open`，并移除外部 waiver。裁决只改变报告内 findings，不能借同一 `fid` 关闭外部 P1。见 `src/codist/submit.py:244`、`src/codist/submit.py:286`、`src/codist/submit.py:303`。

- 未发现新的 P0/P1 越权或放行旁路。worker 只能写入 P2 handoff note，P2 acceptance 仍要求 supervisor，并绑定 handoff key、finding 身份和 rows 摘要。见 `src/codist/submit.py:443`、`src/codist/submit.py:497`。

- r7 收据中的新增复审、`Lifecycle`、`Submit` 和 239 项指定回归均有成功回执。历史 `r7-re-red.out` 的失败属于修复前复现，不能作为最终状态依据。见 `dispatch/DRW-0021/T02/receipt.md:140`、`dispatch/DRW-0021/T02/run/r7-acceptance.out:1`。

REVIEW: pass