STATUS: ready-for-acceptance

# DRW-0029/T05 施工报告（Dispatch `D-061b953385144ce0b5ff42e71e4c193d` / Run `9ded7a6968384fd0b899f32c644919de`）

## 1. 结论摘要

- **本班收尾状态**：续跑目标全部落地并通过 3 轮独立代码评审，最终报告 `reviews/D-061b953385144ce0b5ff42e71e4c193d-r3.json` 结论为 **`pass-with-notes`**（三透镜 `arch`/`biz`/`break` 均 `accepted`，**0 P0 / 0 P1**，`codist.review check --blast` 返回 `records=ok`，`review_schema.check_release_basis` 与 `review_report.check_document` 均零问题，具备放行依据）。
- **上轮遗留 4 项全部收清**：
  1. **`F-07`（P1 / `R3`）与 `F-14`（P2 / `R22`）**：删除 `src/codist/supervisor_converge.py` 中的 `_sanitize_overrides` 绕行补丁；`_budget_from_ordered` 与 `DEFAULT_AMEND_BUDGET` 直接复用 `supervisor_authority.effective_amend_budget(ordered, drw)` / `DEFAULT_AMEND_BUDGET`；`ConvergenceAuthorityGate.evaluate_authority` 将原始未改写 `events` 传给 `AdjudicationRecorder.plan`，裁决与门禁指纹严格绑定原始账本载荷。
  2. **`F-10`（P1 / `R7`）**：`src/codist/supervisor.py` 的 `_write_wake_safe(..., raise_on_busy=True)` 与 `record_adjudication` 首次提交及 `pending` 恢复两路在 `wake_packet.json` 被无关包占用或返回空时，保留原占位包不动、拒绝将裁决 journal 置为 `committed`（保持可重试 `pending` 态）并抛出 `BudgetError(kind="conflict")`；旧包消费后同键重放可零重复补发阻塞唤醒并置 `committed`。
  3. **`F-13`（P2 / `R17`）**：`_QueueRuntime.facts` 从同一次 `store.verified_events()` 读取中同时保留物理头序号 `head_seq` 与按 `at` 过滤后的业务快照 `events`；`_converge_guard` 锁内用物理头 `live_head != runtime.head_seq` 做并发复检、用截至 `at` 的 `live` 做活动任务/在途/收敛判定，既有未来尾事件不再触发误冲突。
- **本班自评审核销与 P2 交接**：
  - Round 2 全部核销 Round 1 的 5 项发现（2 P1 `F-01`/`F-02` + 3 P2 `F-03`/`F-04`/`F-05`）；Round 3 全部核销 Round 2 的 3 项 P2（`F-06`/`F-07`/`F-08`）。
  - Round 3 新增 4 项低风险边界 P2（`F-09`/`F-10`/`F-11`/`F-12`），已达到 `self_review.limit = 3`，无 P0/P1，由收据 `review.handoff` 登记并交督导按常规 P2 清债台账跟进（见第 4 节）。
- **交付与行数核对（全部 ≤400 行，未动禁写与已验收模块）**：
  - `src/codist/supervisor_converge.py`（`domain` 层）：**`399 / 400` 行**（零 IO / 零墙钟）。
  - `src/codist/supervisor.py`（`cli` 层）：**`399 / 400` 行**（未改 `supervisor_wake.py`、`supervisor_authority.py`）。
  - `tests/test_supervisor_converge.py`：**`1,967` 行**（14 项测试全绿，覆盖 `AC-205` `c1..c5`、`W-06`/`W-07` 与全部回归；全仓 `test_supervisor_*.py` **165 项全绿**；`codist.arch check` **0 findings**）。

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，红证在首次源码修改前采集并原样保留）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_converge.Ladder.test_amend_budget_exhausted_blocks | 1 | run/01-C-01.out | 64aa34a8c9a9e6d83a7530720555217963d938df16b3d8cd7b187d7b4a832df3 |

> 红证说明：`dispatch/DRW-0029/T05/run/01-C-01.out` 原样保留未触碰（mtime 严格早于源码修改），并逐字节镜像至 `run/workers/9ded7a6968384fd0b899f32c644919de/01-C-01.out`，SHA-256 完全一致。

### 2.2 全部注册门、集成回归与架构检查汇总（`run/workers/9ded7a6968384fd0b899f32c644919de/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_converge.Ladder.test_amend_budget_exhausted_blocks | 1 | run/01-C-01.out | 64aa34a8c9a9e6d83a7530720555217963d938df16b3d8cd7b187d7b4a832df3 |
| C-02 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_amend_budget_exhausted_blocks | 0 | run/02-C-02.out | f1e0ee63e9b7471133b2cd92f89169a47e7982c67c0f7c26302357cc2b0df39c |
| C-03 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_post_intervention_reset_and_second_nonconvergence_blocks | 0 | run/03-C-03.out | 5292ff5008ab67abc2a4652fdb8188206bcdbee6109db18c7e5a12e0e026af4b |
| C-04 | green | {python} -m codist.supervisor dry-run --ticks 1 | 0 | run/04-C-04.out | 7cfc329a128628bb5fda895c545c15bf194f6ba1c512ec6f0b7ee5ca4f2af586 |
| C-05 | green | {python} -m unittest tests.test_supervisor_judge | 0 | run/05-C-05.out | 39eb0feac92d75f9699791abb67c941d532cf973d51da6eadcd7f1db16a8a6f3 |
| C-06 | green | {python} -m unittest tests.test_supervisor_authority.Denied.test_four_zones_blocked | 0 | run/06-C-06.out | 00314bcb93032e26b644e3865a18e0f8ea2a564911cc95518a72057ec0a39308 |
| C-07 | green | {python} -m unittest tests.test_supervisor_authority.LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt | 0 | run/07-C-07.out | 4527a3df437725d05abd46213f1faa1c8952214a1f449bd757dcb23649722a15 |
| C-08 | green | {python} -m unittest tests.test_supervisor_authority.Allowed.test_authorized_prd_arch_neighbor_and_repair_exception | 0 | run/08-C-08.out | 2e79c339ac192d7d710d7e5b8afe77787ee343e6c7f7923c66c9b2db7f973fc7 |
| C-09 | green | {python} -m unittest tests.test_supervisor_converge.Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend | 0 | run/09-C-09.out | b50b3b9d7f797510826ba96ae3b9c83072f48f90b0fe3211228e2430f927aff2 |
| ALL | green | {python} -m unittest tests.test_supervisor_converge tests.test_supervisor_authority tests.test_supervisor_judge tests.test_deferred_resume -v | 0 | run/10-unittest-all-drw0029.out | 2924c8479783645445db80c62e3f48939399e8480fd5d660e8e868125388d42b |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/11-arch-check.out | f68bc17bb858523754c63d8b15fd54d433ffb27fbbcdf90dfb0b1946dee7381a |

> 全仓督导套件复跑：`unittest discover -s tests -p "test_supervisor_*.py"` — **Ran 165 tests, OK**。

---

## 3. 受审束与三轮独立代码评审轨迹

- **最终受审束（Round 3，评审后零改动，字节绑定完好）**：
  - `dispatch/DRW-0029/T05/task.diff`：`335,814` 字节，SHA-256 `dd25fe87213454643297fb33fb51f608c2acce84017f47fe9740240b3365db4c`
  - `dispatch/DRW-0029/T05/code-bundle.json`：`4,383` 字节，SHA-256 `ac6327caeec6bb9c09b0a1b2dfdc86f99208d1145947dd6cca7bcb9f79ef34aa`（`changed = declared = ["src/codist/supervisor.py", "src/codist/supervisor_converge.py", "tests/test_supervisor_converge.py"]`，`undeclared = []`）
  - `run/workers/9ded7a6968384fd0b899f32c644919de/gate-results.json`：`1,501` 字节，SHA-256 `b0f2e89ea240daab9c9d076cd0e1f9b6d15b537e71856c320055f3c1dd64411e`
- **本派发三轮评审轨迹（均带 `+08:00` 时区 `--at`）**：
  - Round 1（`baseline`，`at="2026-11-28T21:39:48+08:00"`）：`reviews/D-061b953385144ce0b5ff42e71e4c193d.json`（`18,171` 字节，SHA-256 `187d303ed3ca0db4ef121817cce61407d9d06804d119129049f9f2d45135d41e`）— `fail`（上轮 `F-07`/`F-10`/`F-13`/`F-14` 全部收清；新检出 2 P1 `F-01`/`F-02` + 3 P2 `F-03`/`F-04`/`F-05`）。
  - Round 2（`delta`，`at="2026-11-28T21:59:25+08:00"`）：`reviews/D-061b953385144ce0b5ff42e71e4c193d-r2.json`（`25,636` 字节，SHA-256 `afe50809ceec68efbf4892f384ccb7a47131d89fb213a449cd63599e868447a4`）— `pass-with-notes`（`F-01`–`F-05` 全部 `resolved`；剩 3 P2 `F-06`/`F-07`/`F-08`），`codist.review check --blast` 返回 `records=ok`。
  - Round 3（`delta`，`at="2026-11-28T22:07:36+08:00"`）：`reviews/D-061b953385144ce0b5ff42e71e4c193d-r3.json`（`21,417` 字节，SHA-256 `ac4eb637e778e48d7a3392fd414869f727e7bb4dbf81d46764c8ca5219f54c07`）— **`pass-with-notes`**（`F-06`/`F-07`/`F-08` 全部 `resolved`；**0 P0 / 0 P1**；余 4 项边界 P2 `F-09`–`F-12`），`codist.review check --blast` 返回 `records=ok`。

---

## 4. 遗留 P2 交接清单（`pass-with-notes`）

| ID | 级别 / 规则 | 位置 | 摘要 | 后续建议 |
|---|---|---|---|---|
| `F-09` | P2 (`break`) | `src/codist/supervisor.py:265` | 无当前选中任务时图级 `target=DRW-xxxx` 传入 `block_state` 触发 `/task_key` 格式错误 | 仅在 `_TARGET_RE.fullmatch(dec.target)` 时查询 `block_state` |
| `F-10` | P2 (`break`) | `src/codist/supervisor.py:265` | 无活动 `BlockRecord` 的停机决定共用 `(0, None)` 身份，重放可能返回旧轮键 | 无 `BlockRecord` 时将停机原因与轮键纳入 `block_id` |
| `F-11` | P2 (`break`) | `src/codist/supervisor.py:265` | 已有活动阻塞且预算耗尽时 `amend_drawing` 拒绝包误用活动阻塞的 `blocked_code` 做 `block_id` | `block_id` 同时绑定 `dec.blocked_code` 与活动阻塞序号 |
| `F-12` | P2 (`arch` / `R7`) | `src/codist/supervisor.py:249` | `record_adjudication` 恢复读取 journal 内 `wake_packet` 前未复核其与 `rb["decision"]` 一致性 | 恢复发布前核对 `wake_packet` 的 `target`/`blocked_code`/`reason`/`at` |

---

## 5. 纪律核对

- 仅修改声明集合内的 3 份代码/测试文件（`src/codist/supervisor.py`、`src/codist/supervisor_converge.py`、`tests/test_supervisor_converge.py`）及本任务运行产物（`dispatch/DRW-0029/T05/*`、`run/workers/9ded7a6968384fd0b899f32c644919de/*`）；`reviews/D-061b953385144ce0b5ff42e71e4c193d*.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集与未声明文件（`src/codist/supervisor_authority.py`、`src/codist/supervisor_wake.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**` 等均未改动）。
- 报告在最终 Round 3 评审落盘后写出；最终评审后未修改任何源码、测试或受审束；未执行任何 Git 写操作；未修改账本/注册表；未启用宿主 Goal / 自循环；未宣布验收。
