r5 点名的跨图 P1 已修复。**r7 仍有一个 P1，带 `./` 或 `.\` 前缀的图纸目标会落入 legacy 分支。**

- **P1**　`_looks_like_code_task` 只检查规范化后的字符串是否以 `DRW-` 开头。相对路径前缀会让 `code_target` 为假、`target_drawing` 为空。无 `drawing_id`、无三轴时，该请求可写入 `dispatch.started` 并进入 runner。即使显式声明为代码派工，跨图比较也会被跳过，只校验所填 `drawing_id` 的激活状态。应在 legacy 分流前统一处理或拒绝点路径段，并覆盖这两种情况。[目标分类](F:/codist/src/codist/dispatch.py:579) · [派工分流](F:/codist/src/codist/dispatch.py:618) · [激活门](F:/codist/src/codist/dispatch.py:663)
- **已核对**　题列三种目标在无绑定、无三轴时均被拒绝，测试断言 runner 调用 0 次、账本无新增。解析出不同图号时返回 `E_DRAWING_NOT_ACTIVE`，仅追加 `dispatch.requested`。同图已注册且激活时放行，`T01`、`offline` 保持兼容。[派工测试](F:/codist/tests/test_dispatch_events.py:119) · [跨图测试](F:/codist/tests/test_worker_contract.py:1274) · [同图放行测试](F:/codist/tests/test_worker_contract.py:1309)

本次为只读静态复审。r7 收据所列的 302 项回归通过与现有日志一致。[回归日志](F:/codist/dispatch/DRW-0021/T03/run/r7-regression.out:4)

REVIEW: block