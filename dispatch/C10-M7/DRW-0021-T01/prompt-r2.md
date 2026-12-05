# C10-M7 · DRW-0021/T01 r2：解决 requested/started 配置摘要接缝

## 冲突

T01 按图纸在 `dispatch.requested` 之后、`started` 之前跑探针；`requested.config_digest` 只能是**探针前的配置集摘要**，实际 `group_id` 要到探针后才知道。T04 的 `check_receipt` 却要求收据 `config.config_digest` 等于 `requested.config_digest`，而收据摘要又必须由实际 `group_id` 重算，二者不可能同时成立。

## 督导裁定（本轮授权改 worker_receipt）

**收据配置绑定实际 `started`，不绑定探针前的 requested 摘要。**

- `worker_receipt.check_receipt(receipt, requested=None, started=None)`：
  - 若 `started` 存在且其 payload 有 `group_id`：用 `started.payload` 的实际 `group_id` / `prompt_sha256` / `worker_md_sha256` 对照收据 `config`；**不要**再要求 `config.config_digest == requested.config_digest`（requested 是配置集摘要）。
  - 若没有 `started`（旧两事件/legacy）：保留现有 requested 摘要一致性。
  - 收据 `config_digest` 仍必须等于 `content_hash({group_id,prompt_sha256,worker_md_sha256})`（实际组）。
- `require_receipt_for_submit(submission, requested)`：把 `submission["started"]` 传给 `check_receipt`，并继续走 `_check_started_config`。
- 保留 T04 的字段闭集、序列化、at、`not_applicable` 边界；只改配置摘要绑定点。

## 测试

- 保留 T04 的 requested 摘要不一致负例（无 started 的 legacy 路径）。
- 新增：requested 是配置集摘要（无 group）、started 有实际组，收据与 started 一致 → **放行**；收据与 started 组不同 → 拒。
- T01 `Channels` 全绿；`Receipt` 全绿；AC-170/c1..c4、AC-173/c1..c5 逐条；指定回归（Types/PromptDocs/Stage/Events/Budget/Authority/SelfReview/Docs/dispatch_events/skills/m6_review）0。
- 不跑全量/`arch check`。

允许改：`worker_receipt.py`、`tests/test_worker_contract.py`（Receipt 相关测试与 Channels）、`tests/fixtures/worker/channels/`、T01/T04 receipt。不写 Git/注册/碰图纸账本。证据 `run/`。末尾 `STATUS: done|blocked`。
