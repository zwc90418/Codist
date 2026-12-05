P0=0 / P1=0 / P2=0

已只读核对：

- 三份候选与注册机器块去掉 `confirmation` 后逐字段一致；三组 hash、确认签名、JSON 产物、REGISTRY、账本 seq153–158 一致。
- `@6` schema、ARCH-0001 rev3 pin、模块/层集合及 `_ledger_recover` 修法一致。
- EP-09/10、EP-03、EP-11 引用目标存在且签名一致，无循环。
- T03/D-05 覆盖 rev24/26/27/28；14 条 `expected` 均绑定真实 `run`，X-10 绑定 C-17。
- seq159/160、closure 文件及 close-cycle fixture 与报告归因一致；A6b 相关路径无未提交改动。当前未跟踪目录均属其他工作（DRW-0011、B1a、B2a）。

未发现未处置 P0/P1。