STATUS: ready-for-review

# DRW-0029/T04 施工报告（Dispatch `D-136de55612c44271a51b1da9a13702f9` / Run `fb5fc272d47c4165bcf854203d1a1006`）

## 1. 结论摘要

- **本轮收尾状态**：本派发完成第 1–3 轮独立代码评审，最终报告 `reviews/D-136de55612c44271a51b1da9a13702f9-r3.json` 结论为 **`pass-with-notes`**（三透镜 `arch`/`biz`/`break` 全部 `accepted`、`codist.review check` 返回 `records=ok`；**0 P0、0 P1**、2 条非阻断 P2 提示 `F-10`/`F-11` 供督导登记或下游 T05 跟进）。待督导按账本与证据复核验收（本会话不宣布验收）。
- **核心交付实现**（`REQ-179`、`AC-205/c1, c2, c5`、`W-06`、`EP-06`）：
  - **新建纯域模块 `src/codist/supervisor_converge.py`（`domain` 层，`400 / 400` 行，零 IO / 零系统墙钟 / 零 `service`/`io`/`cli` 导入）**：
    1. **轮键 `dispatch_id` 与 `run_id` 映射去重（`AC-205/c5`）**：从 `dispatch.requested` / `dispatch.started` 建立 `run_id -> dispatch_id` 映射，以 `dispatch_id` 为唯一轮键去重（同一 `dispatch_id` 下 `review.received` 阻断结论与终态信封 `max_rounds_reached` 等合并计 `1`，不同 `dispatch_id` 累加至 `2` 触发熔断；拒绝无映射或跨键冲突的裸 `run_id` 信封）。
    2. **同任务累计 `K` 未收敛阶梯与 `W-06` 拒绝原样重派（`AC-205/c1`）**：严格按同任务累计未收敛计数（含中间未 `accepted` 收敛不归零，区别于连续失败），支持 `REQ-39` 预算表默认 `K=2` 及经 `PRD_AUTHORIZATION` 授权的 `operator.override` 覆盖；达 `K` 后拒绝无改动原样重派（`E_SUPERVISOR_WAKE_INVALID` / `business_reject`）并产出 `codist/supervisor-wake@1` 唤醒包载荷；消费 `supervisor_judge#SupervisorJudge` 动作申请契约并在熔断态拒绝无干预或越界作用域。
    3. **`amend` 动作闭集与介入归零（`AC-205/c2`, `c5`）**：固化 9 项动作闭集（`amend_repair`、`repair_drawing`、`amend_drawing`、`adjust_milestone`、`adjust_arch`、`record_debt`、`defer_task`、`switch_group`、`escalate_human`）；仅 `task.accepted` 或实质介入（`task.repairing` / `drawing.validated` 升版 / `repair_drawing` 压栈闭环 / 真实换组派工）将计数归 `0`。
    4. **独立 `repair` 图压栈/弹回与 `deferred + resume_after` 路径（`AC-205/c2`）**：复用 `supervisor_queue` 校验并规划独立 repair 图压栈激活事件（校验主图与目标活动任务匹配，避免误清兄弟任务）；复用 `deferred_resume` 与 `flow_model.validate_skip_payload` 规划 `task.skipped(kind='deferred', resume_after=...)`、在指定恢复窗口产出恢复提示并在 `stage='close'` 触发清债提示及 `task.resumed` 计划。
  - **新建离线测试 `tests/test_supervisor_converge.py`（`899` 行）**：交付 `Ladder` 三个注册门用例（`AC-205/c1`, `c2`, `c5` + `W-06` 负例）及 `EdgeCases` 回归集（覆盖 Round 1 `F-01`–`F-08`、Round 2 `F-02`/`F-09`/`F-10` 及与真实 `ledger_view.build_tier` 的活动任务选择一致性对照）。
- **行数与模块约束核对**：
  - `src/codist/supervisor_converge.py`（`domain` 层）：**`400` 行**（上限 `<= 400`，`codist.arch check` 0 findings）
  - `tests/test_supervisor_converge.py`：**`899` 行**

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，文件名与回执哈希一一对应）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_converge.Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend | 1 | run/01-C-01.out | fc19e917cb014993c72d514b9062913651108e717ee388c8c7da5c8d995ae238 |

> 红证说明：`dispatch/DRW-0029/T04/run/01-C-01.out`（`1,940` 字节，mtime 严格早于 `src/codist/supervisor_converge.py`，以 `AssertionError: codist.supervisor_converge is not implemented yet` 非 `ImportError` 失败）原样保留并镜像至 `run/workers/fb5fc272d47c4165bcf854203d1a1006/01-C-01.out`，字节哈希完全一致。

### 2.2 全部注册门、整模块回归与架构检查汇总（`run/workers/fb5fc272d47c4165bcf854203d1a1006/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_converge.Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend | 1 | run/01-C-01.out | fc19e917cb014993c72d514b9062913651108e717ee388c8c7da5c8d995ae238 |
| C-02 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend | 0 | run/02-C-02.out | 6268e96bd8bd630221529890852da9a762c40a6731935ab90745ed06b72f5465 |
| C-03 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_repair_and_deferred_paths | 0 | run/03-C-03.out | c3b1dc4da4b44bf56a56060406fdb5d4ad24dcbbdd8c93e0fe6e624056daaddd |
| C-04 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset | 0 | run/04-C-04.out | f872b31dded9c6cb16d7f2b921dd644e0ffd01dc9a84e0acf2743612da94b1c0 |
| ALL | green | {python} -m unittest tests.test_supervisor_converge tests.test_supervisor_judge tests.test_supervisor_queue tests.test_deferred_resume -v | 0 | run/05-unittest-all-converge.out | 0c3feaaefb6218fa96b3a9f294cd6265bfac7834efc2e6d216d548f2611e7f50 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/06-arch-check.out | f68bc17bb858523754c63d8b15fd54d433ffb27fbbcdf90dfb0b1946dee7381a |

---

## 3. 受审束与三轮独立代码评审轨迹

- **最终受审束（Round 3，评审后零改动，字节绑定完好）**：
  - `dispatch/DRW-0029/T04/task.diff`：`109,776` 字节，SHA-256 `3f8b3e3f3f0ae5608201b9f00caef205f0c1b3ba604be7a3b08c2e39ac1bc19b`
  - `dispatch/DRW-0029/T04/code-bundle.json`：`3,194` 字节，SHA-256 `451c60292063557e3d895745d6b1829ace3d48d3c71ce246b39c721f96587b13`（`changed = declared = ["src/codist/supervisor_converge.py", "tests/test_supervisor_converge.py"]`，`undeclared = []`）
  - `run/workers/fb5fc272d47c4165bcf854203d1a1006/gate-results.json`：`729` 字节，SHA-256 `df72c8670100dbcc8de4071cd08474b26aca2c5781449da5c56d3d3b182eb81e`
- **三轮评审轨迹（均带 `+08:00` 时区 `--at`，`codist.review check` 均为 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-28T19:24:51+08:00"`）：`reviews/D-136de55612c44271a51b1da9a13702f9.json`（SHA-256 `ba76a3705530c78ef1a6adcc6f95f55270368b45d34f43a637b59a05e786aea5`）— `fail`（3 P1 `F-01`–`F-03` + 5 P2 `F-04`–`F-08`），日志 `07-review-run-1.out` / `08-review-check-1.out`。
  - Round 2（`delta`，`at="2026-11-28T19:33:26+08:00"`）：`reviews/D-136de55612c44271a51b1da9a13702f9-r2.json`（SHA-256 `5566b052a4c1e0e45ea6bc7937140d25b743ba1adfb7c7ffabb2aeb2302312b7`）— `fail`（`F-01`/`F-03`/`F-04`/`F-05`/`F-06`/`F-07`/`F-08` 核销 `resolved`；剩余 2 P1 `F-02`/`F-09` + 1 P2 `F-10`），日志 `09-review-run-2.out` / `10-review-check-2.out`。
  - Round 3（`delta`，`at="2026-11-28T19:44:58+08:00"`）：`reviews/D-136de55612c44271a51b1da9a13702f9-r3.json`（SHA-256 `108e12d1266a77bd9fec3255811a41eca33ba484417f44bdcdd2f1669fc70a3f`）— **`pass-with-notes`**（`F-02`/`F-09` 全部核销 `resolved`；**0 P0、0 P1**；三透镜均 `accepted`；`code_bundle.verify_bundle(..., report_input=r3["input"])` 校验通过），日志 `11-review-run-3.out` / `12-review-check-3.out`。

---

## 4. 非阻断 P2 提示记录（供督导登记 `P2-DEBT` 或下游 T05 顺手收口）

| ID | 级别 | 位置 | 摘要 | 说明 |
|---|---|---|---|---|
| `F-10` | P2 (open) | `src/codist/supervisor_converge.py:188` | `_resolve_envelopes` 中显式 `dispatch_id` 冲突校验早于 `ended_at > now` 时间过滤 | 可在 T05 中将第 188 行显式 `dispatch_id` 一致性检查移至第 192 行 `if ended_at > now: continue` 之后，并补充跨 `dispatch_id` 未来副本回归 |
| `F-11` | P2 (open) | `src/codist/supervisor_converge.py:237` | 首次 `drawing.activated` 前的无 `rev`/`revision` 任务事件回退取了 `latest_revs`，与 `ledger_view.py:102` 仅读已激活版本存在偏差 | 可在 T05 中将第 237 行改为仅读 `active_revs.get(owner)`，并补充“先无版本 `task.activated` 后 `drawing.activated`”与真实 L1 的对照用例 |

---

## 5. 纪律核对

- 仅新建声明集合内文件（`src/codist/supervisor_converge.py`、`tests/test_supervisor_converge.py`）及本任务运行产物（`dispatch/DRW-0029/T04/*`、`run/workers/fb5fc272d47c4165bcf854203d1a1006/*`）；`reviews/D-136de55612c44271a51b1da9a13702f9*.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`src/codist/supervisor_wake.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py` 等均未改动）。
- 报告在最终评审落盘后写出；最终评审后未修改任何源码或测试文件；未执行任何 Git 写操作；未修改账本/注册表；未启用宿主 Goal / 自循环；未宣布验收。
