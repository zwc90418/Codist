**T05 r2 复审通过。** r1 的 P1、P2 均已关闭。

- **P1**　`append_worker_event` 在追加业务事件前调用 `require_role`。拒绝时，运行时先向真实 `Ledger` 写入 `capability.denied`，再抛出对应错误。非 current 写入和修改报告共用这条拒绝路径，测试通过 `verified_events()` 回读并核对事件、对象、操作者和原因。[运行时入口](F:/codist/src/codist/worker_runtime.py:251) · [回读断言](F:/codist/tests/test_worker_contract.py:1414)
- **P2**　`doctor --skills` 比对运行时 `worker_events` 的实际类型集合。负例从权限表移除 `code` 后，`doctor.check_skills` 返回 `E_DOCTOR_MISSING`，并准确指向 `worker_runtime.worker_events`。[漂移检查](F:/codist/src/codist/worker_config.py:139) · [缺类负例](F:/codist/tests/test_worker_contract.py:1493)
- **回归**　四类 worker 权限、自评审配置限制、报告原始字节 SHA-256 校验及仅 supervisor 可 waive 的边界均保留。已有运行记录显示权限 9 项、自评审 5 项、指定回归 222 项全部通过。本次按要求只读核对，未重跑套件或改写文件。[T05 收据](F:/codist/dispatch/C10-M7/T05/receipt.md:1)

REVIEW: pass