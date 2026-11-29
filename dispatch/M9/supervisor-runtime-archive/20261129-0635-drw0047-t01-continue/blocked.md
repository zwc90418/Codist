STATUS: blocked

# DRW-0047/T01 施工阻断报告（Round 2 宿主评审返回 `status=failed`，按合同停机申请 `propose(continue)`）

- **Dispatch ID**: `D-59e04c48c1c346d08bdc23706004bc15`
- **Run ID**: `456af0fc395d4840b53efdbed990ab27`
- **Terminal State**: `propose_pending`（已落盘 `run/workers/456af0fc395d4840b53efdbed990ab27/terminal.json`）
- **Proposal**: `propose(continue)` — 所有 5 条目标债（`D-512b3c0c` F-01…F-05）及 Round 1 自审全部 6 条发现（F-01…F-06）均已完成实现与全绿验证，仅因 Round 2 delta 宿主评审两路通道均未产出合规结构化作答（`status="failed"`），按宿主评审桥合同停机上报，建议督导直接安排新一轮干净基线评审或续跑验收。

## 一、阻塞原因（卡在哪个对象的哪条规则）

- **阻塞对象**：`dispatch/DRW-0047/T01/review-result-2.json`（对应 `review-request-2.json`，`request_sha256=97080273a4c794b633f47c47dd05d45f870515b16a6c8a1c9c8a19b73248a024`）
- **触发规则**：宿主评审桥合同（`worker_prompt`：`if status!=completed, stop and propose via run/workers/<run_id>/terminal.json (propose_pending)`）与硬规矩 3（评审未达 `completed` 不写 `report.md`）。
- **回执原文摘要**：
  - `status`: `"failed"`（`ok: false`，`exit_code: 2`）
  - `code`: `"E_FIELD_MISSING"`，`error_kind`: `"input_error"`，`reason`: `"input_incomplete"`
  - `message`: `通道没提供结构化作答（已尝试 2 路全部失败）：[priority=1 codex/custom/gpt-6.2-astra] verified_output: bytes=15471 答案结构不合格(/findings/line: delta 在未改旧行新增阻塞 finding：F-09) preview='{"lenses`
  - **原因说明**：Round 1（`reviews/D-59e04c48c1c346d08bdc23706004bc15.json`，SHA-256 `00a5e9e2d460c179780da9750f28d4823765c20ad2901c168f631b6e5e903324`）因 `F-06` 指出 `task.diff`（当时用 `git diff` 生成）缺少未跟踪测试文件 `tests/test_review_bridge.py` 的补丁；Round 2 改为基于 `D-512b3c0c` 评审前基线快照生成包含生产文件与测试文件两者的精确 `dispatch/DRW-0047/T01/task.diff` 后，评审者在 delta 轮次里把新阻塞项 `F-09` 标在了本次 diff 未改动行号上，被 `review_lenses._delta` 结构门拒收且备路同样失败，导致未落盘 `-r2.json` 报告。

## 二、已完成并验证的实现与自审修复

1. **原任务 5 条目标债（`D-512b3c0c` F-01…F-05）全部完成**：
   - `F-01`（同字节重投拒绝回执）：`src/codist/review_channel.py` 在 `_state["sigs"]` 与终态回执 `request_sig` 中跟踪每轮请求文件 stat 签名；缓存丢失/冷重启后原文件未变仍静默放过（0 配额），文件签名变化但字节相同的重投显式落盘 `review-result-<N>.rejected.json`（含 `request_sha256` 与 `round`）。
   - `F-02`（`completed` 前 `review_schema` + 必填 `rubric` 校验）：`_probe_config_sha` 调用 `review_schema.validate_report(doc)`，并校验 `type`、`input.rubric == RUBRIC`、`input.artifact`（含实盘 `code-bundle.json` 路径/sha256/bytes_len）、`rubric.run_channel.probe.actual_group.model`、`config_sha256`、`rubric.lenses.dispatch_id` 与 `round`。
   - `F-03`（in-process runner 取消与退出确认）：`_run_review` 注入 `_BRIDGE_CANCEL` / `cancel` 参数 / `.cancel()` 回调并挂入 `_active_control`，超时与 `close()` 时先发取消再有界 join（协作式 1.0s / 旧双参 0.5s），回执显式记录 `runner_exited`，并在 `ChannelAdapter` 钩子与 `rename_no_clobber` 加取消围栏防止残留线程发包或发布报告。
   - `F-04`（32 MiB 边收边停）：`_snapshot_code_dir` 真实路径改为 `subprocess.Popen(..., stdout=subprocess.PIPE)` 流式计数，越限立即 `proc.kill()` 且临时文件峰值不超限；正常 EOF 分支在 `wait(timeout=5)` 前不提前 `kill`。
   - `F-05`（冷恢复动作可执行）：`cold_recovery_resubmit` 回执文案改为 `stop and propose via terminal.json (propose_pending)`，不再建议必被 `prior_unconfirmed` 拒绝的下轮重投。
2. **Round 1 自审 6 条发现（`reviews/D-59e04c48c1c346d08bdc23706004bc15.json` F-01…F-06）全部修复**：
   - `F-01`（P1）：取消无期限 `th.join()`，统一有界 join + `runner_exited` + 取消围栏；补充无响应 cancel runner 回归用例。
   - `F-02`（P1）：`_probe_config_sha` 绑定实盘 `code-bundle.json` 的 `sha256`/`bytes_len` 及 `lenses.round`；`_valid_stub_report` 改读真实 `code-bundle.json`。
   - `F-03`（P1）：`_probe_config_sha` 先校验 `isinstance(schema, str)` 并捕获 `validate_report` 的 `TypeError/ValueError/KeyError/RecursionError`，消除列表/对象 `schema` 导致无回执异常逃逸。
   - `F-04`（P2）：终态回执持久化 `request_sig`，`_restore_disk_state` 与 `_process_request` 冷恢复时读取，覆盖冷重启前发生的同字节替换。
   - `F-05`（P2）：`_snapshot_code_dir` 区分 `abort_snap` 与正常 EOF，不再误杀正常收尾的生产者，并新增正常 EOF 延迟退出回归用例。
   - `F-06`（P2）：`dispatch/DRW-0047/T01/task.diff` 基于 `D-512b3c0c` 评审前基线快照生成，完整包含 `src/codist/review_channel.py` 与 `tests/test_review_bridge.py` 两个文件的 unified diff，证明既有断言零删减。

## 三、门禁、先红后绿与规模核对

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | run/C-01.out | bf7c00e0c976abbec270c24c22d56275616f0a86c2129e6dc45f347d786d8e27 |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/456af0fc395d4840b53efdbed990ab27/02-C-02.out | 64aa25b5c25867f911958a232b62be0dca028a66013b93a9e859377887573029 |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/456af0fc395d4840b53efdbed990ab27/03-C-03.out | 6456da44b24161c43ad55383a4839e2436246263cef0e939d2cf8f74c37cdc79 |
| C-04 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/456af0fc395d4840b53efdbed990ab27/04-C-04.out | cb4ad0394b830d136424a95566dcdf14193f22925342effe3c8eb7b41c69632a |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | run/workers/456af0fc395d4840b53efdbed990ab27/05-C-05.out | 4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2 |

- **先红后绿**：`dispatch/DRW-0047/T01/run/C-01.out`（与 `run/workers/456af0fc395d4840b53efdbed990ab27/01-C-01.out` 逐字节一致）采集于改动 `src/codist/review_channel.py` 之前，5 条新增复现用例全部以断言失败报红。
- **只读回归跑道**：`tests.test_review_channel` 与 `tests.test_m6_review` 零改动全绿（`run/workers/456af0fc395d4840b53efdbed990ab27/06-regressions.out`，SHA-256 `166daec5a85453db6f30ddf46793c9fba650002baae2085c08dad218efa9122f`）。
- **规模与架构门**：`src/codist/review_channel.py` **1407 / 1415 行**（较原 1411 行净减 4 行）；`codist.arch check` `findings: []`。
- **写集与纪律**：仅修改 `src/codist/review_channel.py`、`tests/test_review_bridge.py` 及本轮运行目录产物；未触碰任何禁写路径；未执行 Git 写操作；未创建 `report.md`；未启用宿主 Goal / 自循环。

## 四、建议下一步（可执行）

- `propose(continue)`：保持当前已验证的 `src/codist/review_channel.py`（1407 行）、`tests/test_review_bridge.py`、`dispatch/DRW-0047/T01/run/C-01.out`（红证）与 `dispatch/DRW-0047/T01/code-bundle.json`，由督导发起新一次派发以干净 baseline 评审完成最终放行（避免 Round 1 全量 git diff 与 Round 2 精准基线 diff 切换触发 delta 旧行校验冲突）。
