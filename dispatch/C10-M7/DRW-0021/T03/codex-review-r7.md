**P1 仍有一处。Windows 盘符相对路径可绕过代码激活门。** 当盘符直接连接图号时，`_normalize_target` 将首段判为普通 legacy 目标。无 `drawing_id`、无三轴的新派工因此跳过 `require_active`，可写入 `dispatch.started` 并调用 runner。应在 legacy 分流前拒绝带盘符的目标，并补测 runner 调用为 0、账本无新增事件。[目标解析](F:/codist/src/codist/dispatch.py:404) · [激活门](F:/codist/src/codist/dispatch.py:670)

r6 点名的 `./`、`.\` 前缀已修复。测试对这两种无绑定目标，以及 `//`、内部 `..`、图号尾随空格，均断言拒派、runner 调用为 0、账本无新增。已注册激活的同图点路径放行一次，`T01`、`offline` 保持兼容。本次为只读静态复审，r8 收据中的 39、24、302 项通过数与现有日志一致。[拒派与兼容用例](F:/codist/tests/test_dispatch_events.py:119) · [同图放行用例](F:/codist/tests/test_worker_contract.py:1221) · [r8 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:137)

REVIEW: block