# DRW-0047/T02 施工报告（督导面 8 条债 + 2 处基线回归收口）

- **Dispatch ID**: `D-281750b6021b4357895bb43f94e32830`
- **Run ID**: `ceabbdb20e9342cb8d2f18fdbdefc4b9`
- **目标任务**: `DRW-0047/T02`（`fix-only`，`REQ-174` / `REQ-175` / `REQ-178` / `REQ-180` / `REQ-181`，`AC-200` / `AC-201` / `AC-204` / `AC-206` / `AC-207`）
- **终态意图**: `ready_to_accept`（宿主自评审第 3 轮 `reviews/D-281750b6021b4357895bb43f94e32830-r3.json` 结论 `pass-with-notes`，0 P0 / 0 P1 / 1 条 P2 `F-07` 顺延登记）

## 一、核心改动与规模

### 1. 两处声明基线回归修复

1. **基线回归 A（`src/codist/review_channel.py`）**：
   - `HostReview.__init__`（第 1063 行）在 `legacy_config_present(self.root)` 为真时，改与 `probe()` 保持同一优先级：直接读取 `reviewers.json` 的 `(kind, provider, model)`，并仅对需校验复用声明的评审类型调用 `_reuse_binding`（不因无关的旧 `prd` 声明阻断 `code` 评审）。修复 `tests.test_supervisor_wake`（原 25F+2E）与只读跑道 `tests.test_p2_debt_gate`（原 5F）。
   - 行数：**1402 / 1415 行**（净增 **0** 行）。
2. **基线回归 B（`tests/test_supervisor_preview.py:407`，在案例外）**：
   - 仅将第 407 行断言字面量同步为 DRW-0045 宿主执行自评审文案（包含 `Self-review is host-executed` 与 `review-request-<round>.json`），断言条数、意图及该文件其余 5422 行均零改动。
   - **例外理由**：提示词自评审指引文案是 DRW-0045 有意改动的，测试字面量滞后；已按本图 rev3 任务指引单行同步。

### 2. 八条督导面债收口

1. **`src/codist/supervisor_authority.py`（400 / 400 行，净增 0）**：
   - **D-3359 F-11**：`verify_journal_entry` 对 `state=="committed"` 且无 `[op:]` 前缀的旧按键 journal，在先逐项验证 `committed_seqs` 为合法范围内整数、唯一且与已验证账本事件完全一致时放行重放（非法非整数如 `[[]]`/`[{}]` 报 `/journal` conflict，不抛裸 `TypeError`）；对无标签旧 `pending` 给出显式迁移/人工处置 conflict；新记录仍强制 `[op:]` 标签。
   - **D-3359 F-12**：`not allowed` 分支按写入端同一规则生成带/不带 `[op:]` 标签的预期 payload，核对 `decision.ledger_events` 与 `planned` 的完整 payload（含 `task.blocked` 业务字段）。
2. **`src/codist/supervisor.py`（400 / 400 行，净增 0）**：
   - **D-9b4d F-01**：`_handover` 的 `--takeover` 在 `existing is None` 时不再先调 `guard.rotate` 或依赖 `assert existing is not None`；直接落 `capability.denied` 并抛出结构化业务拒绝 `LeaseError(E_SCOPE_DRIFT, "/lease", ..., "business_reject")`，不留半截租约状态。
   - **D-7b71 F-02**：`_publish_wake` 去掉 `replace_wake` 分支的 `ex == dict(pkt)` 短路，并在 `SupervisorBudget._locked()` 内完成包归属校验、待替换意图落盘、写包与收据提交；旧包不被误认为新阻塞已投递，替换写包失败不覆盖既有收据。
3. **`src/codist/supervisor_adhoc.py`（400 / 400 行，≤400）**：
   - **D-96e8 F-02**：`AdhocDrainCoordinator.guard_tick` 的 `frozen` 分支在返回 `adhoc_frozen` 前复用唤醒包停机判定——存在 `wake_packet.json` 且无活动 worker 时设置 `wake_packet` 并调用 `request_stop()`，不解冻工作区、不推进主队列。
   - **D-96e8 F-03**：`_check_modified_lines` 与 `_read_before_lines` 共用 `_read_bounded_lines`，按共享字节余额有界读取并在 UTF-8 解码前扣减已读字节；越限报 `RANGE_ERROR`。`_audit_changes_locked` 在收集行级越限时仍保留已识别的受保护/越权路径；`_finalize_write_dispatch` 为越权路径记录 `capability.denied`、持久化失败终态 `dispatch.ended` 并转入可确认的 `awaiting_confirm`，不陷入恢复死循环。
   - **D-96e8 F-09**：`_write_state_atomic` 在仓外权威镜像提交后，工作区投影写失败（含多硬链接引发的 `AdhocError` 与 `OSError`）仅向 `ops.jsonl` 记 `warn` 事件 `supervisor.adhoc.projection_failed`，不改变 CLI 成功结果。
4. **`src/codist/next.py`（637 / 641 行，≤641）**：
   - **D-0ab6 F-02**：`_read_drawing` 在解析前按 `MAX_DRAWING_BYTES` 有界读取，超限直接抛出 `NextError(..., code="E_FIELD_OUT_OF_RANGE")`，`drawing_parse.parse_document` 调用次数为 0；`next.main` 避免重复打印错误码前缀。

### 3. 边界与写集核对

- 仅修改声明写集内的 10 个文件（`undeclared: []`）：`src/codist/review_channel.py`、`src/codist/supervisor_authority.py`、`src/codist/supervisor.py`、`src/codist/supervisor_adhoc.py`、`src/codist/next.py`、`tests/test_supervisor_authority.py`、`tests/test_supervisor_adhoc.py`、`tests/test_next.py`、`tests/test_supervisor_wake.py`、`tests/test_supervisor_preview.py`（仅第 407 行）。
- 禁改路径 `src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/ledger_store.py` 等一字未动；三个只读回归跑道 `tests/test_p2_debt_gate.py`、`tests/test_supervisor_converge.py`、`tests/test_supervisor_handover.py` 零改动；未改账本、图纸、评审记录、队列或注册确认；未执行任何 Git 写操作。

## 二、门禁与先红后绿证据

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-06 | red | `{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next tests.test_supervisor_wake` | 1 | `run/C-06.out` | `d737a1688e82f4dfe243d40f0341bcca4d1fe6c8561c22714a6839d61c60aff5` |
| C-07 | green | `{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_wake` | 0 | `run/C-07.out` | `4dd16cf535aaed9e93f96f9f23b828aa22f1021f30eebd2c37cc5c0e5d69b7af` |
| C-08 | green | `{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_wake` | 0 | `run/C-08.out` | `0bb6fa5267f3c2d855ebf8c5a4287b17200e396a5a6639e216fc95abcefd714f` |
| C-09 | green | `{python} -m unittest tests.test_supervisor_adhoc tests.test_next` | 0 | `run/C-09.out` | `cb00dbb087a0f3fefd8ccabbd0c488e39ab976ae3a59a668dc1627466b95e208` |
| C-10 | green | `{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next tests.test_supervisor_wake` | 0 | `run/C-10.out` | `6eb54848466fb52e29754d4bd6cbf1b67d55f8134fcf17a2e17b630ade84dc0e` |
| C-11 | green | `{python} -m unittest tests.test_supervisor_preview tests.test_p2_debt_gate tests.test_supervisor_converge tests.test_supervisor_handover` | 0 | `run/C-11.out` | `17f299e5302cb8fb8ef16580095cb69b0eb162c2cbe96944589c58c42d391e89` |
| C-12 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/C-12.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- **先红后绿时序**：`dispatch/DRW-0047/T02/run/C-06.out` 与 `run/workers/ceabbdb20e9342cb8d2f18fdbdefc4b9/C-06.out` 字节完全一致（125965 B，退出 1，点名全部 8 个新增复现用例失败：`test_legacy_journal_without_op_tag_replays`、`test_denied_receipt_compares_full_payload`、`test_cold_takeover_without_lease_rejects`、`test_frozen_tick_requests_stop`、`test_modified_lines_bounded_read`、`test_projection_failure_keeps_cli_ok`、`test_replace_wake_requires_packet_identity`、`test_next_read_drawing_bounded`），且落盘时间严格早于全部 5 个改动实现文件的最后修改时间。
- **附加回归验证**：`py -X utf8 -m unittest tests.test_review_bridge tests.test_supervisor_p2_042` 41/41 全部通过（退出 0）。
- **架构与受审束**：`codist.arch check` `findings: []`；`dispatch/DRW-0047/T02/task.diff`（SHA-256 `428e57db68c3848a1566a2c28fc313e74255bf193a4da1537b5c105862e99d48`）与 `dispatch/DRW-0047/T02/code-bundle.json`（SHA-256 `11c05a5823e3fbe328bcf2b9db5fd5cc0ce5a6a6d5fa1c00450dd77f6117dfe1`）均通过 `code_bundle.verify_bundle`；`run/workers/ceabbdb20e9342cb8d2f18fdbdefc4b9/gate-results.json` 已通过 `worker_receipt.gate_receipts`。

## 三、宿主评审桥自评审链（3/3 轮，均由宿主执行）

- **Round 1（baseline）**：`reviews/D-281750b6021b4357895bb43f94e32830.json`（SHA-256 `c036061f2e96ec1932baa5377ea5c6ea220a40c4c7aabd56f2978a4076d1e75a`，`fail`）——1 P1（`F-01`）+ 4 P2（`F-02`–`F-05`）+ 1 P3（`F-06`）。
- **Round 2（delta）**：`reviews/D-281750b6021b4357895bb43f94e32830-r2.json`（SHA-256 `4aaba2e741e5d1ed3216366dc29a4804458c941cdbf7528232741e6ed6f57704`，`pass-with-notes`）——R1 全部 6 项（`F-01`–`F-06`）**`resolved`**；新增 2 条 P2（`F-07`、`F-08`）。
- **Round 3（delta）**：`reviews/D-281750b6021b4357895bb43f94e32830-r3.json`（SHA-256 `af175936616dc72c1b16475ce023f11e9d34490ce2cd91f6e5ba7a45047a8cc2`，**`pass-with-notes`**）——`F-08` **`resolved`**；最终剩余 **0 P0 / 0 P1 / 1 P2（`F-07`）**，评审明确声明「可作为放行依据」。

| 编号 | 级别 | R3 状态 | 处置说明 |
|---|---|---|---|
| **F-01** | P1 | **`resolved`** | `supervisor_adhoc._finalize_write_dispatch` 捕获 `RANGE_ERROR`，持久化失败终态 `dispatch.ended` 并转入 `awaiting_confirm`，`sync_drain` 不循环、`confirm` 恢复 `idle`。 |
| **F-02** | P2 | **`resolved`** | `supervisor_authority.verify_journal_entry` 先逐项验证整数与范围再做 `set(cs)`，不可哈希 JSON 值稳定返回 `/journal` conflict。 |
| **F-03** | P2 | **`resolved`** | `supervisor_adhoc._read_bounded_lines` 在 UTF-8 解码前扣减共享字节余额，解码失败文件照常计入配额。 |
| **F-04** | P2 | **`resolved`** | `supervisor._publish_wake` 在 `SupervisorBudget._locked()` 内完成归属检查与写包，替换写失败不覆盖旧收据。 |
| **F-05** | P2 | **`resolved`** | `review_channel.HostReview` 按评审类型分别校验旧配置复用声明，无关旧 `prd` 声明不阻断 `code` 评审。 |
| **F-06** | P3 | **`resolved`** | `next.main` 对已含错误码前缀的 `NextError` 不重复拼接前缀。 |
| **F-08** | P2 | **`resolved`** | `supervisor_adhoc._audit_changes_locked` 收集行审计 `RANGE_ERROR` 时保留已确认越权路径，照常落 `capability.denied` 与双原因摘录。 |
| **F-07** | P2 | `open`（移交 P2 债表） | `supervisor._publish_wake`（R19）：替换包写成后若最终收据写入中断且下一 tick 以新时刻重建候选包，`pend_ok` 因比较 `ex == dict(pkt)` 而不匹配新 `at`。因已达 3 轮自评审上限且评审结论为 `pass-with-notes`（可放行），交由验收流程按 `handoff: ["F-07"]` 登记为后续 P2 债。 |
