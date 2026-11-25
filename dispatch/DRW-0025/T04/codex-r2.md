T04 R2 已完成，`dispatch/DRW-0025/T04/report.md:1` 已标记 `STATUS: done`。未启动自评审，交由督导侧独立发起。

- `E_DEPENDS_CYCLE` 只从 `OTHER_CODES` 存量比对扣除，不计入全仓新增；冻结值与哈希断言未改。
- 离线实测：委派匹配时从已注册 PRD 推进到施工并激活首图；缺少或不匹配时停在原阶段，返回 `BLOCK_CONFIRM_REQUIRED`。
- 队列耗尽且覆盖全部 REQ 时进入 `stage=close`，生成 L4 并原子发布收口唤醒包；未覆全时仅待命，不进入收口。
- 三条指定验收均 `exit=0`。两项配置失败复现为宿主临时目录权限拒绝（WinError 5）；改用工作区临时目录后通过，原始输出见 `dispatch/DRW-0025/T04/run/01-config-write-perm.out:1`。