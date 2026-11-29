STATUS: done

# DRW-0047/T04 施工报告（修复 F-07：唤醒包替换收据的重试可回收）

- **Dispatch ID**: `D-f47dd503bd0646e2a0bc612831f5eb1c`
- **Run ID**: `0b765a66ab314ddcb03223f3a98d989f`
- **目标任务**: `DRW-0047/T04`（`fix-only`，`REQ-174` / `REQ-175` / `REQ-178` / `REQ-180` / `REQ-181`，`AC-200` / `AC-201` / `AC-204` / `AC-206` / `AC-207`）
- **终态意图**: `ready_to_accept`（宿主自评审第 1 轮 `reviews/D-f47dd503bd0646e2a0bc612831f5eb1c.json` 结论 `pass-with-notes`，0 P0 / 0 P1 / 0 P2 / 1 非阻断 P3；`done` 表示施工交付完毕，验收由督导裁决）

## 一、改动与边界核对

1. **核心修复（`src/codist/supervisor.py:115-118`）**：
   - 在 `_publish_wake` 中移除 `owned` 与 `pend_ok` 对「磁盘上的 `wake_packet.json` 与本次重建包逐字相等（`ex == dict(pkt)`）」的约束，改为按磁盘包规范化摘要（`ex_sha`）、`block_id`、`target`（及 `pend_ok` 的替换身份 `replace_wake`）核对持久化意图。
   - 新增内部标记 `keep_ex = not matched_rw and (pend_ok or (replace_wake is not None and owned))`：当替换包已落盘而最终收据未写成（或当前阻塞已拥有该磁盘包）且重试命中的是持久化意图时，跳过重写 `wake_packet.json`，直接为该磁盘包 `ex` 补交最终 `wake-delivered.json` 收据并清除 `pending`，不再因新时间戳重建包而报 `unrelated wake_packet.json already exists`（conflict）。
   - 保持回执字段、函数签名与错误分类不变；不新增开关；`src/codist/supervisor.py` 维持 **400 / 400 行（净增 0 行）**。
2. **新增回归用例（`tests/test_supervisor_wake.py:929-1114`）**：
   - 在 `ReplaceWakeIdentity` 下新增 `test_replace_wake_receipt_recovered_after_partial_write`：覆盖 `blk1 -> blk2` 替换中第二笔写入（最终收据提交）失败后，在无 `_pending_wake` 且新时间戳 `t1` 重建包的恢复路径上：①错误替换身份 `("D-other", "W-other")` 仍报 `conflict`；②原替换身份 `("D-soft", "W-soft")` 恢复并补交磁盘原包收据、清除 `pending`；③后续 `t2` 正常 tick 幂等识别已投递；④`blk2 -> blk3` 连续两次收据提交失败后磁盘包不被改写、`replace_wake=None` 仍可回收，以及已提交 `owned` 分支在新时间戳 `t5` 下幂等保留磁盘包。
   - 既有测试与断言零删改，原有「第一笔写入失败」用例原样保留。
3. **写集与禁区核对**：
   - 仅修改声明写集内的 2 个文件（`changed == declared`，`undeclared: []`）：`src/codist/supervisor.py`（SHA-256 `dd130c3203c489d0be6cfc9364c0069a3100339dc56494035f642b993a273865`）、`tests/test_supervisor_wake.py`（SHA-256 `190b7752da233da4c97923d1e3aff60008cccfeb3379c848b0792279b1037cc0`）。
   - 禁写路径 `src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/ledger_store.py`、账本、图纸、评审记录、队列与注册确认均未改动；未执行任何 Git 写操作；未启用宿主 Goal 或自循环。

## 二、门禁与先红后绿证据

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-13 | red | `{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next tests.test_supervisor_wake` | 1 | `run/C-13.out` | `ff45c904ee9c1e9873032c46c42d29e03486467681b65db6634792690a3c6b1f` |
| C-14 | green | `{python} -m unittest tests.test_supervisor_wake` | 0 | `run/C-14.out` | `c503a55df5dfd130b0ccf5c43689cfd4477689f0a83ec2ab03aea26d9e25b8db` |
| C-15 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/C-15.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- **先红后绿时序**：`dispatch/DRW-0047/T04/run/C-13.out`（1196 B，退出 1，唯一失败为 `test_replace_wake_receipt_recovered_after_partial_write` 在 `self.assertIsNone(retry_err, ...)` 上报 `BudgetError: unrelated wake_packet.json already exists`）落盘时间严格早于 `src/codist/supervisor.py` 修改时间，且与 `run/workers/0b765a66ab314ddcb03223f3a98d989f/C-13.out` 逐字节一致。
- **绿证与 AC 全量复核**：`C-14`（`tests.test_supervisor_wake` 30/30 通过）、`C-15`（`findings: []`，仅非阻断警告 `W_ARCH_BUDGET_UNCALIBRATED`）；附加复核 `tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_supervisor_handover tests.test_supervisor_preview tests.test_supervisor_converge tests.test_next` 共 95/95 全部通过（退出 0），覆盖 `AC-200` / `AC-201` / `AC-204` / `AC-206` / `AC-207`。
- **受审束与门禁索引**：`dispatch/DRW-0047/T04/task.diff`（20614 B，SHA-256 `8a9ec00d360fe972cdf575459058b35af421b1fc08429158849f9edb8eb796e3`）与 `dispatch/DRW-0047/T04/code-bundle.json`（2494 B，SHA-256 `858d3d3eea7eb16175deab223ae21dd87d089d7a2724e1658641e6302d0e1758`，`arch_check.output` 与 `tests.gates[].output` 均指向任务目录稳定证据路径 `dispatch/DRW-0047/T04/run/C-13..C-15.out`）已通过 `codist.code_bundle.verify_bundle`（含报告 `input` 绑定校验）；`run/workers/0b765a66ab314ddcb03223f3a98d989f/gate-results.json` 已通过 `worker_receipt.gate_receipts`。

## 三、宿主评审桥自评审（第 1 轮）

- **桥请求**：`dispatch/DRW-0047/T04/review-request-1.json`（SHA-256 `7517318479a4f6f22706e6ed476a32a5844cc8072f77c40fe2be2bd1772a3021`）。
- **桥回执**：`dispatch/DRW-0047/T04/review-result-1.json`（`status=completed`、`ok=true`、`exit_code=0`，已核对 `bound_dispatch_id=D-f47dd503bd0646e2a0bc612831f5eb1c`、`bound_run_id=0b765a66ab314ddcb03223f3a98d989f`、`round=1` 与 `request_sha256` 一致）。
- **正式报告**：`reviews/D-f47dd503bd0646e2a0bc612831f5eb1c.json`（17005 B，SHA-256 `b0fd278c7600afacff214b56c381fc4fa72a42dcda2f3fac8e49f0bf84d6e65d`，独立复算与桥回执一致）。
- **报告结论核对**：
  - 独立性：`reviewer.independence_declared=true`（`read_only=declared`、`role=reviewer`、`custom/gpt-6.2-astra≠worker`，可作为放行依据）。
  - 结论：`pass-with-notes`，三透镜判定 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`（覆盖 5 条 REQ 及 22 项 AC）。
  - Findings 统计：`P0=0`、`P1=0`、`P2=0`、`P3=1`（无阻断项）：
    - `F-01`（P3，`BIZ_AC_MISMATCH`，`tests/test_supervisor_wake.py:1113`，`open`）：建议可在 `pending`/`owned` 恢复调用周围监视包写入器以直接断言写包次数为 0；报告明确说明当前生产实现确实跳过该写入，非生产故障。因属非阻断 P3，保留已绑定受审束，直接提交待验收。
