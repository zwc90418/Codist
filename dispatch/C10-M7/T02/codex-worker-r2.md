T02 r2 已解决旧 CLI 验收冲突。绝对和相对 `--root` 都验证了 operator 派发退出 2，stderr 以 `E_CAPABILITY` 开头，临时账本仅写入 `capability.denied`。认证失败由可信 `dispatch.once` 验证，返回码为 1，记录 `tier=4` 和 `BLOCK_AUTH_REQUIRED`。 [test_dispatch_events.py](F:/codist/tests/test_dispatch_events.py:448)

派发测试 35 条、指定回归 153 条全部通过。AC-166 登记的 4 条用例、3 条图纸形状负例和 1 条权限审计分别运行，退出码均为 0。证据已写入 `run/08-r2-*.out`。 [r2 收据](F:/codist/dispatch/C10-M7/T02/receipt.md:58)

STATUS: done