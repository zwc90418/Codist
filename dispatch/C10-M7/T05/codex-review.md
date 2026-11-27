**T05 阻塞。** 权限函数能区分四类 worker，但有两条验收判据尚未满足。

- **P1 · 类型越权缺少运行时留痕。** `require_role` 返回拒绝字段，`Authority._audit` 再由测试代码把字段写入真实临时账本。生产账本入口只检查 `actor.role`，不会调用 worker 类型表。因此，三种特权事件已有角色级留痕，但未知 worker 类型仍可能按普通 worker 获准发事件，非 current 写入等本地拒绝也没有生产调用方记账。应保留纯判定函数，在实际请求边界统一判定并记录拒绝，测试从该边界发起请求、只回读账本。[权限判定](F:/codist/src/codist/worker_runtime.py:215) · [账本入口](F:/codist/src/codist/ledger_store.py:318) · [测试代写位置](F:/codist/tests/test_worker_contract.py:1414)
- **P2 · doctor 检不出权限表漏项。** `Authority.test_c4` 自行比对 `worker_events`，而 doctor 的 `skill_drift` 只比较 `_TYPE_MAP`、skill 声明和 `worker/` 文件名。即使权限表整类缺失，doctor 仍可报绿。应让 doctor 比对实际权限表，并用缺一类的负例验证 `E_DOCTOR_MISSING`。[漂移检查](F:/codist/src/codist/worker_config.py:138) · [c4 断言](F:/codist/tests/test_worker_contract.py:1459)

其余判定符合预期：草稿与已注册图纸、候选与最终 coverage、current 与非 current 均有区分。自评审拒绝选组及模型、rubric 覆盖，waive 仅放行督导。报告校验使用原始字节 SHA-256，测试覆盖了等长且保留 mtime 的篡改，以及只重签 confirmation 时仍有效。[自评审判定](F:/codist/src/codist/worker_runtime.py:250) · [哈希断言](F:/codist/tests/test_worker_contract.py:1536)

本次只读，未跑套件或写入 `dispatch/C10-M7/T05/codex-review.md`。T05 目录缺少指定的 `run/`，已有运行输出可在 `console.log` 核对。施工日志所见补丁均在授权范围内，未见 T05 修改注册图纸、账本或写 Git 的记录。[施工日志](F:/codist/dispatch/C10-M7/T05/console.log:8403)

REVIEW: block