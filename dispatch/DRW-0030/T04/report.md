STATUS: done

# DRW-0030/T04 施工报告（Dispatch `D-96e8c1ea69414a8e84744f72371eaa9c` / Run `6232db49a42344539bb8a6c688dd09aa`）

## 1. 结论摘要

- **本轮收尾状态**：带时区 `--at` 的代码评审已通过并满足全部放行依据（**`pass-with-notes`**，**P0=0、P1=0**，`at="2026-11-28T14:29:31+08:00"`，`independence_declared=true`，`check_release_basis=[]`，`codist.review check --blast` 返回 `records=ok`；仅余 3 条非阻断 P2 备注 `F-02`、`F-03`、`F-09` 交督导裁决；不自行宣布验收）。
- **跨派发 `--prior-review` 约束与本轮两轮收敛说明**：
  1. 开工核对上一轮产品/测试/diff 文件哈希与 `reviews/D-5810b3a8f50341cfb98854e3c1fae024-r3.json` 逐项一致；但按 `codist.review` 契约，`--prior-review` 强制要求同派发（`review_lenses.py:227`）且 `round+1 <= max_self_review_rounds(3)`（`review.py:972`），无法跨派发引用 `D-5810b3a8f50341cfb98854e3c1fae024-r3.json`（`round=3`），因此本派发第 1 轮在未改动代码状态下按 `baseline` 执行带时区 `--at 2026-11-28T14:18:07+08:00` 评审。
  2. Round 1（`baseline`，`reviews/D-96e8c1ea69414a8e84744f72371eaa9c.json`）：返回 `fail`，检出 1 条真实 P1 `F-01`（`src/codist/supervisor_adhoc.py:367` 在 `open_drw is None` 且 `closed` 为空时，即使 `resume_expected_drawing` 已固定队首，无关 `arch.registered`/`milestones.confirmed` 仍会被 `_has_progress` 判为推进并提前核销 `resume_pending`）及 3 条 P2（`F-02`、`F-03`、`F-09`）。
  3. 为满足放行门（`check_release_basis` 拒绝 `conclusion="fail"`），仅对 `F-01` 作最小单处修复（`src/codist/supervisor_adhoc.py:367` 增加 `exp_drw is None and`，行数维持 `399` 行零增；`src/codist/supervisor.py` 零改动维持 `397` 行），在 `tests/test_supervisor_adhoc.py` 追加 `F-01` 单元与端到端 `resume_once` 回归断言，复跑 `C-02`–`C-09` 与 `codist.arch check` 全部退出 `0`（原样保留 `C-01` 红证），更新 `task.diff` 与 `code-bundle.json`。
  4. Round 2（`delta`，`reviews/D-96e8c1ea69414a8e84744f72371eaa9c-r2.json`，`--at 2026-11-28T14:29:31+08:00`）：**`pass-with-notes`**（`F-01` P1 核销为 `resolved`，**P0=0、P1=0**，`biz.coverage` 全 `verified`，`check_release_basis=[]`，`codist.review check --blast` 返回 `records=ok`）。
- **模块行数与门禁实测**：
  - `src/codist/supervisor_adhoc.py`：**`399` 行**（`service` 层，上限 `<= 400`）
  - `src/codist/supervisor.py`：**`397` 行**（`cli` 层，上限 `<= 400`，本派发未改动）
  - `tests/test_supervisor_adhoc.py`：**`2321` 行**
  - 9 道注册门（`C-01` 红证原样保真、`C-02`–`C-09` 退出 `0`）与 `codist.arch check`（`findings=[]`，退出 `0`）全部通过。

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，文件名与回执哈希一一对应）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_write_drain_exec_and_confirmed_resume_once | 1 | run/01-C-01.out | 62967116f2adf8628d5c0c01644fe88cf2828e98ed5d98d02995c175cda814e1 |

> 红证说明：`dispatch/DRW-0030/T04/run/01-C-01.out`（`901` 字节，mtime 早于全部实现改动）原样镜像至 `run/workers/6232db49a42344539bb8a6c688dd09aa/01-C-01.out`，字节哈希完全一致。

### 2.2 全部九道注册门与架构检查汇总（`run/workers/6232db49a42344539bb8a6c688dd09aa/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_write_drain_exec_and_confirmed_resume_once | 1 | run/01-C-01.out | 62967116f2adf8628d5c0c01644fe88cf2828e98ed5d98d02995c175cda814e1 |
| C-02 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_write_drain_exec_and_confirmed_resume_once | 0 | run/02-C-02.out | db11ec65a6ffaa4fbdd05368969c9b891a37ed4de3edd9fa9b6ff140fe043254 |
| C-03 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_drained_without_write_authority_rejected | 0 | run/03-C-03.out | bb0b998e13dbae707a0ccc609f8bf5ef8304daa489512780f53bfa769a7182c2 |
| C-04 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events | 0 | run/04-C-04.out | 0581cd6aa3426f7ffb135cc559107df661e46a01c3204f9893b16aed8f964a94 |
| C-05 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_readonly_concurrent | 0 | run/05-C-05.out | 12836e72330ff86e340b997e3ca60b3af12167418ced0993e13d8355f95d9fd1 |
| C-06 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 0 | run/06-C-06.out | e78d09424d289ba85eec51941a59a564ed9f61a80ebb9249f98682c727aca363 |
| C-07 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected | 0 | run/07-C-07.out | 90ec639917e5a1a94dbbc3b78c52cde42e86b3dd2b9b503f5c605d02602cb037 |
| C-08 | green | {python} -m unittest tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat | 0 | run/08-C-08.out | 9755bf5737e584f6c8602ae93bfdf9eea421e5b040df9e5d6c906b2c97590764 |
| C-09 | green | {python} -m unittest tests.test_supervisor_handover.Handover.test_cold_takeover_requires_auth_then_succeeds | 0 | run/09-C-09.out | ae50390ebd85f2fe4514ef3a80021fbfd4a916897de720c936f8c17e27f4fdf6 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/6232db49a42344539bb8a6c688dd09aa/10-arch-check.out` | 76c233057f7a34c7a4c8ac2324d7a0ce471184c5fd958f8aa8da2a547e03cf3a |

---

## 3. 本派发修复落点汇总

| 发现编号 | 落地文件与位置 | 落实内容 | 回归点（`tests/test_supervisor_adhoc.py`） |
|---|---|---|---|
| `F-01`（P1） | `src/codist/supervisor_adhoc.py:367` | `_has_progress` 在 `open_drw is None` 分支的设计期事件判定（`arch.registered`/`milestones.confirmed`）补充 `exp_drw is None and` 守卫，确保队首已固定时无关设计事件不会在 `closed` 为空场景下抢先消费唯一一次恢复；无队首的设计期恢复仍正常识别。 | `C-02`（`tests/test_supervisor_adhoc.py:2289-2314`）：单元断言固定队首下 `arch.registered`/`milestones.confirmed` 返回 `False`、无队首正例返回 `True`；端到端构造空 `closed` + 固定队首 `DRW-0001@rev1` + 追加 `arch.registered`，断言 `_already_advanced=False`、`run_queue` 执行 1 次激活 `DRW-0001`、`resumed=True` 且清零 `resume_pending`。 |

---

## 4. 受审束与两轮带时区代码评审记录

- **最终受审束（Round 2，字节绑定完好）**：
  - `dispatch/DRW-0030/T04/task.diff`：`309,182` 字节，SHA-256 `721010cd79d4fa0c21614eb6eeec9751f93e335936af4a33773e3deb7a9749f9`
  - `dispatch/DRW-0030/T04/code-bundle.json`：`3,393` 字节，SHA-256 `9103c45c511091d6a8a83948488931c1469030255714644b150577948db9163e`（`changed = declared = ["src/codist/supervisor.py", "src/codist/supervisor_adhoc.py", "tests/test_supervisor_adhoc.py"]`，`undeclared = []`）
- **两轮评审轨迹（均带 `+08:00` 时区 `--at`，并经 `codist.review check --blast` 校验 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-28T14:18:07+08:00"`）：`reviews/D-96e8c1ea69414a8e84744f72371eaa9c.json`（SHA-256 `f55a90b7f05c580ccbec495b81b38aba9794ff0d689dd21ee1c24a51a46fa816`）— `fail`（1 P1 `F-01` + 3 P2 `F-02`/`F-03`/`F-09`），日志 `12-review-run-1.out` / `13-review-check-1.out`。
  - Round 2（`delta`，`at="2026-11-28T14:29:31+08:00"`）：`reviews/D-96e8c1ea69414a8e84744f72371eaa9c-r2.json`（SHA-256 `4fb8c3891573adf1753f6a376211f2eaee8e0dfcbf74d6a7a9901d04a854e543`）— **`pass-with-notes`**（`F-01` P1 核销为 `resolved`；**P0=0、P1=0**，仅余 3 条非阻断 P2 `F-02`/`F-03`/`F-09`；`check_release_basis=[]`），日志 `14-review-run-2.out` / `15-review-check-2.out`。

---

## 5. 遗留非阻断 P2 备注（交督导裁决，不自行挂债）

- **`F-02`（P2 / `src/codist/supervisor_adhoc.py:397`）**：`guard_tick` 的 `frozen` 分支在 `drained`/`awaiting_confirm` 状态下记录日志后直接返回 `adhoc_frozen`，未顺带检查 `wake_packet.json` 并调用 `request_stop()`。
- **`F-03`（P2 / `src/codist/supervisor_adhoc.py:125` / R21）**：行级审计仅在派发前基线读取阶段按剩余预算限读（`_read_before_lines`），终审 `_check_modified_lines` 对修改后文件仍走整文件 `read_bytes()`。
- **`F-09`（P2 / `src/codist/supervisor_adhoc.py:93` / R7）**：工作区非权威投影 `run/supervisor/adhoc_state.json` 若存在多硬链接（`st_nlink > 1`），`_write_state_atomic` 在第 92 行已成功提交仓外权威镜像后，第 93 行仅抑制 `OSError` 而未隔离投影拒写抛出的 `AdhocError`，导致 `confirm()` 虽已提交却向调用方报错。

以上三项均为 P2，已满足本轮 P0/P1 清零与带时区放行依据标准，交由督导裁决是否记 P2 债或后续排修。

---

## 6. 纪律核对

- 仅修改声明集合内文件（`src/codist/supervisor_adhoc.py` 单行守卫 + `tests/test_supervisor_adhoc.py` 回归测试，`src/codist/supervisor.py` 未改动）及本任务运行证据（`dispatch/DRW-0030/T04/*`、`run/workers/6232db49a42344539bb8a6c688dd09aa/*`）；`reviews/D-96e8c1ea69414a8e84744f72371eaa9c*.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集文件（`supervisor_queue.py`、`supervisor_wake.py`、`supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**` 等均未改动）。
- 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收。
