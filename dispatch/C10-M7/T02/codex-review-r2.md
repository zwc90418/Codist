r1 的 CLI 断言冲突已解决。T02 仍有两处需要修复。

- **P1｜真实派发入口遗漏 T01 写权校验。** `check_axes` 只检查 `worker_type` 和 `artifact_kind` 是非空字符串。督导提交 `requirements` 与 `drawing` 的组合时，只要 stage 匹配，`once` 就会启动 runner。`Types.test_c2` 只验证了 `prepare_dispatch`。应在启动前复用 `write_authority`，并从 `once` 断言 `E_WORKER_KIND_MISMATCH`、runner 调用数为零、账本无 `started`。[三轴校验](F:/codist/src/codist/worker_runtime.py:41) · [runner 入口](F:/codist/src/codist/dispatch.py:547) · [现有负例](F:/codist/tests/test_worker_contract.py:401)
- **P2｜operator 的部分直接派发尝试缺少审计。** `once` 在 `require_initiator` 之前完整解析 spec。operator 通过 CLI 提交带有效 `dispatch_id` 的“两制品”夹具时，会先收到 `E_DISPATCH_MULTI_ARTIFACT`，账本没有 `capability.denied`。应在取得有效派发 ID 后先判发起角色，并补一条 CLI 交叉用例。可信督导提交相同夹具时仍应收到两制品业务码。[入口顺序](F:/codist/src/codist/dispatch.py:542) · [制品校验](F:/codist/src/codist/dispatch.py:142)

其余重点已核对。三轴从 spec 原样进入 `dispatch.requested`，`fields` 白名单仍生效。`Stage` 对阶段不符、缺阶段和两制品均断言 runner 未调用且临时账本为空。合法 spec 的 operator CLI 拒绝有审计证据，可信 API 保留 `recorded`、`duplicate` 和 `error` 覆盖。预算计数接线归 T03。

本次仅做静态审查，测试结果取自现有 r2 日志。当前差异中未见 T02 修改注册图纸或账本，Git 暂存区为空。受只读边界限制，`dispatch/C10-M7/T02/codex-review-r2.md` 仍为空。

REVIEW: block