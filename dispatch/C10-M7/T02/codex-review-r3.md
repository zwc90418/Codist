**C10-M7 / T02 r3 复审通过。** r2 的两条问题均已关闭。

- **P1**　`dispatch.once` 在调用 runner 前经 `check_axes` 复用 `worker_config.write_authority`。阶段匹配时，可信督导提交 `requirements + drawing` 得到 `E_WORKER_KIND_MISMATCH`。入口测试断言 runner 调用 0 次、账本为空、`dispatch.started` 为 0。[写权校验](F:/codist/src/codist/worker_runtime.py:51) · [入口测试](F:/codist/tests/test_worker_contract.py:712)
- **P2**　`once` 取得有效 `dispatch_id` 后先校验发起角色，再解析制品。同一份两制品夹具经 operator CLI 提交时，退出码为 2，返回 `E_CAPABILITY`，账本仅有一条 `capability.denied`；可信督导提交时得到 `E_DISPATCH_MULTI_ARTIFACT`，runner 调用 0 次，账本无新增事件。[入口顺序](F:/codist/src/codist/dispatch.py:554) · [同夹具测试](F:/codist/tests/test_dispatch_events.py:469)
- **回归**　旧 CLI 的绝对、相对 `--root` 拒绝审计，Stage 拒绝用例，以及可信 API 的成功事件对和幂等断言均保留。既有 r3 日志记录 Stage 与派发测试 46 条通过、AC-166 分项 8 条通过、相关回归 144 条通过。[T02 收据](F:/codist/dispatch/C10-M7/T02/receipt.md:83)

本次仅做静态复核，未运行测试。当前会话为只读，结论未写入 `dispatch/C10-M7/T02/codex-review-r3.md`。

REVIEW: pass