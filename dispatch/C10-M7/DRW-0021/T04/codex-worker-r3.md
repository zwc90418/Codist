DRW-0021/T04 r3 的三条 P1 已关闭。

- 干跑检测到真实仓库文件被新增、修改或删除时，先按快照还原，再返回 `E_DRY_RUN_WROTE_REPO`。回归验证绝对路径新增文件已移除，原文件字节已恢复。
- 公开 `dispatch.once` 已移除干跑参数和令牌。旧关键字调用触发 `TypeError`，三轴直派返回 `E_CAPABILITY`。
- 干跑在真实账本写锁内复查同图同版注册并写回报。回归验证注册先取得锁时返回 `E_DRY_RUN_LATE`，原回报字节保持不变。

DryRun 7 项、Dispatch Events 39 项、r1 指定回归 316 项全部通过。W-15 c4 的两层错误码和日志索引已追加到 [r3 收据](F:/codist/dispatch/DRW-0021/T04/receipt.md:57)。

STATUS: done