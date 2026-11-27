T02 的三轴校验已接入真实派发入口。C-01 先红后绿，`Stage` 9 项、AC-166 四条及指定回归 144 项全部通过。阶段不符、缺 stage、双制品和 operator 直派均未启动 runner，`dispatch.started` 计数均为 `0 → 0`。operator 直派退出 2，账本记录了 `capability.denied`。

旧规格仍可由可信督导 API 执行。旧 CLI 测试中有三条仍要求无身份直派成功，需要调整白名单外的验收用例。独立评审两次启动均被沙箱拒绝。

命令、SHA-256 和事件证据见 [receipt.md](F:/codist/dispatch/C10-M7/T02/receipt.md:1)，收口条件见 [blocked.md](F:/codist/dispatch/C10-M7/T02/blocked.md:1)。

STATUS: blocked