C10-ARCH23 r4 已完成实现和定向验证。新增、变更或回滚基线时校验本次 grant。已注册基线的重放和同 marker 复用不受 grant 后续过期或撤销影响。

- 85 项定向测试通过。rev23 草稿 `arch check` 退出 0，保留 4 条棘轮告警和 1 条预算告警。
- `arch_ratchet.py` 从 354 行降至 309 行。未写 Git、未注册 rev23，真实 ARCH 和 ledger 的哈希核对一致。
- Astra 只读复审两次均因 Windows `os error 5` 未能启动，尚无复审结论。详见 [r4 验证回执](F:/codist/dispatch/C10-ARCH23/report-r4.md:1) 和 [阻塞记录](F:/codist/dispatch/C10-ARCH23/blocked.md:17)。