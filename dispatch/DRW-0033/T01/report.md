STATUS: READY_TO_ACCEPT

# DRW-0033/T01 施工报告（Dispatch `D-24d8b22554354feb940cf70e3720d4f6` / Run `1bfad8b809d34e439d8f3cfe9b808705`）

## 1. 结论摘要（P0/P1 清零，R2 delta 结论 `pass-with-notes`，可放行验收）

- **结论**：**`READY_TO_ACCEPT`**（独立评审终报 `reviews/D-24d8b22554354feb940cf70e3720d4f6-r2.json`，`mode=delta`，`conclusion=pass-with-notes`，开放 P0=`0` / P1=`0` / P2=`2` / P3=`0`，`review_schema.check_release_basis` 与 `codist.review check` 均零问题）。
- **上轮未结项（`D-80c70ea70c3649359b02a53df2b4e23f-r3`）全部清零**：
  - **`F-06`（P1）已修**：`review_debt.argue` 改为真正的前写日志（WAL）——先原子落盘 `reviews/P2-DEBT.json.pending`，再替换 `reviews/P2-DEBT.json` 为 `argued`，再 `store.append`，最后清理 WAL；并在 R2 按独立评审反馈进一步实现「只读一致投影 vs 持锁落盘恢复」分离及替换后中断保 WAL。
  - **`F-07`（P2）已修**：对账或投影遇债表缺失、目标行缺失时不再删除 `.pending`，保留未匹配记录并返回结构化 `E_REVIEW_DEBT_SHAPE`。
  - **`F-08`（P2）已修**：`_read_p2_checked` 捕获 `(OSError, RuntimeError, ValueError, TypeError)`，`closure_gate` 与 `p2_problems` 遇真实 `LedgerError`（如 `E_SEGMENT_TAMPERED`）时保留 `.pending` 并返回带原始码与原始原因的结构化阻塞，不再异常逃逸。
- **本轮 R1 独立评审新开的 3 条 P1 + 1 条 P2 在 R2 全部核销（`status=resolved`）**：
  - `F-01`（P1，L4 只读投影不得写盘/删 WAL/取写锁）、`F-02`（P1，无锁读者双采样防见未提交 `argued`）、`F-04`（P1，主表 `os.replace` 生效后中断保留 WAL）、`F-03`（P2，WAL 字段严格类型校验防 `TypeError` 与字符串强转布尔）。
- **遗留开放 P2（2 条，交督导验收落账，按本轮规矩不为清 P2 续轮）**：
  - `F-05`（P2，`src/codist/review.py:1467`）：CLI `command_argue` 外层仍持 `ledger.locked()` 并传 `ledger_locked=True`。
  - `F-06`（P2，`src/codist/review_debt.py:1183`）：只读投影在双采样完成后才调 `verified_events()`，跨事务回滚+同 fid 重试成功窗口可产生跨版本组合。

---

## 2. `F-06` 失败点清单（前写日志 WAL）与 `F-07` / `F-08` 修复明细

### 2.1 `F-06` 前写日志（`src/codist/review_debt.py`）全失败点矩阵

| 失败点 | 失败时机 | 盘上三方状态（账本 / 债表 / `.pending`） | 当场动作与返回 | 故障解除后如何自愈（只读投影 / 持锁恢复） | 对应用例（`tests/test_review_debt_dispute_atomic.py`） |
|---|---|---|---|---|---|
| **FP-1** | Phase 1：写 `.pending` 失败 | 无事件 / 原态 `open` / 无 `.pending` | 直接上抛 `OSError`（CLI 退 `3`），不碰债表与账本 | 无需自愈，三方已一致 | `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (e) |
| **FP-2a** | Phase 2：`os.replace` 替换主表前失败 | 无事件 / 原态 `open` / 已有 `.pending` | 复读主表确认仍为原态后清理 `.pending`，上抛 `OSError`（CLI 退 `3`） | 已一致；即使清理 `.pending` 也失败，只读投影返回 `open`，持锁恢复清理 `.pending` | `Atomic.test_status_write_failure_leaves_no_partial_dispute` |
| **FP-2b** | Phase 2：`os.replace` 已生效，返回前中断（如 `KeyboardInterrupt`） | 无事件 / 盘上 `argued` / **保留 `.pending`** | 复读主表发现已非原态，**不删 `.pending`**，原样上抛中断 | 只读投影（`_read_p2` / L4）不写盘返回 `open`；持锁恢复（`reconcile_pending` / 下次写）将主表回滚为 `open` 并删 `.pending` | `Atomic.test_status_write_failure_leaves_no_partial_dispute`（`F-04` 回归） |
| **FP-3** | Phase 3：`store.append` 失败，但二次验链或段尾 `verify_chain` 确认 `persisted`（如 `_write_head` 失败） | 1 条事件 / `argued` / 清理 `.pending` | 清理 `.pending`，原样上抛（非 `ArguePersistError`） | 已一致（若清理失败残留 `.pending`，下次持锁恢复幂等清理） | `Atomic.test_append_failure_persisted_keeps_argued`（单故障 + 双故障） |
| **FP-4** | Phase 3：`store.append` 失败确认 `not_persisted`，回滚主表成功 | 无事件 / 回滚为 `open` / 清理 `.pending` | 回滚主表 + 清理 `.pending`，原样上抛（非 `ArguePersistError`） | 已一致 | `Atomic.test_append_failure_not_persisted_rolls_back`（单故障 + 双故障） |
| **FP-5** | Phase 3：`store.append` 失败确认 `not_persisted`，且回滚主表也失败 | 无事件 / 盘上 `argued` / **保留 `.pending`** | 不删 `.pending`，抛 `ArguePersistError(state="not_persisted", rolled_back=False, pending=True)` | 只读投影返回 `open`（不写盘）；持锁恢复将主表回滚为 `open` 并删 `.pending` | `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (e) |
| **FP-6** | Phase 3：`store.append` 失败且二次验链与段尾核对均失败（`unverified`） | 未知（0 或 1 条） / 盘上 `argued` / **保留 `.pending`** | 不盲目回滚、不删 `.pending`，抛 `ArguePersistError(state="unverified", rolled_back=False, pending=True)` | 只读投影按已验账本返回 `open` 或 `argued`（不写盘不删 WAL）；持锁恢复按账本落盘并删 `.pending` | `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (a)-(c) |
| **FP-7** | Phase 4：`store.append` 已提交，删 `.pending` 失败 | 1 条事件 / `argued` / `.pending` 残留 | 事务已提交，返回 `(appended, updated_row)` | 只读投影不写盘返回 `argued`；持锁恢复确认已落账且主表为 `argued` 后幂等删 `.pending` | `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (e) |
| **并发读** | 写者已写 WAL 与 `argued`、停在 `append` 前，无锁读者介入 | 0 事件 / 盘上 `argued` / 有 `.pending` | `_read_p2(locked=False)` 双采样 `(pend1, snap1, pend2, snap2)` 发现变化重试，经 `_project_pending` 返回 `open` | 读者绝不看见最终回滚的 `argued` | `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (e)（`F-02` 回归） |

### 2.2 `F-07` 与 `F-08`（及 R1 `F-03`）修复状态

- **`F-07`（已修）**：`_project_pending` 与 `reconcile_pending` 在 `P2-DEBT.json` 缺失或目标 `fid` 缺失时一律保留未匹配记录并抛 `E_REVIEW_DEBT_SHAPE`，绝不静默删 `.pending`；由 `Atomic.test_append_failure_unverified_rolls_back_with_structured_error` (f) 验证。
- **`F-08`（已修）**：`_read_p2_checked` 捕获 `(OSError, RuntimeError, ValueError, TypeError)`，`closure_gate` 与 `p2_problems` 遇 `LedgerError` 时保留 `.pending` 并返回 `{"code": exc.code, "path": "/ledger", "message": ...}`（如 `E_SEGMENT_TAMPERED`），`p2_state` 返回 `malformed`；由同用例 (d) 真实伪造 `prev_hash` 验证。
- **R1 `F-03`（已修）**：`_project_pending` 严格校验 WAL 键闭集、非空 `str` 字段、精确 `bool` 的 `match_review` 及非已清闭集的 `prev_status`，拒绝 `prev_status=[]` / `match_review="false"` 并返回 `E_REVIEW_DEBT_SHAPE`；由同用例 (f) 验证。

---

## 3. 改动文件、实测行数与去重说明

| 文件 | 改动前基线 | 实测行数 | 净变化 | 限额 | 状态 |
|---|---:|---:|---:|---|---|
| `src/codist/review_debt.py` | `1988` | **`1988`** | **`0`** | `<= 1988`（未升棘轮） | 达标 |
| `src/codist/review.py` | `2101` | **`2073`** | **`-28`** | `<= 2101`（棘轮 `2102`） | 达标 |
| `tests/test_review_debt_dispute_atomic.py` | `0`（新建） | **`393`** | `+393` | `<= 400` | 达标 |

- **是否做过纯格式化压行**：**否**。本轮未对既有代码做任何纯排版压行；为把 `review_debt.py` 维持在 `<= 1988` 行内，删除/合并的均为真实冗余逻辑与不可达死代码：
  1. 删除 `_save_pending` 里的死合并循环（`argue` 在持 `_p2_lock` 下已先执行 `reconcile_pending`，进入写 WAL 时 `.pending` 必不存在）；
  2. 合并 `p2_problems` 与 `closure_gate` 重复的 `_read_p2_tolerant` + `validate_p2` 判空分支到共享 `_read_p2_checked`；
  3. 合并 `validate` 与 `validate_p2` 完全重复的条目字段校验到 `_check_common_item`，删除 `waiver_active` 中多余的 `if now is None:`（`_parse_moment(None)` 已返回 `None`）；
  4. 合并 `_binding_mode` + `_binding_problem` + `_item_revision` 为单次解析工作稿的 `_resolve_binding`，合并 `_working_drawing` + `_arch_snapshot` + `known_artifacts` 解析循环到 `_parse_md_block`，`binding_report` 复用 `binding_of`，内联仅调用一次的 `_cached_event_index`；
  5. 删除 `_content_pin` 中在 `_declared_pins` 调用点下不可达的死分支（`pin` 已保证含 `"kind"`），将有效校验内联至 `_declared_pins`。
- 改动补丁：`dispatch/DRW-0033/T01/task.diff`（`123527` 字节，SHA-256 `63ce0a4316658e8074371ae5bd37df4271516ac3bc979359467565576c9d6f7e`）。
- 最终受审代码束：`dispatch/DRW-0033/T01/code-bundle.json`（`4397` 字节，SHA-256 `0609657212d30015e8bbf9c6e3d9aa76ac8f7c54dd7a1652443c73f24922951c`，`at=2026-11-27T20:10:31+08:00`，`undeclared: []`）。

---

## 4. 六条注册门禁、附加回归与 `codist.arch check` 实测汇总

> `run/workers/1bfad8b809d34e439d8f3cfe9b808705/gate-results.json` 已登记全部 6 条注册门禁并通过 `worker_receipt.gate_receipts` 校验（6/6）；`01-C-01.out` 原样保留改代码前的历史红灯证据。

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red（历史保留） | `{python} -m unittest tests.test_review_debt_dispute_atomic` | `1` | `run/01-C-01.out` | `61ce1abf8067bd9978bd6a57c0cdf66d94ffa5590202e51231d98e8acc44036a` |
| C-02 | green | `{python} -m unittest tests.test_review_debt_dispute_atomic` | `0` | `02-C-02.out` | `e9adc8af226aba7e2e3916d4b08522522d477ca12da17c310efe9b111aa9689b` |
| C-03 | green | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` | `0` | `03-C-03.out` | `75a7e2ca797ef17ace638a9d9f4b9e8515e3a4eb03852251d44716820899ac4c` |
| C-04 | green | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | `0` | `04-C-04.out` | `e3674ea21a9e82fb1a1b0895327622cd42549b5124335280de59c2ce0027f234` |
| C-05 | green | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` | `0` | `05-C-05.out` | `d47ba81504363075d7759cc2547dc62401abdc5822980f1e2232dff582cae764` |
| C-06 | green | `{python} -m unittest tests.test_review_debt_dispute_atomic tests.test_m6_review tests.test_review_debt tests.test_review_debt_retro tests.test_p2_debt_concurrency tests.test_p2_debt_gate tests.test_findings` | `0` | `06-C-06.out` | `80014a09e904571cd191b785d40264229004b57cf4eef2c9de624c9d6d99f003` |
| arch check | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | `0` | `07-arch-check.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |
| review_lenses | green（附加回归） | `{python} -m unittest tests.test_review_lenses` | `0` | `08-review-lenses.out` | `a5eb2cc672807246058c619274168dbfc1fdc00aae1c7b34deeb34df0953d8e8` |
| ledger_view/closure/gate_decoupling | green（附加回归，60 用例） | `{python} -m unittest tests.test_ledger_view tests.test_review_closure tests.test_gate_decoupling` | `0` | — | `048b41e0b156d986a75a0fbb737c9f50e9f855089b8e65a27c171043522a41cf` |

---

## 5. 本轮独立代码评审记录（共 2 轮，P1 清零放行）

| 轮次 | `mode` | 报告路径 | SHA-256 | 开放计数（P0/P1/P2/P3） | 结论 |
|---:|---|---|---|---|---|
| R1 | `baseline` | `reviews/D-24d8b22554354feb940cf70e3720d4f6.json` | `4ba2a04a16470ff3b6093d7b349405ff4690bb66e2da0bb258d2552a04a31c25` | `0 / 3 / 2 / 0` | `fail` |
| **R2（终报）** | **`delta`** | **`reviews/D-24d8b22554354feb940cf70e3720d4f6-r2.json`** | **`d2f02c438b6d6327eee06d57dce1f7bb8a3fc334ba90807efa8b338ef39e6070`** | **`0 / 0 / 2 / 0`** | **`pass-with-notes`** |

- 通道与时点：R2 运行于 `2026-11-27T20:10:43+08:00`（`custom/gpt-6.2-astra`，`read_only=declared`，`independence_declared=true`）；已过 `codist.review check`、`review_schema.check_release_basis` 与 `code_bundle.verify_bundle`。
- R2 开放 P2 清单（交督导验收落账）：
  - **`F-05`（P2，open）**：`src/codist/review.py:1467` — CLI `command_argue` 外层仍持 `ledger.locked()` 并向 `review_debt.argue` 传 `ledger_locked=True`。
  - **`F-06`（P2，open）**：`src/codist/review_debt.py:1183` — 只读投影在双采样后调用 `verified_events()`，跨事务回滚后同 fid 重试成功窗口可出现跨版本组合。

---

## 6. 禁区与边界核对

- 仅修改声明写集内的 `src/codist/review_debt.py`、`tests/test_review_debt_dispute_atomic.py`（`src/codist/review.py` 沿用本图既有净减版本）与本轮派发收据/评审产物；未改任何禁区文件，未改棘轮，未放宽 `argue` 拒绝判据，未执行任何 Git 写操作。
- 未启用宿主 Goal / 自循环；`report.md` 落盘后即收尾。
