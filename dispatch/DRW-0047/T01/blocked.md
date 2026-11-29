STATUS: blocked

# DRW-0047/T01 施工阻断与争议收据（F-01 走 `argue_pending`，同时已达自评审 3 轮上限）

- **Dispatch ID**: `D-9982b2ee25854494b81afebbd50b8692`
- **Run ID**: `07d15e813fab4850b5094c4331861ff2`
- **Terminal State**: `argue_pending`（已落盘 `run/workers/07d15e813fab4850b5094c4331861ff2/terminal.json`）
- **本班评审链（3/3 轮，全部经宿主评审桥执行）**：
  - Round 1（baseline）：`reviews/D-9982b2ee25854494b81afebbd50b8692.json`（SHA-256 `83711b817f73fcaeafe1100f8621787034a46de814fe34fb747f59e0fbe2678a`，`fail`，2 P1 / 3 P2）
  - Round 2（delta）：`reviews/D-9982b2ee25854494b81afebbd50b8692-r2.json`（SHA-256 `462dc65887460c05be35610535b267e9ac40fa8ed0f4e3820e0051ed6d0711dd`，`fail`，F-03 已 `resolved`）
  - Round 3（delta）：`reviews/D-9982b2ee25854494b81afebbd50b8692-r3.json`（SHA-256 `183b09e345afc3662adc234f5e3eeab5d2d85ee7bb33f935a7bb9c8c311428a2`，`fail`，F-06 已 `resolved`；剩余 2 P1 / 2 P2）

## 一、核心争议项：F-01（P1，`BIZ_AC_MISMATCH`）——申请 `finding.disputed` 裁决

- **卡点对象与规则**：`reviews/D-9982b2ee25854494b81afebbd50b8692-r3.json` 中的 **F-01（P1）** 与 `drawings/DRW-0047.md` `T01/X-03`（字面要求「硬超时/关闭先向 inprocess runner 传取消信号并确认退出……超时后无残留 runner 线程」）及 `must_not`（「不得删除或弱化既有断言」）。
- **为什么不改代码而按 argue 停机（三点反证）**：
  1. **既有 F-02 用例要求 3 秒内返回，删改被本图禁写**：预置测试 `tests/test_review_bridge.py` 中 `F-02_inproc_hard_timeout_and_close`（`stuck_to_runner(argv, cwd)` / `stuck_close_runner(argv, cwd)`）传入无取消接口的双参数 Python 闭包，阻塞在 `Event.wait(10.0)` 且 `release_*.set()` 位于断言之后，明确断言 `t_to.join(timeout=3.0)` / `t_cl.join(timeout=3.0)` 内必须返回且回执为 `(False, "timed_out", "timeout")`。本图 `must_not` 禁止删除或弱化既有断言，CPython 亦无法在不破坏解释器状态的前提下强杀阻塞线程。
  2. **图纸预期断言在派发后冻结，口径不能就地改**：`DRW-0047/T01` 派发后 `expected` 冻结，`amend` 会被 `E_REVISION_DROPS_ACCEPTED` 拒，且 `drawings/**` 属 worker 禁写。
  3. **当前实现已满足两边意图**：对支持取消接口（`cancel` 参数或 `.cancel()` 方法）的协作式 in-process runner，超时/关闭立即发取消信号并确认退出（`runner_exited=True`、无残留线程，已由 `test_timeout_cancels_runner` 覆盖）；对无取消接口或不响应取消的 runner，在有界 join 后按时返回终态、把残留事实如实写进回执（`runner_exited=False`）并启用取消围栏阻断后续通道调用与迟到报告 rename。
- **关于 `finding.disputed` 落账说明（遵守 denylist）**：
  - worker 运行时 denylist（`src/codist/worker.py:117-123` + `src/codist/worker_receipt.py:76-87`）与 `forbidden`（`ledger/**`、`reviews/**`）禁止 worker 进程直接向 `ledger/current.jsonl` 追加 `finding.disputed` 或写 `reviews/**/argue/*.md`（会触发 `BLOCK_WORKER_DENYLIST`）。
  - 因此本会话严格遵守禁写边界，不触碰账本与 `reviews/**`，而是按合同发布 `terminal.json`（`terminal_state = "argue_pending"`）并附上完整反证，由督导/操作员侧落 `finding.disputed` / `finding.adjudicated`：
    ```
    py -X utf8 -m codist.review argue --root . --review-id D-9982b2ee25854494b81afebbd50b8692-r3 --fid F-01 --reason "既有 F-02 用例（tests/test_review_bridge.py:2867-2919，无取消接口的 runner 阻塞 10s）要求 3 秒内返回，删改它被本图 must_not 禁写；图纸 expected 在派发后冻结（amend 被 E_REVISION_DROPS_ACCEPTED 拒）且 drawings/** 禁写；实现已满足两边意图：可取消 runner 取消并确认退出（runner_exited=True），不可取消 runner 有界返回并如实记录 runner_exited=False 与启用取消围栏。证据：dispatch/DRW-0047/T01/blocked.md"
    ```

## 二、本班已修完与剩余发现状态（基于 `D-9982b2ee25854494b81afebbd50b8692-r3.json`）

| 编号 | 级别 | R3 状态 | 处置与说明 |
|---|---|---|---|
| **F-01** | P1 | `open`（争议） | 如上申请 argue 裁决（实现未改，符合本班指引第 1–2 条）。 |
| **F-03** | P2 | **`resolved`** | `src/codist/review_channel.py` 新增 `_hash_regular_file` 按 64 KiB 分块流式哈希 `code-bundle.json`，取消 1 MiB 截断；新增 >1 MiB bundle 正例回归。 |
| **F-06** | P3 | **`resolved`** | `tests/test_review_bridge.py` 将 `bridge_report_allowed` 负断言移入每个畸形报告子例并绑定当次 `(did, rid, host)`，大 bundle 正例补正断言。 |
| **F-02** | P1 | `open` | 本班已将 `_probe_config_sha` 对齐到 `review_lenses.pins` + `answer_object` + 落盘 `lens-answer.json` 收据 + `input.run_report` + `round > 1` 必填 `prior` + `reviewer.channel`/`lenses.channel`/`probe.actual_group` 一致性（均新增负例回归）。R3 评审进一步要求桥校验完整 `review_report.verify_run_evidence`（含当轮 `review-runs/<did>/<rd>/code-bundle.json`、`sources/<sha>` 与前轮 `candidate.json`），该要求与既有 3 处桩 runner 用例（见 F-05）及行数预算（1410/1415）强耦合，需督导结合 F-05 明确口径。 |
| **F-04** | P2 | `open` | 本班已统一 `_snapshot_code_dir` 默认、普通函数包装及 `Mock(wraps=orig_run)` 全部走单条 `Popen + proc.kill` 流式限额路径并补静默挂起生产者回归；R3 指出仅剩 `Mock(side_effect=orig_run)`（因保留了 `NonCallableMock` 分支以兼容既有 6 处 `patch.object(subprocess, "run", ...)` 单元测试）。 |
| **F-05** | P2 | `open` | 新增归档用例中的 2 处私有 `_snapshot_code_dir` 调用已全部改为公共 `HostReview.poll_once()`；剩余 3 处旧测试（`1669`/`1880`/`2125`）把原两字段桩报告改为 `_valid_stub_report`，属 X-02 强制校验 rubric 后的最小夹具适配（零删减/零弱化既有断言），需督导确认夹具迁移口径。 |

## 三、门禁、先红后绿与规模核对（全部以最新代码实跑）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | `run/workers/07d15e813fab4850b5094c4331861ff2/01-C-01.out`（沿用 `dispatch/DRW-0047/T01/run/C-01.out`） | `bf7c00e0c976abbec270c24c22d56275616f0a86c2129e6dc45f347d786d8e27` |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/07d15e813fab4850b5094c4331861ff2/02-C-02.out` | `fef51a204d88b9f5bb6c0b477a2b7d2b6f8bbce88a906259f8cf94e0a25e9313` |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/07d15e813fab4850b5094c4331861ff2/03-C-03.out` | `39074f16d10d414f2790f04e7edce16488ce24d895e53bbab1e8034225bd7f3d` |
| C-04 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/07d15e813fab4850b5094c4331861ff2/04-C-04.out` | `cfeb199a749ab112cedb419f45eeea40624ca496bb978aaf4d6043e6d69df6fc` |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/workers/07d15e813fab4850b5094c4331861ff2/05-C-05.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- **只读回归跑道**：`tests.test_review_channel` + `tests.test_m6_review` 零改动 107/107 全绿（`run/workers/07d15e813fab4850b5094c4331861ff2/06-regressions.out`，SHA-256 `696a3b761aca133f1a4d7d6d56172fb747a4002d11cce49feecaaa4d984224fd`）。
- **规模与架构门**：`src/codist/review_channel.py` **1410 / 1415 行**（较 DRW-0047 前 1411 行净减 1 行）；`codist.arch check` `findings: []`；`worker_receipt.gate_receipts` 5/5 校验通过。
- **差异与受审束**：`dispatch/DRW-0047/T01/task.diff`（SHA-256 `c86cc6e03d69724b215041bb5384e020661af882ba0b8dbdb855681980ce46ce`，116784 B）与 `dispatch/DRW-0047/T01/code-bundle.json`（SHA-256 `ed8d876ca83603764e9e56fd1cf66d06eb99bf2cf74375ca71dd16445efa443e`，2921 B）均已通过 `code_bundle.verify_bundle` 并与 Round 3 报告精确绑定。
- **写集与纪律**：仅改动 `src/codist/review_channel.py`、`tests/test_review_bridge.py` 及本任务/本轮运行目录产物；未触碰任何禁写/denylist 路径；未执行 Git 写操作；未创建 `report.md`；未启用宿主 Goal / 自循环。

## 四、建议下一步（可执行）

1. **裁决 F-01（`finding.disputed` → `finding.adjudicated`）**：按上文三点反证确认 X-03 按意图验收（协作式 runner 确认退出，非协作既有 2 参数 runner 有界返回并如实报告 `runner_exited=False` + 取消围栏）。
2. **明确 F-02（及联动 F-05）边界**：
   - 若接受桥侧当前契约（`review_schema.validate_report` + `review_lenses.pins` + `answer_object` + 落盘 `lens-answer.json` + `input.run_report` + `round>1` `prior` + 通道/允许组一致性，完整 `verify_run_evidence` 仍归 `review_report`/`submit` 消费者负责），可对 F-02 一并裁决或按既定口径放行；
   - 若要求桥直接复用 `review_report.verify_run_evidence` 并让正例产出完整运行目录，则同时授权迁移 3 处既有桩测试（或把 3 处改为真实离线 runner）并确认 1415 行预算。
3. **F-04 / F-05（P2）**：如裁决放行，可按 P2 债登记，或在下轮小修中把 `Mock(side_effect=orig_run)` 也排除出 mock 兼容分支（同时不破坏既有 `fake_git` 测试）。
