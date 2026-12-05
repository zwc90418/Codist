STATUS: blocked

DRW-0046/T01 · D-d141bc363d054de3bdb780e2034526fe · Run c5c56884d1fb44d29ab19fd0de34cd9c

开工前在零源码改动基线上核验既有回归跑道时，发现由前序任务 `DRW-0045` 留在工作区的 `HostReview` 强制门禁改动（`src/codist/worker.py` 与 `src/codist/review_channel.py`）导致本任务注册门禁 **C-03**（`tests.test_p2_debt_gate`）、**C-04**（`tests.test_supervisor_wake`，含 `AC-200/c1`）与 **C-05** 在未改动任何 `DRW-0046/T01` 写集文件前即全部失败。相关代码与只读测试跑道均在 `DRW-0046/T01` 写集之外，按规矩未保留任何源码/测试改动、未写 `report.md`、未执行 Git 写操作，发布 `terminal.json (propose_pending)` 并提出 `propose(repair)` 等待督导处置。

## 阻塞点（基线回归跑道被写集外改动打红）

1. **根因位置（工作区既有改动，属于 `DRW-0045`，不在 `DRW-0046/T01` 写集内）**：
   - `src/codist/worker.py:328`：`execute_prepared` 对每次派工无条件创建 `bridge := review_channel.HostReview.for_run(run, now=now)` 并传入 `_execute(..., bridge)`；
   - `src/codist/worker.py:353` 与 `src/codist/worker.py:264`：`_release_evidence` → `_round_report` 传入 `bridge=bridge` 并调用 `review_channel.bridge_report_allowed(..., bridge=bridge)`；
   - `src/codist/review_channel.py:1076-1080`：只要传入的 `bridge` 是 `HostReview` 实例（`host_obj is not None`），`bridge_report_allowed` 即无条件强制要求存在由宿主桥确认过的 `review-result-<N>.json` 与 `state["confirmed"]`，否则一律返回 `False`，使 `_round_report` 返回 `None`、`_release_evidence` 输出 `no @2 report binds this dispatch and task`。
2. **对 `DRW-0046/T01` 注册门禁与只读交付物的直接影响（均在零改动基线实测复现）**：
   - **C-04**（`py -m unittest tests.test_supervisor_wake`，要求 `expect_exit: 0`，交付物 `D-11` 明令 `tests/test_supervisor_wake.py` **只读复用，零改动**）：
     - 实测：`Ran 28 tests`，**`FAILED (failures=21, errors=1)`**；
     - 其中 `AC-200/c1`（`DirectDispatch.test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor`）及全部 `DirectDispatch` 写 `@2` 报告用例均因测试夹具在假 `channel_adapter.execute` 内直接落盘 `reviews/<did>.json`（未走 `HostReview` 桥接请求/回执）而收到 `trigger='E_SUPERVISOR_WAKE_INVALID'`、`reason='no @2 report binds this dispatch and task'`。
   - **C-03 / C-05**（含 `tests.test_p2_debt_gate`，要求 `expect_exit: 0`，交付物 `D-06` 仅授权修改大小写别名一组用例）：
     - 实测：`py -m unittest tests.test_p2_debt_gate` 零改动基线即 **`Ran 8 tests, FAILED (failures=5)`**；
     - `P2Debt` 下全部 5 个既有用例（继承 `tests.test_supervisor_wake.Fixture` 并在假 `execute` 中直调 `review.main(["run", ...])`）均以相同错误 `E_SUPERVISOR_WAKE_INVALID` / `no @2 report binds this dispatch and task` 失败。
   - 对照：`py -m unittest tests.test_ledger_query tests.test_m6_review tests.test_p2_debt_concurrency` 零改动基线 **`Ran 76 tests, OK`**。
3. **为何本任务无法在写集内自解**：
   - `DRW-0046/T01` 写集仅限 `src/codist/review.py`、`src/codist/review_debt.py`、`src/codist/review_lenses.py` 及 `tests/test_review_debt_dispute_atomic.py`、`tests/test_p2_debt_single_read.py`、`tests/test_p2_debt_gate.py`、`tests/test_review_lenses.py`；
   - `done_when.fail` 明令「改了本任务写集之外的文件」即失败，`D-11` 明令 `tests/test_supervisor_wake.py` 一行不改；
   - 因此在不越权修改 `tests/test_supervisor_wake.py` 或 `src/codist/worker.py` / `src/codist/review_channel.py` 的前提下，**C-04（及 C-03 / C-05）客观上不可能转绿**。

## 已核实的基线状态（本会话净改动为零）

- `git diff --stat -- tests/ src/codist/review.py src/codist/review_debt.py src/codist/review_lenses.py` 输出为空（所有 `src/` 与 `tests/` 文件均与派工前一致，未触碰任何禁写路径，未写 `report.md`，未执行任何 Git 写操作）。
- 另经核对，`DRW-0046/T01` 目标的 8 条 P2（`F-05`、`F-06`、`F-32-01`、`F-32-02`、`F-32-03`、`D-c8f3d106 F-01`、`D-5c37a92c F-01/F-02`）本身已确认口径清晰、与既有断言无冲突（`F-32-01` 取永久修复 `closed` 优先且剥离 `waiver` 与 `P2-0004` 一致），一旦上游基线回归恢复绿灯即可直接推进完成。

## 申请

`propose(repair)`：请督导先修复 `DRW-0045` 引入的 `HostReview` 桥接与既有离线测试夹具（`tests/test_supervisor_wake.py`、`tests/test_p2_debt_gate.py`）的不兼容问题，再重派 `DRW-0046/T01`：
- **方案 A（推荐：另开修复任务更新离线测试夹具适配 `HostReview`）**：保持 `REQ-182/AC-208` 对运行期 `HostReview` 的强制门禁不放宽，把 `tests/test_supervisor_wake.py`（`Fixture` / `DirectDispatch`）与 `tests/test_p2_debt_gate.py`（`P2Debt`）的假 worker 夹具升级为经 `HostReview`（`review-request-<N>.json` → `review-result-<N>.json`）产出 `@2` 报告，使 `tests.test_supervisor_wake` 与 `tests.test_p2_debt_gate` 在基线上全绿后再重派 `DRW-0046/T01`。
- **方案 B（仅在确需兼容旧式无桥直写时）**：若督导判定 `DRW-0045` 的 `worker.py` / `review_channel.py` 对未开启桥接的夹具应有显式兼容策略，先通过独立修复图修改 `worker.py` / `review_channel.py` 并验证 `tests.test_supervisor_wake` + `tests.test_p2_debt_gate` + `tests.test_review_bridge` 全绿，再重派 `DRW-0046/T01`。
