**DRW-0021/T01 r3 复审通过。** r2 的三项问题均已修复，收据接缝和原有断言未见回退。

- 未注入 `probe` 时，默认探针按优先级跳过不可用的 `codex`、`dsh`，选中第三组 `local`。测试核对了 `dispatch.started` 的实际组与命令子进程收到的四个通道字段。[默认探针用例](F:/codist/tests/test_worker_contract.py:1801)
- 有 `worker_type` 且类型配置、默认配置均缺失时，派工以 `E_FIELD_MISSING` 拒绝，账本为空，runner 调用次数为零。省略 `worker_type` 的旧调用仍跳过探针，保留原启动事件格式。[缺配置与兼容用例](F:/codist/tests/test_worker_contract.py:1835)
- AC-170/c3 按 W-01 返回 `E_FIELD_OUT_OF_RANGE`。错序时账本仅有 `dispatch.requested`，runner 未执行。[错序用例](F:/codist/tests/test_worker_contract.py:1877)
- 收据仍以 `started.group_id` 绑定实际组。真实启动事件生成的收据可提交，错组或误用请求计划摘要均被拒绝。[提交接缝](F:/codist/tests/test_worker_contract.py:1744) · [拒绝断言](F:/codist/tests/test_worker_contract.py:1356)

既有运行记录显示 `Channels` 9 项、`Receipt` 12 项、指定回归 227 项均通过。[T01 收据](F:/codist/dispatch/DRW-0021/T01/receipt.md:62) 本次按要求只读复核，未重跑套件。当前工作区只读，结论未写入 `dispatch/DRW-0021/T01/codex-review-r3.md`。

REVIEW: pass