# DRW-0047/T01 施工报告（收口轮：F-02 与 R1 F-03 已核销，F-01 待督导裁决）

- **Dispatch ID**: `D-7affa6f3df354a07bd91af4c2b3df562`
- **Run ID**: `a4000066da624f7faea590689ed74cfc`
- **目标任务**: `DRW-0047/T01`（`fix-only`，`REQ-182` / `AC-208`）
- **终态意图**: `ready_to_accept`（按本班指引 §二，允许在 `F-01` 待裁决状态下照常写报告并发布 `ready_to_accept`）

## 一、核心改动与规模

1. **修完 R3 F-02（P1，`ARCH_DUPLICATE_TRUTH` / R15）**：
   - `src/codist/review_channel.py`（`_probe_config_sha`）：`code` 评审在发布 `completed` 之前，通过 `review_report.validate_document` 与 `review_report.verify_run_evidence` 校验当轮报告指向的完整运行证据——当轮 `review-runs/<did>/<rd>/code-bundle.json`、`snapshot_diff` 完整材料映射、`sources/<sha>` 源文件副本、受限读取的 `lens-answer.json`、当轮 `candidate.json` 与正式报告字节一致，以及 `round > 1` 前轮 `candidate.json` 链；`root is None` 时 fail-closed。
   - `tests/test_review_bridge.py`：升级 `_valid_stub_report` 落盘完整消费者可通过的运行目录产物，先红后绿新增 7 条 F-02 负例（缺当轮 `code-bundle.json`、缺 `sources/<sha>`、篡改 `sources/<sha>`、缺 `materials` 文件条目、缺 `candidate.json`、未知 finding code、第 2 轮缺前轮 `candidate.json`）及 2 轮正例与直接 `review_report.check_document(...) == []` 断言。
2. **修完本班 R1 新发 F-03（P1，`BIZ_WIRING_STRICT_PARSE_MISSING`）**：
   - `src/codist/review_channel.py`：`_probe_config_sha` 新增 `prior_sha: str = ""` 参数，由 `HostReview._process_request`（第 1399 行）传入执行前从宿主 `confirmed` 取得的 `prior_sha`，要求 delta 轮报告的 `input.prior.report_sha256 == prior_sha`。
   - `tests/test_review_bridge.py`：新增 `round2_prior_sha_mismatch` 负例——构造内部完全一致（单独过 `review_report.check_document`）但替换了第 1 轮摘要的第 2 轮报告，断言宿主拒绝为 `failed/malformed_report` 且 `bridge_report_allowed == False`。
3. **行数与写集约束**：
   - `src/codist/review_channel.py`：**1410 / 1415 行**（较本班起始 1410 行净增 **0** 行，较 DRW-0047 前基线 1411 行净减 1 行）。
   - 仅改动本任务写集内 2 个文件：`src/codist/review_channel.py`（SHA-256 `24af12588e123cd6043d65d609249925c54b319ebea6821ce34fdac3c57d0627`）与 `tests/test_review_bridge.py`（SHA-256 `27fca4f16d2e4e14adae6e53d14844ef86bf315d0a5bef4e2b690e815b22fdb4`）。
   - 只读回归跑道 `tests/test_review_channel.py` 与 `tests/test_m6_review.py` 零改动；未触碰任何禁写/denylist 路径；未执行 Git 写操作。

## 二、门禁与先红后绿证据

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | `run/C-01.out` | `ba4d5853458e8be9be40481c6a5b6bd93ed76016f04734077b9ccabf50089731` |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/a4000066da624f7faea590689ed74cfc/02-C-02.out` | `bad96e02a3533a1f263d5a9505d9368a457322679d9b1cdb8f98869fc77505ea` |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/a4000066da624f7faea590689ed74cfc/03-C-03.out` | `5169cb0138dbf2a7c31db95f8ef23fe972c71605a0eab2b7a55f83687682bc74` |
| C-04 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/workers/a4000066da624f7faea590689ed74cfc/04-C-04.out` | `cd6ec72b8325b097b8739d25ed54f18ed26af124ef950c1e8ec74bde8242e01d` |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/workers/a4000066da624f7faea590689ed74cfc/05-C-05.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- **红证副本与时序**：`dispatch/DRW-0047/T01/run/C-01.out` 与 `run/workers/a4000066da624f7faea590689ed74cfc/01-C-01.out` 字节完全一致（9718 B，SHA-256 `ba4d5853458e8be9be40481c6a5b6bd93ed76016f04734077b9ccabf50089731`，记录改实现前 7 条新增 F-02 用例失败），且落盘时间严格早于 `src/codist/review_channel.py` 改动时间。
- **只读回归跑道**：`py -X utf8 -m unittest tests.test_review_channel tests.test_m6_review` 零改动 **107/107 通过**（`run/workers/a4000066da624f7faea590689ed74cfc/06-regressions.out`，SHA-256 `a47b1a8d2ee148c52f316ed3ab7f1fb600d04b53d10e991bf903eef5c79341c0`）。
- **架构检查**：`codist.arch check arch/ARCH-0001.md --root . --json` 退出 0，`findings: []`（无 `E_ARCH_RATCHET*`、无 `E_ARCH_LAYER_IMPORT`）。
- **差异与受审束**：`dispatch/DRW-0047/T01/task.diff`（129428 B，SHA-256 `a8c3010384d31d5bdc731222e84eae44db3145cd4f3fe22c8c6ed24c7b2773b8`）与 `dispatch/DRW-0047/T01/code-bundle.json`（2641 B，SHA-256 `caf2470456e29b2bd06c46a52b7746f57e13fac9eb1b58dd65220e718c052273`）均已通过 `code_bundle.verify_bundle`。

## 三、宿主评审桥自评审链（2/3 轮，均由宿主执行）

- **Round 1（baseline）**：`reviews/D-7affa6f3df354a07bd91af4c2b3df562.json`（SHA-256 `f8c766d971ee7bcefcfb2bc7f3dada503ce28f134e307678115ac47a42f41258`，`fail`）——确认原 R3 `F-02` 已闭环（`arch` 透镜确认桥已复用 `review_report.validate_document` 与 `verify_run_evidence`）；新发现 1 条可修 P1（`F-03`）、保留待裁决 `F-01`（P1）及 3 条 P2（`F-04`/`F-05`/`F-06`）。
- **Round 2（delta）**：`reviews/D-7affa6f3df354a07bd91af4c2b3df562-r2.json`（SHA-256 `0481658d6525768e68ad56dce7c389b184a2467b86971067d7f695f33b0e3ad3`，`fail`）——**`F-03`（P1）已 `resolved`**；剩余 0 P0 / 1 P1（仅待裁决 `F-01`）/ 3 P2（`F-04`/`F-05`/`F-06`）。

| 编号 | 级别 | R2 状态 | 处置说明 |
|---|---|---|---|
| **F-03** | P1 | **`resolved`** | 已将宿主确认 `prior_sha` 传入 `_probe_config_sha` 并校验 `input.prior.report_sha256 == prior_sha`；新增 `round2_prior_sha_mismatch` 负例核销。 |
| **F-01** | P1 | `open`（**待督导裁决**） | 按本班指引 §二保持实现不变，由督导验收时裁决（三点反证见下节）。 |
| **F-04** | P2 | `open`（按债务顺延） | `Mock(side_effect=orig_run)` 包装分支；按本班指引 §三留作验收后债务处理。 |
| **F-05** | P2 | `open`（既有授权夹具适配） | 三处既有桩用例（`tests/test_review_bridge.py`）使用 `_valid_stub_report`，零删减/弱化断言；按本班指引 §三保持现状，由督导登记例外。 |
| **F-06** | P2 | `open`（按债务顺延） | `review_report.verify_run_evidence` 内部读取字节/时限预算位于写集外的 `src/codist/review_report.py`，登记为验收后债务。 |

## 四、F-01（P1，`BIZ_AC_MISMATCH`）待督导裁决说明（三点反证）

- **对象与冲突**：`reviews/D-7affa6f3df354a07bd91af4c2b3df562-r2.json` 中的 `F-01`（`src/codist/review_channel.py:1284`）与 `drawings/DRW-0047.md` `T01/X-03` 字面要求及 `must_not`（「不得删除或弱化既有断言」）。
- **三点反证**：
  1. **既有冻结用例与字面 X-03 不可兼得，删改被 `must_not` 禁写**：预置测试 `tests/test_review_bridge.py` 中 `F-02_inproc_hard_timeout_and_close` 传入无取消接口的双参数 Python 闭包，阻塞在 `Event.wait(10.0)` 且释放事件在断言之后，明确断言 `t_to.join(timeout=3.0)` / `t_cl.join(timeout=3.0)` 内必须返回且回执为 `(False, "timed_out", "timeout")`。CPython 无法安全强杀阻塞线程，本图 `must_not` 亦禁止删除或弱化既有断言。
  2. **图纸 `expected` 在派发后冻结，worker 无权改图**：`DRW-0047/T01` 派发后 `expected` 冻结，`amend` 会被 `E_REVISION_DROPS_ACCEPTED` 拒，且 `drawings/**` 属 worker 禁写。
  3. **当前实现已同时兑现两边安全意图**：对可取消的协作式 in-process runner（`cancel` 参数或 `.cancel()` 方法），硬超时与 `close()` 立即发取消信号并确认线程退出（`runner_exited=True`、无残留线程，`test_timeout_cancels_runner` 覆盖）；对无取消接口或不响应取消的 runner，有界 join 后按时返回终态、如实记录 `runner_exited=False`，并启用取消围栏阻断后续通道调用与迟到报告发布。
- **证据路径**：
  - 前任阻断与完整反证：`dispatch/DRW-0047/T01/blocked.md`
  - 既有冻结用例与协作/非协作测试：`tests/test_review_bridge.py`（`F-02_inproc_hard_timeout_and_close`、`test_timeout_cancels_runner`）
  - 本班最终评审报告：`reviews/D-7affa6f3df354a07bd91af4c2b3df562-r2.json`
  - 本班门禁与收据：`run/workers/a4000066da624f7faea590689ed74cfc/gate-results.json`
