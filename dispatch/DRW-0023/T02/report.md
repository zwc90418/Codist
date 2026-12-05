**T02：done；propose(continue)。** DRW-0023 rev4（`4bbf188b90b528388f18809a2953dda87b07e61413f9c40c1e1883ab402270e9`）的 REQ-168 / AC-194 c1–c3 按红转绿通过，R5 独立复审 `pass`，提请督导验收。不修改图纸、账本或任务状态。

## 交付文件

- `src/codist/channel_adapter.py`（新建）：两方法协议、串行探针与纯退避决策、原生和离线装配、进程及终态收据。SHA-256：`05da28a87c44b39d217c36a7249abd23b1f3cec7b815857dd7188076b9ef767d`。
- `tests/test_channel_adapter.py`（新建）：按 AC-194 命名的三个离线 case。SHA-256：`1ee0cddcf86701b4585744018f31d4825c794eaa3eb82ce1827870fda1bda6f6`。
- 图纸未列的证据文件（均在 `dispatch/DRW-0023/T02/`）：`report.md`（本回执）；`review-task-r2.md`、`review-task-r3.md`、`review-task-r4.md`、`review-task-r5.md`；工具生成的 `review-r2.json`、`review-r3.json`、`review-r4.json`、`review-r5.json`；工具日志 `review-r2.attempt1.log`、`review-r3.attempt1.log`、`review-r4.attempt1.log`、`review-r5.attempt1.log`。未改任何图纸未列的既有生产文件，含 `scripts/dispatch_session.py`。

## 验收证据

Windows 命令在仓库根执行，`PYTHONPATH=src`。

| 证据 | 命令 | 退出码与关键输出 |
|---|---|---|
| C-01 红 | `py -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree` | 1，交付物均不存在时 `ModuleNotFoundError: No module named 'tests.test_channel_adapter'` |
| C-02 / c1 | `py -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree` | 0，`Ran 1 test / OK`；首可用组锁定、临时配置换 argv、`shell=False`、EOF、双流各 1 MiB 以上、父子进程均退出 |
| C-03 / c2 | `py -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff` | 0，`Ran 1 test / OK`；非法占位拒绝且执行器 0 次，15m / 1h / 3h 退避，业务轮次扣减为 0 |
| C-04 / c3 | `py -m unittest tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state` | 0，`Ran 1 test / OK`；三通道离线回放，独立签名/钉模型、结构化终态、退出码和本次收据均有断言 |
| 适配器套件 | `py -m unittest tests.test_channel_adapter.ChannelAdapter` | 0，`Ran 3 tests / OK`；WSL Ubuntu 的 `PYTHONPATH=src python3.12 -m unittest tests.test_channel_adapter.ChannelAdapter` 同样退出 0、3 项通过 |
| 架构门禁 | `py -m codist.arch check arch/ARCH-0001.md` | 0；T01 基线 6 条告警，本轮 7 条，只新增 `channel_adapter` 的 `W_ARCH_PLANNED_MATERIALIZED`；399 行 |

Windows 邻接回归：`py -m unittest tests.test_channel_adapter.ChannelAdapter tests.test_agents_config.AgentsConfig tests.test_dsh_bridge tests.test_review_channel` → 0，`Ran 72 tests / OK`（适配器 3 + 邻接 69）。默认测试不调用真实 agy、Codex 或 DSH；进程测试仅启动本地 Python 夹具，DSH 测试替换 HTTP 传输。

## 自评审与 §5 风险

- R1 只评审 rev3 的旧阻塞证据。R2/R3/R4 分别发现 6/5/2 条 P1/P2，已修复并增补回归；R5 `pass`、`findings=[]`，独立评审落盘后才写回执。R2–R5 均用 `py scripts/review.py --prompt-file dispatch/DRW-0023/T02/review-task-rN.md --out dispatch/DRW-0023/T02/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`（`N` 替换为轮次），工具退出 0；结论取各 JSON，而非评审工具退出码。
- **WIRING_NEG**：W-03 按 rev4 绑定 c2；c2 和 c3 均单独验证 `{input}` 返回 `E_FIELD_OUT_OF_RANGE`、执行器调用数为 0、无新文件。不以测试退出 0 代替负例断言。
- **CASE_ASSERT**：X-02/X-03 重复了 c1 首句，实际验收按注册 PRD 全句及 rev4 裁定执行。agy 评审用 `--mode plan`、`--json-schema`；施工以解析后的项目根为工作目录，不引入文件级允许写集。Codex 同时核对退出码、绑定本次请求的收据和会话成败。DSH 以精确工作区 ID 新建签名会话并显式 `selectModel`；既有桥只确认入队，未提供可验证会话终态，故返回并记录 `terminal_state_unverifiable`；文件出现或退出 0 均不算成功。
