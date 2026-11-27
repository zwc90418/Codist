# C10-M7 · DRW-0020/T02 r3：修 2 条 P1/P2

## P1：真实入口补 T01 写权

- `worker_runtime.check_axes` 在非空/互不推导之外，必须调用 `worker_config.write_authority(worker_type, artifact_kind)`；`requirements` + `drawing` 等不匹配组合在 runner 前拒绝为 `E_WORKER_KIND_MISMATCH`。
- `dispatch.once` / 三轴入口复用同一判定；补测试：可信督导提交不匹配组合 → `E_WORKER_KIND_MISMATCH`，runner 调用 0，账本无 `dispatch.started`。
- 不要只测 `prepare_dispatch`。

## P2：operator 审计先于业务校验

- `once` 在解析出有效 `dispatch_id` 后、执行两制品/缺 stage 等业务校验前，先判发起角色；operator 直接 CLI 即使提交“两制品”夹具也应先被拒并写 `capability.denied`，而不是先收到 `E_DISPATCH_MULTI_ARTIFACT`。
- 补一条 CLI 交叉用例：operator + 两制品 → `E_CAPABILITY` + `capability.denied`；可信督导 + 同一夹具 → `E_DISPATCH_MULTI_ARTIFACT`。
- 保持现有合法 operator 拒绝、可信 API 成功路径不变。

## 验证

- `python -m unittest tests.test_worker_contract.Stage tests.test_dispatch_events` → 0
- 8 条 AC-166 逐条 → 0
- 回归 `Types` / `PromptDocs` / `test_skills_inventory` / `test_m6_review` → 0
- 不跑全量；不跑 `arch check`

只改 `worker_runtime.py`、`dispatch.py`、`tests/test_worker_contract.py`、`tests/test_dispatch_events.py`、T02 receipt；不写 Git/注册。证据 `run/09-r3-*.out`。末尾 `STATUS: done|blocked`。
