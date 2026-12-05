STATUS: READY_TO_ACCEPT

# DRW-0035/T01 第 2 轮施工报告：债表单读快速路径 + F-01 并发回滚保护（Dispatch `D-971c71391fb84aef828f54e1667fe392` / Run `c427fdba491a480cabf428f7cef00826`）

## 1. 结论摘要与终态（`READY_TO_ACCEPT`）

- **终态**：**`READY_TO_ACCEPT`**（无阻断；全部 6 条注册门禁按预期通过、`codist.arch check` 零发现、第 2 轮 delta 评审 `pass-with-notes` 且开放发现 `P0=0 / P1=0 / open P2=0 / P3=0`，本报告落盘即收尾）。
- **核心改动**：
  - `src/codist/review_debt.py`（实测 **`1988`** 行，改动前 `1988` 行，净零，未升棘轮）：
    - `_read_p2(root, locked=False)` 将无条件双采样收窄为「先探 `.pending` → 单次 `_p2_snap(root)` → 再探 `.pending`」。
    - 针对第 1 轮 baseline 评审指出的 `F-01`（P1，无 WAL 快速路径在写者 `append` 失败回滚并删除 WAL 的窗口内可能返回未提交 `argued`）：为 `_p2_snap` 增加只做 `stat`、不调用 `Path.read_text` 的 `read=False` 模式；当 `pend1 is None and pend2 is None` 时，若 `doc1` 不含 `status=="argued"` 条目则直接返回 `(doc1, pres1)`（1 次 `read_text`）；若含 `status=="argued"` 条目，则在 `pend2` 之后通过 `_p2_snap(root, read=False)` 复核 `(st_dev, st_ino, st_mtime_ns, st_size)` 与 `len(raw1.encode("utf-8")) <= st1[3]`，一致即返回（仍仅 1 次 `read_text`），不一致则 `continue` 重试（不再回落进 `_project_pending(None)`）。同时移除 `_pending_text` 中冗余的 `exists()` 预检并简化 `_read_p2_raw`，全文件维持净零行（`1988`）。
  - `tests/test_p2_debt_single_read.py`（实测 **`381`** 行，`<= 400`）：
    - 完整覆盖三条单读契约用例，并在 `test_with_wal_projects_without_mutating_or_exposing_uncommitted` 中补充 `(e)` 确定性复现 `F-01` 交错（两次 WAL 探测均返回 `None`、首次 `_p2_snap` 实测读到 `argued`、写者回滚删 WAL 后读者重试返回 `open`）。
  - 既有整图预览单读断言 `tests.test_supervisor_preview.Preview.test_r22_f02_preview_shares_single_p2_debt_snapshot_and_propagates_errors` 在 `C-06` 中恢复通过；`AC-195` 三条命令（`C-03`–`C-05`）、15 模块专项回归（`C-06`，426 例 OK、1 例既有 Windows skip）、`tests.test_review_debt_dispute_atomic`（7/7 OK）及 `codist.arch check`（`findings: []`）全部通过。

---

## 2. 交付文件与实测行数

| 文件 | 改动前 | 实测行数 | 净变化 | 约束 | SHA-256 | 状态 |
|---|---:|---:|---:|---|---|---|
| `src/codist/review_debt.py` | 1988 | 1988 | 0 | 维持 1988（净零） | `5a672403e40d9e1c1f10ce1c8898b12dc4b950898a67dbc0bc9ee520d1460e9b` | 达标 |
| `tests/test_p2_debt_single_read.py` | 0（新建） | 381 | +381 | ≤ 400 | `9183dc34dfdc4315153c3377a3a46c8c00d579c6a16162de28e393704082ef3b` | 达标 |

- 纯净补丁：`dispatch/DRW-0035/T01/task.diff`（基于 `DRW-0033` 终态基线 `b63d6118bd56df558c026c8568d4f33d402f685e956701419124cba02d0ec8a0` 生成，`20359` 字节，SHA-256 `d64f0496f5d04bd0d2842afc3407d1b35b156ef70f0b7c05b53955aea58a0bd4`）。
- 最终受审代码束：`dispatch/DRW-0035/T01/code-bundle.json`（`5075` 字节，SHA-256 `0e5f3ec6938e2f0809a8c6eb31d8187ecb8a1573f269ef1ba237b0ca88be3982`，`undeclared: []`）。

---

## 3. 六条注册门与附加校验实测汇总

> `run/workers/c427fdba491a480cabf428f7cef00826/gate-results.json` 已登记全部 6 条注册门禁并通过 `worker_receipt.gate_receipts` 校验（6/6）；历史红证 `dispatch/DRW-0035/T01/run/01-C-01.out` 原样保留未改写，修改时间严格早于 `src/codist/review_debt.py`。

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_p2_debt_single_read | 1 | run/01-C-01.out | 42718353dc961ceb9cb4a160b0f35d42688ac55afb6e7cc565cfb36e65908cab |
| C-02 | green | {python} -m unittest tests.test_p2_debt_single_read | 0 | run/02-C-02.out | 7daa472e708907f2ae4225975595a77bc72a8a9bd89a26588f1b539f3d4861ab |
| C-03 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references | 0 | run/03-C-03.out | 94a683882bd70a5727e7d316404dbc11275cbacc056ea85791e05abb8cdaaadd |
| C-04 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver | 0 | run/04-C-04.out | 9618dc99b55a3bc5446b0d91695376ae9079505fb70ed32426e856cf16a1b18c |
| C-05 | green | {python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers | 0 | run/05-C-05.out | cb36bc9dcfa540798bc7f8667b8fd22b47fb3feaad1c4d65f73128f98813c9d7 |
| C-06 | green | {python} -m unittest tests.test_p2_debt_single_read tests.test_p2_debt_concurrency tests.test_review_debt tests.test_review_debt_retro tests.test_p2_debt_gate tests.test_review_schema tests.test_supervisor_wake tests.test_gate_decoupling tests.test_submit_review_report tests.test_supervisor_preview tests.test_review_lenses tests.test_review_report tests.test_review_channel tests.test_findings tests.test_worker_contract | 0 | run/06-C-06.out | 66db943d6e2f2b11e28ced034c2b5111715e47b2d41e896c4fa7fe2bfe91b755 |
| arch-check | green | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/07-arch-check.out | 4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2 |
| atomic-extra | green | {python} -m unittest tests.test_review_debt_dispute_atomic | 0 | run/08-atomic-extra.out | c4e7991cd22a0834507cf6bfa58315b064a144f7bc0e40b888df8aa1cc8decdf |

---

## 4. 两种情形未退化证明

1. **无恢复记录（单次快照读）**：
   - 改前红证 `C-01`（`run/01-C-01.out`）：`SingleRead.test_no_wal_reads_table_once` 实测读盘 `2` 次失败（`AssertionError: 2 != 1`）。
   - 改后 `C-02`（`run/02-C-02.out`）：`SingleRead.test_no_wal_reads_table_once` 通过——缺失债表时 `0` 次 `read_text`；已提交债表（含 `open` 与已提交 `argued`）无 WAL 时 `p2_document` 恰好 `1` 次 `read_text` 且不取写锁、不改盘；`ledger_close._p2_snapshot_scope()` 首次缓存 `v1` 后盘上债表改写为 `v2`，作用域内第二次读取仍仅读盘 `1` 次且共享 `v1` 快照；退出作用域后以 `1` 次读盘看到 `v2`。
   - 既有整图预览单读回归 `tests.test_supervisor_preview.Preview.test_r22_f02_preview_shares_single_p2_debt_snapshot_and_propagates_errors` 在 `C-06`（426 用例 OK，1 skip）中恢复通过（`p2_reads == 1`，改前为 `4`）。
2. **有恢复记录、并发回滚与读失败（WAL 投影与失败不缓存）**：
   - `SingleRead.test_with_wal_projects_without_mutating_or_exposing_uncommitted`（`C-02` 通过）：
     - `(a)` 静态残留 `.pending` 且账本无 `finding.disputed` 时投影为 `open`，`closure_gate` 报 `E_MILESTONE_NOT_READY`，不取写锁、不改主表字节、不删 `.pending`；
     - `(b)` 账本已落事件但 `.pending` 残留时投影为 `argued`，仍不改盘、不删 `.pending`；
     - `(c)` 读者首次空探测后写者暂存 WAL+`argued` 停在 `append` 前，读者二次探测见 WAL 退回双快照一致性复检与 WAL 投影，返回 `open`；
     - `(d)` 未匹配 WAL 抛 `E_REVIEW_DEBT_SHAPE` 并保留 `.pending`；
     - `(e)` `F-01` 交错回归：读者两次 WAL 探测均得 `None`（`p_results == [None, None]`）、首次 `_p2_snap` 实测读到暂存 `argued`（`saw_argued == [True]`）、写者 `append` 失败回滚 `open` 并删 WAL 后，读者经只取元数据的 `_p2_snap(root, read=False)` 复核签名不匹配触发重试，最终返回 `open`。
   - `SingleRead.test_read_failure_propagates_without_caching`（`C-02` 通过）：注入 `PermissionError(EACCES)` 时，同一快照作用域内连续两次读取均上抛 `PermissionError`（`attempts` `1` → `2`）不缓存为空债表；`p2_problems`/`closure_gate` 返回 `E_REVIEW_DEBT_SHAPE`，`p2_state` 返回 `malformed`；故障解除后同一作用域立即可读回真实债表。
   - 附加回归 `tests.test_review_debt_dispute_atomic`（`run/08-atomic-extra.out`）7/7 全绿。

---

## 5. 本轮代码评审记录（共 2 轮，P0/P1/开放 P2 均清零）

| 轮次 | 记录路径 | `mode` | 时点 | 开放计数（P0/P1/P2/P3） | 结论 | SHA-256 |
|---|---|---|---|---|---|---|
| R1 | `reviews/D-971c71391fb84aef828f54e1667fe392.json` | `baseline` | `2026-11-27T22:25:13+08:00` | `0 / 1 / 0 / 0` | `fail` | `116c2f83ae517a568453798bcf13509e1f850b0a224a91b47b24deae65c1f9db` |
| **R2（放行）** | **`reviews/D-971c71391fb84aef828f54e1667fe392-r2.json`** | **`delta`** | **`2026-11-27T22:39:26+08:00`** | **`0 / 0 / 0 / 0`** | **`pass-with-notes`** | **`0fe1e27fd4dfe11ca8fa231f530f004ef249035e823c44c5a66d3e910da0afb8`** |

- 通道与复核：`codist.review run`（`custom/gpt-6.2-astra`，`read_only=declared`，`independence_declared=true`）；已通过 `codist.review check`（`records: ok`）、`code_bundle.verify_bundle` 与 `worker._round_report`（自动选中 `reviews/D-971c71391fb84aef828f54e1667fe392-r2.json`）。
- R1 唯一发现 `F-01`（P1，`src/codist/review_debt.py:1179`）已在 R2 核销为 `status=resolved`，当前开放 P0=`0`、P1=`0`、开放 P2=`0`、P3=`0`。

---

## 6. 禁区与边界核对

- 仅修改声明写集内的 `src/codist/review_debt.py` 与 `tests/test_p2_debt_single_read.py`，以及本轮派发收据/受审束/评审记录；未修改 `supervisor_preview.py`、`ledger_view.py`、`submit.py`、`supervisor_wake.py`、`review_schema.py`、`worker_prompt.py`、`tests/support.py`、`tests/test_supervisor_preview.py`、`tests/test_p2_debt_concurrency.py`、`tests/test_p2_debt_gate.py`、`reviews/REVIEW-DEBT.json`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`.git/**`。
- 未放宽任何判据，未做纯格式化压行，只读投影不写盘、不删恢复记录；未启用宿主 Goal / 自循环；未执行任何 Git 写操作；`report.md` 落盘即收尾。
