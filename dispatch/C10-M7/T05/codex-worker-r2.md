DRW-0020/T05 r2 已完成。

- `append_worker_event` 放行后写入账本，拒绝时先记录实际请求者、事件和原因，再抛出异常。非 current 写入和修改评审报告共用这条审计路径。账本回读确认三条拒绝和一条获准事件，报告哈希保持一致。[账本回读](F:/codist/dispatch/C10-M7/T05/run/r2-ledger-doctor-readback.json:2)
- `doctor --skills` 比对真实权限表与配置类型。移除 `code` 的负例返回 `E_DOCTOR_MISSING`。[负例证据](F:/codist/dispatch/C10-M7/T05/run/r2-ledger-doctor-readback.json:109)
- `Authority`、`SelfReview`、AC-174/c1–c5、AC-176/c1–c4、222 项指定回归和 `doctor --skills` 均退出 `0`。[T05 收据](F:/codist/dispatch/C10-M7/T05/receipt.md:5)

STATUS: done