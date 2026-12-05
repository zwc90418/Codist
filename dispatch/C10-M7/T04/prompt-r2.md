# C10-M7 · DRW-0020/T04 r2：修两条 P1

## P1-1 配置摘要必须对照实际事件

`require_receipt_for_submit` 现在只核对收据自身 `config_digest` 与 `requested`；`dispatch.started` 里已记录的 `group_id` / 提示词哈希 / 类型 md 哈希若与收据 config 不同，仍会放行。

- 在判定中读取同一 `dispatch_id` 的 `started.payload`（以及 `requested.payload.config_digest`），对照收据 `config` 段与实际组、提示词、类型 md 哈希。
- 新增用例：`config_digest` 相同，但 `started.payload.group_id`（或 prompt/worker_md 哈希）与收据不同 → 拒；合法一致 → 放行。
- 不要求 T04 接入提交入口；只判 `require_receipt_for_submit` 本身。

## P1-2 `not_applicable` 只限讨论阶段

- `_check_review` 按 `stage` 判：`review="not_applicable"` 只在讨论阶段允许；其他阶段（如 `prd`/`build`/`reviewing`）使用 `not_applicable` → 拒。
- 补 `test_c4` 变体：把收据和 `requested` 的 `stage` 同时改成非讨论阶段，其余合法，提交判定必须拒。
- 完整/`pending` 的既有语义不变。

## 验证

- `python -m unittest tests.test_worker_contract.Receipt` → 0
- AC-173/c1..c5 逐条 → 0
- 回归 `Types`/`PromptDocs`/`Stage`/`Events`/`Budget`/`tests.test_dispatch_events`/`test_skills_inventory`/`test_m6_review` → 0
- 不跑全量/`arch check`

只改 `worker_receipt.py`、`tests/test_worker_contract.py`、`tests/fixtures/worker/receipt/`、T04 receipt；不写 Git/注册。证据 `run/07-r2-*.out`。末尾 `STATUS: done|blocked`。
