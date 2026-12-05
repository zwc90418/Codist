T03 已接通 `dispatch.once` 的三事件生命周期。假 runner 验证了 `started` 在执行前已落账，三事件同 ID，单轮从 `started.at` 计到 `ended.at`。`Events` 7 项和 AC-171/c2–c5 通过，历史两事件回放新增 0 条。单轮上限使用现有 `DispatchSpec.timeout_s`，按 worker 类型加载配置的接线尚未验证。

- **AC-171/c1 仍失败。** `dispatch.end` 已拒绝缺 `started` 的请求。账本直写门禁需要把 [ledger_store.py](F:/codist/src/codist/ledger_store.py:307) 纳入白名单，才能在 `Ledger.append` 的锁内校验同 ID 的前驱事件。
- **指定回归未通过。** 190 项中 9 项失败、11 项报错。既有 `Stage` 和 `test_dispatch_events` 仍有两事件及旧重入行为的断言，需要放开对应测试的修改权限。

命令、退出码、逐轮耗时和 SHA-256 已记录在 [receipt.md](F:/codist/dispatch/C10-M7/T03/receipt.md:1)，所需的范围变更见 [blocked.md](F:/codist/dispatch/C10-M7/T03/blocked.md:1)。

STATUS: blocked