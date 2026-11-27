# C10-M7 · DRW-0021/T01 r3：默认探针、缺配置拒绝、c3 码

## P1-1 默认探针

- `once` 未显式传 `probe` 时不能恒 `transport_unavailable`。接入工具持有的传输适配器/默认探针：至少 `local` 通道可用；不可用通道的真实探测失败；按优先级继续。
- 补默认入口用例：前两组不可用、第三组 `local` 可用 → 实际用第三组，`started` 有组 id/config_digest，不误落 deferred。不要只测注入 probe 的 c1。

## P1-2 缺配置

- `worker_type` 存在但类型配置与全局默认都缺失 → 配置错误拒绝（已登记码），不写 started、不跑 spec runner；
- 只有 `worker_type` 缺失的历史/legacy 调用才允许旧行为（不探针）。

## P2 c3 码

- 图纸 W-01 指定 `E_FIELD_OUT_OF_RANGE`；实现与 c3 断言统一到该码，不再用 `E_CHANNEL_PRIORITY`。

## 验证

- `Channels` → 0；AC-170/c1..c4 逐条 → 0
- `Receipt` → 0；指定回归（Types/PromptDocs/Stage/Events/Budget/Authority/SelfReview/Docs/dispatch_events/skills/m6_review）→ 0
- 不跑全量/`arch check`

只改 `channel_probe.py`、`dispatch.py`、`review_channel.py`、`tests/test_worker_contract.py`、`tests/fixtures/worker/channels/`、T01 receipt；不写 Git/注册。证据 `run/`。末尾 `STATUS: done|blocked`。
