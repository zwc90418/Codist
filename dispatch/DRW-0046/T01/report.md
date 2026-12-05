STATUS: done

# DRW-0046/T01 施工报告（夹具适配 + 评审/债务/透镜 8 条 P2 修复；三轮宿主桥自审通过：`pass-with-notes`，0 P0 / 0 P1 / 0 P2）

- **Dispatch ID**: `D-dd7c057b2afd41d895c55381572186db`
- **Run ID**: `d25110cc4057473ca990d869b46cb1b2`
- **最终自审报告（Round 3 delta）**: `reviews/D-dd7c057b2afd41d895c55381572186db-r3.json`（SHA-256 `62bdbf3fe81c3f23450b1589678cdc3bdd4b9c9045cc3c552856266cb7a48f46`，`conclusion=pass-with-notes`，三透镜 `arch`/`biz`/`break` 均 `accepted`，`release_basis=[]`，**0 P0 / 0 P1 / 0 P2**，仅 1 条非阻断 P3 建议 `F-06`）
- **前序自审轨迹**：
  - Round 1（`baseline`）：`reviews/D-dd7c057b2afd41d895c55381572186db.json`（SHA-256 `1d29e6b4b4b3226bf205eb8a1fcd06fac45f38d5e69e6559363ac46ae176c7a3`）— `pass-with-notes`（0 P0 / 0 P1 / 3 P2：`F-01`、`F-02`、`F-03`）。
  - Round 2（`delta`）：`reviews/D-dd7c057b2afd41d895c55381572186db-r2.json`（SHA-256 `3180c50ffb2b681deac53f322fed57569f85d76d83c78ef7a9d1fb51a2aa1100`）— `pass-with-notes`（`F-01`/`F-02`/`F-03` 全部 `resolved`；新增 1 P2 `F-04` 与 1 P3 `F-05`）。
  - Round 3（`delta`）：`reviews/D-dd7c057b2afd41d895c55381572186db-r3.json`（SHA-256 `62bdbf3fe81c3f23450b1589678cdc3bdd4b9c9045cc3c552856266cb7a48f46`）— **`pass-with-notes`**（`F-04`/`F-05` 全部 `resolved`；0 P0 / 0 P1 / 0 P2；仅余 1 条 P3 `F-06`）。

## 一、前置夹具适配（rev2 D-11 授权，零删弱断言）

- `tests/test_supervisor_wake.py`：`Fixture` 新增 `enable_host_review()` 与 `request_host_review()`，`DirectDispatch.publish_fake_review`、`configure_review`、`launch_review` 改为由假 worker 经同目录临时文件 + `os.replace` 原子写出 `review-request-<N>.json`，按 `(bound_dispatch_id, bound_run_id, round, request_sha256)` 严格等待 `review-result-<N>.json` 后读取宿主桥产出的 `@2` 报告；AC-200/c1–c4 与全部既有断言一行未删未放宽。
- `tests/test_p2_debt_gate.py`：`P2Debt._launch_review` 与 `_run_code_review` 同步适配 `HostReview` 桥接（含第 1 轮 baseline → 第 2 轮 delta 链）；适配后基线 `tests.test_supervisor_wake` + `tests.test_p2_debt_gate` 36/36 全绿。

## 二、8 条目标 P2 与自审发现完成情况

| 来源编号 | 主题 | 状态 | 实现定位与测试覆盖 |
|---|---|---|---|
| `D-24d8b225 F-05` | 评审入口单一持锁 | **已修并核销** | `src/codist/review.py:1446-1545` 移除 CLI `command_argue` 外层 `with ledger.locked():` 与 `ledger_locked=True`；`src/codist/review_debt.py:1554-1607` 移除 `ledger_locked` 绕过参数，事务与 `ledger -> p2` 锁序统一由 `review_debt.argue` 决定；同步修复自审 `F-01`/`F-04`/`F-05`（私有 `mkstemp` 写完 `fsync` 再不覆盖链接发布 `.pending`，清理阶段目录漂移置 `dir_drifted` 并立即中止二次发布）。`tests/test_review_debt_dispute_atomic.py::Atomic::test_cli_and_api_share_single_ledger_lock` 覆盖。 |
| `D-24d8b225 F-06` | 只读投影读账本后复核 WAL 与主表 | **已修并核销** | `src/codist/review_debt.py:1181-1190` 在 `_project_pending` 读取账本并计算投影后再次复核 WAL 文本与主表快照，任一变化即重试（含异常路径复核）。`tests/test_review_debt_dispute_atomic.py::Atomic::test_readonly_projection_rechecks_after_ledger_read` 复现跨事务回滚 + 关 B + 重试 A 交错并断言永不返回幽灵状态 `('argued', 'open')`。 |
| `D-ceeceaf8 F-32-01` | 同 ID 终态收敛为 `closed` 并剥离 `waiver`（永久修复优先） | **已修并核销** | `src/codist/review_debt.py:147` 调整 `_P2_STATUS_RANK` 为 `waived: 3, closed: 4`；`_merge_p2`、`add_rows`、`set_status` 对同 ID 的 `closed` 与合法 `waived` 无论顺序或并发均收敛为 `closed` 并剥离 `waiver`（沿用 `D-28e341c7 F-02` 及既有 `P2-0004` 口径）。`tests/test_review_debt_dispute_atomic.py::Atomic::test_terminal_closed_dominates_waived_regardless_of_order` 覆盖 6 种顺序/并发组合及过期后收口门放行。 |
| `D-ceeceaf8 F-32-02` | 写入口传播原始 `E_LEDGER_BUSY` | **已修并核销** | `src/codist/review_debt.py:148,1203-1215,1809-1848` 通过线程局部 `_LAST_READ_ERR` 与 `_check_p2_read` 在 `add_rows` / `set_status` / `close_p2` 保留 `_read_p2_tolerant(root)` 单参契约（兼顾只读回归 `test_p2_debt_concurrency.py`）并原样传播 `OSError("E_LEDGER_BUSY: ...")`，不再对 `None` 误报 `E_REVIEW_DEBT_SHAPE`。`tests/test_review_debt_dispute_atomic.py::Atomic::test_write_entrypoints_propagate_ledger_busy_on_unstable_snapshot` 覆盖。 |
| `D-ceeceaf8 F-32-03` | 稳定路径真实单读计数 | **已修并核销** | `src/codist/review_debt.py:1172-1180` 保持无 WAL 稳定路径单读；`tests/test_p2_debt_single_read.py::SingleRead::test_stable_path_counts_real_read_and_json_loads_once` 不替换 `_read_p2`，直接统计 `Path.read_text` 与 `json.loads` 次数均为 1（覆盖 `ledger_close._read_p2_cached` 缓存未命中、`p2_document`、`closure_gate` 及含已提交 `argued` 场景）。 |
| `D-c8f3d106 F-01` | 大小写别名参数化回归 | **已修并核销** | `tests/test_p2_debt_gate.py::P2Debt::test_case_distinct_finding_disputes_stay_separate` 保留既有断言并参数化 `unique_alias`（`Fix-01` / `FIX-01`）与 `ambiguous_alias`（`Fix-01` + `fix-01` / `FIX-01`，歧义裁决不推进、精确裁决才推进）。 |
| `D-5c37a92c F-01` | delta 复核比较受保护七键存在性 | **已修并核销** | `src/codist/review_lenses.py:329` 改为 `(key in item) != (key in previous) or item.get(key) != previous.get(key)`，缺 `rule` 与显式 `rule:null` 双向增删均以 `E_FIELD_OUT_OF_RANGE` 拒收。`tests/test_review_lenses.py::DeltaRound::test_delta_missing_key_vs_explicit_null` 覆盖正反四例。 |
| `D-5c37a92c F-02` | 提示词七字段独立断言（不含快照与样例） | **已修并核销** | `tests/test_review_lenses.py::DeltaRound::test_delta_prompt_lists_seven_protected_fields_outside_snapshot` 截除 `合格作答样例` 与 `输入快照（JSON）：` 后提取 `其 ... 七个字段` 完整标识符列表并断言逐项等于 `["lens", "path", "line", "end_line", "code", "message", "rule"]`（同步核销自审 `F-02`）。 |

## 三、注册门禁、先红后绿证据与规模核对

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_debt_dispute_atomic tests.test_p2_debt_single_read tests.test_p2_debt_gate tests.test_review_lenses` | 1 | run/01-C-01.out | 9bc277dacd9d839248245b6a1963b52f1289b49b7fa5f4ad3c27ad3d55878a0c |
| C-02 | green | `{python} -m unittest tests.test_review_debt_dispute_atomic tests.test_p2_debt_single_read tests.test_p2_debt_concurrency` | 0 | run/workers/d25110cc4057473ca990d869b46cb1b2/02-C-02.out | 6827634d3d35a3249d136b0251466d83983e6a236eae75685fcebedddb7817b6 |
| C-03 | green | `{python} -m unittest tests.test_review_lenses tests.test_p2_debt_gate` | 0 | run/workers/d25110cc4057473ca990d869b46cb1b2/03-C-03.out | 5a3038b1cad63526c94d72a808b984db95baa9c7d1f0c3a2e45856d8dd7c2ed0 |
| C-04 | green | `{python} -m unittest tests.test_supervisor_wake` | 0 | run/workers/d25110cc4057473ca990d869b46cb1b2/04-C-04.out | 6fa7f9d517891b3848f4cc4ba96a3a48819fba8d68f09eab0490499b73fac1a5 |
| C-05 | green | `{python} -m unittest tests.test_ledger_query tests.test_m6_review tests.test_p2_debt_concurrency tests.test_review_debt_dispute_atomic tests.test_p2_debt_single_read tests.test_p2_debt_gate tests.test_review_lenses` | 0 | run/workers/d25110cc4057473ca990d869b46cb1b2/05-C-05.out | a61a29f235f6822e898f713d913647df07d5723c301ef116f8d5b26756f72a63 |

- **先红后绿核验**：`dispatch/DRW-0046/T01/run/01-C-01.out`（`mtime_ns=1795901054999348100`，与 `run/workers/d25110cc4057473ca990d869b46cb1b2/01-C-01.out` 逐字节一致）采集于首次改动任何实现文件之前（`review.py` `1795901741472781600`、`review_debt.py` `1795901124875169700`、`review_lenses.py` `1795901116323574900`），点名 `test_cli_and_api_share_single_ledger_lock`、`test_readonly_projection_rechecks_after_ledger_read`、`test_terminal_closed_dominates_waived_regardless_of_order`、`test_write_entrypoints_propagate_ledger_busy_on_unstable_snapshot`（add_rows / set_status / close_p2）与 `test_delta_missing_key_vs_explicit_null`。
- **测试统计**：`C-02` 18/18 OK，`C-03` 23/23 OK，`C-04` 28/28 OK，`C-05` 114/114 OK；只读跑道 `tests/test_p2_debt_concurrency.py`、`tests/test_ledger_query.py`、`tests/test_m6_review.py` 零改动全绿。
- **架构检查与行数棘轮**：`codist.arch check arch/ARCH-0001.md --root . --json` 退出 `0`、`findings: []`（输出 `run/workers/d25110cc4057473ca990d869b46cb1b2/06-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）；`src/codist/review.py` **2090/2102** 行、`src/codist/review_debt.py` **1983/1988** 行、`src/codist/review_lenses.py` **398/400** 行。
- **非阻断 P3 备注**：Round 3 仅余 1 条 P3 建议 `F-06`（`tests/test_review_debt_dispute_atomic.py:480` 建议后续把 `drifted_after_pending` 缩成仅在清理检查返回一次 `True`），不阻断放行，评审后未再改源码或测试以保持受审束字节绑定一致。

## 四、纪律核对

- 仅改动本任务声明写集内 8 个文件（`src/codist/review.py`、`src/codist/review_debt.py`、`src/codist/review_lenses.py`、`tests/test_review_debt_dispute_atomic.py`、`tests/test_p2_debt_single_read.py`、`tests/test_p2_debt_gate.py`、`tests/test_review_lenses.py`、`tests/test_supervisor_wake.py`）及本任务运行产物（`dispatch/DRW-0046/T01/`、`run/workers/d25110cc4057473ca990d869b46cb1b2/`）。
- 零触碰禁写路径与写集外文件（`.codist/agents.json`、`.git/**`、`arch/**`、`dispatch/**/dry-run.md`、`drawings/**`、`ledger/**`、`prd/**`、`reqdiscuss/**`、`reviews/**`、`run/supervisor/**`、`src/codist/ledger_store.py`、`src/codist/supervisor_wake.py`、`src/codist/worker.py`、`src/codist/review_channel.py`、`src/codist/supervisor_preview.py` 及 3 个只读回归测试文件均零改动）。
- `run/workers/d25110cc4057473ca990d869b46cb1b2/gate-results.json` 已落盘并通过 `worker_receipt.gate_receipts` 校验；`dispatch/DRW-0046/T01/code-bundle.json` 通过 `code_bundle.verify_bundle` 校验（`undeclared=[]`）；未执行任何 Git 写操作；未修改账本、图纸、评审记录或队列；未启用宿主 Goal / 自循环；未宣布验收。
