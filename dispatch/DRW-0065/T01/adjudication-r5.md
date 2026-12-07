# DRW-0065/T01 · propose_pending 裁决 r5

结论：批准一次有界续派，将宿主评审 primary 改为原生 Codex 通道后复用原累计 T01 包；不是 accept。

## 已核验事实

- wake packet SHA-256 `a176387950041468194aeb65f0ec90bff366b8c339851c08814b285ac11dbd03`，trigger=`propose_pending`，proposal=`terminal:eb50e7e2e07a2253632c53abeb883cf690f0dd7be4d7f55e3e7def123c8dd6d4`。
- dispatch `D-42a8e0e5629c4e04b1b049685569a14a` / run `58cc612ab8414b169e4038d4ef67c48f` 已结束于 seq 2053；17 个注册门禁全达预期，denylist `checked=1204, changes=[], errors=[]`。
- 累计包校验与 live `arch_check`/绿门禁均已通过；宿主自审失败为 `E_FIELD_OUT_OF_RANGE / unsafe_channel_argv`，`report=null`。
- 根因一：五类 `review.*` primary 使用手写 `custom-cli` argv，包含宿主安全门拒绝的 `-c`、`--cd`、`{project}` 等参数。
- 根因二：fallback agy 的宿主代码快照来自已提交 `HEAD`，未包含工作区 agy stdin 修复，仍触发旧 30,000 字符上限。

## 处置与验证

- 按操作员 2026-12-07T07:47:01-05:00 配置/适配器直修授权，仅将五类 `review.*` priority=1 改为原生 `channel=codex` 并删除手写 `argv`；模型、effort、timeout、priority、只读属性与 fallback/worker 梯子不变。
- 配置 SHA-256 `734d4ecbe4ad18241f4dd4a4a194feb3caa9f64b929f0b3c7b62745cb8f3e066`；五类 primary 的 `_unsafe_cli_argv` 均为 `False`。
- `tests.test_agents_config + tests.test_review_channel` 51 项通过；`supervisor check-config` 通过。
- 真实原生 Codex 只读探针退出 0，`ok=true`、`terminal=succeeded`、`session_terminal=succeeded`、`has_receipt=true`。
- T01 三份实现、`code-bundle.json`（`dacf8bdd…`）与 `task.diff`（`5b1f02a5…`）哈希未变。

## 裁决与边界

- `proposal_decision=continue`。
- 保留现有 T01 实现、累计包与原始红/绿收据；下一次官方派工在锁内绑定同一累计包，由原生 Codex primary 完成宿主自审。
- 宿主快照固定 `HEAD` 的 fallback 限制登记为独立工具债，本轮不改快照语义、不提前写 Git。
- 裁决落账后必须在最新 ledger head 重新暂存累计包；暂存后不再修改任何工作区文件，直至 dispatch 消费。
- 不 accept、不写 Git、不合并 PR #3；若再次失败，按确切证据停机，不盲目重派。
