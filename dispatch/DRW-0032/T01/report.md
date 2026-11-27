STATUS: done

# DRW-0032/T01 施工报告（Dispatch `D-ceeceaf88bb5441ab4a155183bce215a` / Run `a093eac08d8f4bd495cdfc7d543b2226`）

## 1. 结论摘要与终态（`READY_TO_ACCEPT`）

- **终态**：`READY_TO_ACCEPT`（无阻断；未发布 `terminal.json`）。
- **复核前提**：上一轮阻断 P1 `F-01`（`review.py` 在未持债表锁时追加 `finding.disputed` 并忽略 `set_status` 返回值）已由独立 repair 图 `DRW-0033` 关闭（`task.accepted` seq 788、`drawing.closed` seq 789）。本轮未改动任何源码、测试断言、禁改文件或历史红证，也未执行 Git 写操作。
- **六条注册门与 `codist.arch check` 全绿**：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-06` 全部退出 `0`（`C-06` 113/113 OK，0 skip），`codist.arch check arch/ARCH-0001.md --root . --json` 退出 `0` 且 `findings: []`。
- **评审结论**：单轮 `baseline` 评审 `reviews/D-ceeceaf88bb5441ab4a155183bce215a.json` 已落盘并通过 `codist.review check --blast` 校验；结论 `pass-with-notes`，P0=`0`、P1=`0`、开放 P2=`3`（`F-32-01`、`F-32-02`、`F-32-03`）、P3=`0`。按本轮要求不再为清 P2 开第二轮，开放 P2 交由督导验收时落账。

---

## 2. 写集文件实测行数与受审束

| 文件 | 实测行数 | 约束 | SHA-256 | 状态 |
|---|---:|---|---|---|
| `src/codist/review_debt.py` | 1988 | ≤ 1988 | `b63d6118bd56df558c026c8568d4f33d402f685e956701419124cba02d0ec8a0` | 达标 |
| `tests/test_p2_debt_concurrency.py` | 400 | ≤ 400 | `fd920a5e8b5deb6e8996e636a585661b846f138cf14cf30effec110653c27ae4` | 达标 |

- 改动补丁：`dispatch/DRW-0032/T01/task.diff`（98899 字节，SHA-256 `fe7f8e7bb91f02b54d1b6310f857df8a96928e80a3ec5c9a97c360aa91012f6e`）。
- 受审束：`dispatch/DRW-0032/T01/code-bundle.json`（3752 字节，SHA-256 `61b2777b5694a45a35ed87b80145089a16955b760d4a3c3ef0f5313b88b9a47b`，`undeclared: []`）。
- 未触碰路径：`src/codist/review.py`、`src/codist/submit.py`、`src/codist/supervisor_wake.py`、`src/codist/review_schema.py`、`src/codist/supervisor_preview.py`、`src/codist/ledger_view.py`、`tests/test_p2_debt_gate.py`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/P2-DEBT.json`、既有评审记录、`.git/**`。

---

## 3. 六条注册门禁与 `codist.arch check` 实测汇总

> `run/workers/a093eac08d8f4bd495cdfc7d543b2226/gate-results.json` 已如实登记 6 条注册门（对应 `01-C-01.out`–`06-C-06.out`）并通过 `worker_receipt.gate_receipts` 校验；`dispatch/DRW-0032/T01/run/01-C-01.out` 保持历史红证字节（2193 字节）与修改时间未改动。

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_p2_debt_concurrency | 1 | run/01-C-01.out | c14a9221966171f9dfcbea53844ab6dc8c01fb8532df58ea846ce5f5dc1dc6f6 |
| C-02 | green | {python} -m unittest tests.test_p2_debt_concurrency | 0 | run/02-C-02.out | e25a22804220a8bd6c883928dea3e4ffd17db00f23dede97b5817508461c140f |
| C-03 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references | 0 | run/03-C-03.out | d82c9e8a9d0c9d71e6478760dfc8f59893de7bd95fcc020ed7437172d7b7ae9c |
| C-04 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver | 0 | run/04-C-04.out | 3b115404c70d127d05034b70c906324ad8bdc56e9b19d64dd0928747d1492f67 |
| C-05 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers | 0 | run/05-C-05.out | 6a1db931ecc63a7d94f31bed0261e9f305d7ac68cd5ac7fd0203a193333e7787 |
| C-06 | green | {python} -m unittest tests.test_p2_debt_concurrency tests.test_review_debt tests.test_review_debt_retro tests.test_gate_decoupling tests.test_p2_debt_gate tests.test_submit_review_report tests.test_supervisor_wake | 0 | run/06-C-06.out | 30cc9a65dd36c890827adba3edb79040f2dc983142cf75aeaf19e73f9ae28d69 |
| arch-check | green | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/07-arch-check.out | 4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2 |

---

## 4. 本轮代码评审记录与开放 P2 交接

- **评审记录路径**：`reviews/D-ceeceaf88bb5441ab4a155183bce215a.json`（13062 字节，SHA-256 `f9f37382c8f57444053570e40424aa06f7135014a937cd39ec9a0ed2d062bd32`）
- **通道与模型**：`custom / gpt-6.2-astra`（`read_only=declared`，`independence_declared=true`）
- **模式（`mode`）**：`baseline`（`--at 2026-11-27T21:48:00+08:00`）
- **计数**：P0=`0`、P1=`0`、开放 P2=`3`、P3=`0`
- **结论（`conclusion`）**：`pass-with-notes`（`codist.review check --blast` 退出 `0`）

| ID | 级别 | 状态 | 位置 | 摘要（交由督导验收落账） |
|---|---|---|---|---|
| `F-32-01` | P2 | `open` | `src/codist/review_debt.py:1431` | 同一 ID 的核销先落盘时，合并会丢弃随后提交的有效豁免（`closed < waived` 优先序） |
| `F-32-02` | P2 | `open` | `src/codist/review_debt.py:1203` | 可重试的快照竞争 `E_LEDGER_BUSY` 在 `_read_p2_tolerant` 被丢弃后由写入口误报为 `E_REVIEW_DEBT_SHAPE` |
| `F-32-03` | P2 | `open` | `src/codist/review_debt.py:1178` | 无竞争无恢复记录时 `_read_p2` 仍连续调用 `_p2_snap` 读取并解析债表两次 |
