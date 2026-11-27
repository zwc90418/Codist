C10-ARCH23 r3 的 1 条 P1 和 2 条 P2 已修复，独立复审仍阻塞。

- 首次建锚和正向变更逐条绑定 grant。复用锚点时重算原始授权理由。回滚分别核验本次变更授权和历史审批引用。 [arch_ratchet.py](F:/codist/src/codist/arch_ratchet.py:166)
- 锁内复核拒绝注册时清空预检告警。回归测试覆盖预检后撤销 grant 的窗口，并确认拒绝时没有写入快照或注册事件。 [test_arch_ratchet_anchor.py](F:/codist/tests/test_arch_ratchet_anchor.py:363)
- 指定七组测试 84 项通过，既有回滚测试 12 项通过。两模块分别为 354 和 476 行，均符合上限。rev23 草稿只因缺 bootstrap grant 退出 2，另有既有预算告警。 [R3 报告与收据](F:/codist/dispatch/C10-ARCH23/report-r2.md:24)

astra 只读复审在初始化时被 Windows 拒绝访问（`os error 5`），待督导在外层会话复审。 [blocked.md](F:/codist/dispatch/C10-ARCH23/blocked.md:11)