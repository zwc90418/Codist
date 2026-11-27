# DRW-0020/T02 收口阻塞

## 旧 CLI 验收与 REQ-141 的权限冲突

`tests.test_dispatch_events.DispatchCliTest` 有三条用例期望无身份的 `codist.flow dispatch --once` 成功触发 runner。该 CLI 调用 `dispatch.once` 时只有 root 和规格路径。按 REQ-141，这条直接发起路径现以 operator 身份被拒，返回 2 并留痕。若恢复这三条用例的旧预期，同一个入口将重新允许 operator 执行 runner。可信督导 API 仍能执行旧规格，Stage 已覆盖。

下一步由督导更新 `tests/test_dispatch_events.py` 中的旧 CLI 验收，将成功派发断言迁到可信督导调用。若需要督导使用命令行执行，需在 `src/codist/flow.py` 提供可信身份来源与必填 stage 参数，再复跑 CLI 验收。这两个文件超出 T02 白名单。

## 独立评审通道不可用

只读评审命令及 `--ephemeral` 重试均以退出码 1 结束。当前沙箱拒绝初始化 app-server，评审输出文件为 0 字节。督导需从允许启动独立评审的会话重跑同一命令。完整错误在 `run/07-review-console.out`。

STATUS: blocked
