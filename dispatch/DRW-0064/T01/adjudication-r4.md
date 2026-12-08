# DRW-0064/T01 rev3 恢复时间契约冲突裁决

## 结论

worker 发现的冲突成立，但不需要再升图纸。PRD-0001 rev53 的 REQ-210 / AC-236 高于旧测试断言；DRW-0064 rev3 的 D-03、C-05、C-06、W-01/W-04 与派工书第 5 项已明确要求连续可见前缀、未来事实不可见、`commit_time` 不得越过 `observed_at`。两条旧断言锁定的是被本轮取代的“打孔过滤 + 未来时钟膨胀”行为，不能为保旧断言而违反已注册权威。

批准一次有界续派，按现有 rev3 写集迁移测试并完成实现；本裁决不是受理，不放宽 AC-236 或 C-01–C-08。

## 必须落实的精确口径

1. `aware_events_up_to(events, at)` 必须返回唯一连续可见前缀，不得再做逐条时间打孔。首条事件时间晚于观测点时，返回空前缀；即使后续某条事件早于观测点，也不得越过未来首条被返回。
2. `commit_time(events, observed_at, target=None)` 与带 `target` 的公开入口都不得返回晚于 `observed_at` 的时间。保留函数签名、时区硬检、异常类型和薄包装兼容；旧的无 target 全列表未来最大值断言必须迁移，不得保留为生产语义。
3. `tests/test_supervisor_recovery_projection.py` 的裸短标识用例改为同一夹具上的两个观测点：
   - 较早观测点：未来首次激活整段不可见，`terminal_attempt` 为 None，`commit_time` 等于该观测点；
   - 较晚观测点：首次激活已可见，原有请求绑定、终态因果、裸短标识兼容、`matching_end` 与信封/裁决断言全部保留并逐项通过。
4. `tests/test_supervisor_resume.py` 的时间视图用例保留无时区、非法值、空列表与偏移解析反例；将逆序夹具的较早观测点断言改为空前缀，并新增“未来首条封锁后续可见事件”的精确反例。较晚观测点再验证原有公开 API 行为。
5. 不得删 case、加 skip/expectedFailure、削弱 CAS/授权/信封/裁决断言或留 force 后门。C-01 red 必须仍是实现前的断言失败；C-02–C-08 的命令和退出码不变。

## 证据

- `run/workers/0e2d20cd78714c0398b052f5f81c33d9/recovery-contract-conflict.out`：旧绑定与旧公开 API 通过；限制 `commit_time` 后旧期望失败；逆序输入旧过滤返回 `[2]`，新连续前缀返回 `[]`。
- `dispatch/DRW-0064/T01/blocked.md` rev3 本轮恢复判据冲突段。
- `prd/PRD-0001.md:2577,7170`：唯一可见前缀、九类消费者与历史/未来边界。
- `drawings/DRW-0064.md:144-160,217,1183-1236`：C-05/C-06、D-03 与 W-01/W-04。
- `dispatch/DRW-0064/T01/prompt.md:34`：删除时间膨胀、`commit_time` 不越观测点、保留裸短标识兼容。

## 后续

按 rev3 重新派发 T01。仍须独立 astra @2 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 正式受理后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
