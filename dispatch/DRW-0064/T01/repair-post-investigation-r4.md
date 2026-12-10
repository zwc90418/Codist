# DRW-0064/T01 方案 A r4 修补记录

派工 `D-af936a14e16f4b44af7f3c7de308584a`，运行 `630bbaecf2a94c51b1029f4660f23473`。依据：`adjudication-post-investigation-r4.md`、`adjudication-post-investigation-r3.md`、`adjudication-post-investigation-r2.md`、`adjudication-post-investigation.md`、REQ-210 / AC-236。

## 一、先红后绿总览

1. **未改生产代码前完整 23×4 矩阵与真实隐藏事实红测**（[r4-matrix-red.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-matrix-red.out)，SHA-256 `87e0c65c4f804a5437be863cd075ec8252310f759ea3e33625fec3251287f2ab`，退出码 `1`）：
   - 8 族 23 个真实入口 × 4 时序列 = 92 格全部真实驱动，零合成占位行；`test_hidden_facts_never_unblock` 走 4 条真实放行入口，4/4 通过。
   - 实测命中 **14 个真实生产红格**（failures=13、errors=1），**全部落在 r4 R-1 授权的 5 个生产文件内，五文件外零阻塞**：
     - `supervisor_wake` / `silent_reclaim` / `same_cutoff_reentry`（FAIL）：隐藏同键 `dispatch.ended` 未经 `gate_view` + `classify_suffix` 延后，重复追加被前驱门拒并发出 `E_SUPERVISOR_WAKE_INVALID`。
     - `supervisor_wake` / `timeout_reclaim` / `same_cutoff_reentry`（FAIL）：`_poll` 超时/kill 回收同链未按 `gate_view` + `classify_suffix` 延后隐藏同键 `dispatch.ended`，发出 `E_SUPERVISOR_WAKE_INVALID`。
     - `supervisor` / `converge_guard` / `same_cutoff_reentry`（FAIL）：常驻重启归档 wake 后在历史屏障前重入，重复追加第二条 `task.blocked`。
     - `supervisor` / `enforce_convergence_gate` / `same_cutoff_reentry`（ERROR，`BudgetError`）：B-1 实测复现，隐藏同键 `task.blocked` 导致重复追加并在写唤醒包冲突抛错。
     - `supervisor_adhoc` / `start`、`readonly_end`、`write_finalize` × `rollback`、`concurrent_head_advance`（6 格 FAIL）：生效后 `auth` 与 `done` 阶段存在锁外业务时钟读取，`write_finalize` 收尾 `_finish` 可见前缀截止时刻与锁内盖章分离。
     - `drawing` / `close` / `historical_barrier` & `same_cutoff_reentry`（2 格 FAIL）：B-2a 实测复现，`close_at = at`（`None`）导致 `Ledger.append` 锁内二次读钟且 `closed.at != gate_at`。
     - `drawing` / `record_waiver` / `historical_barrier` & `same_cutoff_reentry`（2 格 FAIL）：B-2b 实测复现，`ledger_store._approve_waiver` 生效前调用 `utc_now_ms()` 造成锁内二次读钟，且同截止点隐藏同键重入重复执行 `_waiver_run` 并追加第二条 `evidence.waived`。
2. **定向修复后全绿复验**（[r4-matrix-green.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-matrix-green.out)，SHA-256 `ca5300e9194406b81820b824617bba6accb48fab41249146951c2e00c3ef9e27`，退出码 `0`）：
   - `test_write_paths_share_gate_view_invariants`（92/92 格）、`test_hidden_facts_never_unblock`（4/4 真实放行入口）、`test_hidden_own_write_defers_on_reentry`（6/6 隐藏重入）、`test_every_ledger_write_site_is_registered`（精确 55 组 / 61 处）、`test_event_time_sources_are_registered`（精确 99 组 / 100 处）全部通过，`Ran 5 tests in 21.622s OK`。

## 二、23 入口 × 4 列逐格红绿矩阵

列定义：`C1`=生效后墙钟回拨（rollback）、`C2`=生效前历史屏障（historical_barrier）、`C3`=同一截止点重入（same_cutoff_reentry）、`C4`=锁外准备期间另一写者推进链头（concurrent_head_advance）。

| # | 入口族 | 真实入口 | C1 | C2 | C3 | C4 |
|---:|---|---|---|---|---|---|
| 1 | `supervisor_wake` | `consume`（`_consume`） | pass → pass | pass → pass | pass → pass | pass → pass |
| 2 | `supervisor_wake` | `silent_reclaim`（`_poll` STALE） | pass → pass | pass → pass | **RED → GREEN** | pass → pass |
| 3 | `supervisor_wake` | `timeout_reclaim`（`_poll` killed） | pass → pass | pass → pass | **RED → GREEN** | pass → pass |
| 4 | `supervisor_wake` | `advance_complete`（`_advance` completed） | pass → pass | pass → pass | pass → pass | pass → pass |
| 5 | `supervisor_wake` | `advance_review_request`（`_advance` review.requested） | pass → pass | pass → pass | pass → pass | pass → pass |
| 6 | `supervisor_wake` | `advance_accept`（`_advance` accepted） | pass → pass | pass → pass | pass → pass | pass → pass |
| 7 | `supervisor_wake` | `task_activate`（`_task_event`） | pass → pass | pass → pass | pass → pass | pass → pass |
| 8 | `supervisor_wake` | `start_dispatch` | pass → pass | pass → pass | pass → pass | pass → pass |
| 9 | `supervisor_loop` | `reconcile_startup`（`_reconcile_startup`） | pass → pass | pass → pass | pass → pass | pass → pass |
| 10 | `supervisor` | `record_adjudication` | pass → pass | pass → pass | pass → pass | pass → pass |
| 11 | `supervisor` | `converge_guard`（`_converge_guard`） | pass → pass | pass → pass | **RED → GREEN** | pass → pass |
| 12 | `supervisor` | `enforce_convergence_gate` | pass → pass | pass → pass | **RED → GREEN** | pass → pass |
| 13 | `supervisor_adhoc` | `start`（`_claim_write_slot` + `_start_tx`） | **RED → GREEN** | pass → pass | pass → pass | **RED → GREEN** |
| 14 | `supervisor_adhoc` | `readonly_end`（`dispatch(readonly=True)`） | **RED → GREEN** | pass → pass | pass → pass | **RED → GREEN** |
| 15 | `supervisor_adhoc` | `write_finalize`（`_finalize_write_dispatch`） | **RED → GREEN** | pass → pass | pass → pass | **RED → GREEN** |
| 16 | `supervisor_preview` | `custom_dispatch` | pass → pass | pass → pass | pass → pass | pass → pass |
| 17 | `dispatch` | `request_start`（`once` + plan） | pass → pass | pass → pass | pass → pass | pass → pass |
| 18 | `dispatch` | `end`（`once` end） | pass → pass | pass → pass | pass → pass | pass → pass |
| 19 | `dispatch` | `defer`（`_probe_request` no_channel） | pass → pass | pass → pass | pass → pass | pass → pass |
| 20 | `closure` | `confirm`（`settle`） | pass → pass | pass → pass | pass → pass | pass → pass |
| 21 | `drawing` | `register`（`check_file(register=True)`） | pass → pass | pass → pass | pass → pass | pass → pass |
| 22 | `drawing` | `close`（`close_drawing`） | pass → pass | **RED → GREEN** | **RED → GREEN** | pass → pass |
| 23 | `drawing` | `record_waiver`（`record_evidence_waiver`） | pass → pass | **RED → GREEN** | **RED → GREEN** | pass → pass |

- 真实隐藏事实放行入口（`test_hidden_facts_never_unblock`）：`evidence.waived`（`drawing.close_drawing`）、`drawing.reopened`（`dispatch.once`）、`note.closed`（`supervisor_wake._task_event`）、`grant.issued`（`supervisor.record_adjudication`）四项全部先拒零追加、屏障时刻放行。

## 三、生产改动与未改候选

仅改动 r4 R-1 授权的 5 个生产文件 + `tests/test_ledger_time_view.py`；保持既有 CRLF/LF 行尾、单函数上限与全部 r6–r21 契约：

| 文件 | 行数 / 上限 | 行尾 | 改动说明 |
|---|---:|---|---|
| [supervisor_wake.py:231-251](../../../src/codist/supervisor_wake.py#L231-L251) | 400 / 400 | LF | `_poll` 静默/超时回收写链统一在 `self.store.locked()` 内取 `gate_view(lambda: at)`，按 `classify_suffix` 处理物理后缀：隐藏同键 `dispatch.ended` 或相关漂移零追加返回 `in_flight`，不清空 `active`、不增 stall、不写 `ended`、不发 invalid 唤醒包；放行时以 `legacy_stamp(gate_at.isoformat())` 盖章后执行既有预算与 stall 收尾。 |
| [supervisor.py:267-273](../../../src/codist/supervisor.py#L267-L273) · [supervisor.py:379-382](../../../src/codist/supervisor.py#L379-L382) | 400 / 400 | LF | `enforce_convergence_gate` 与 `_converge_guard` 持锁后通过 `classify_suffix` 检测物理后缀中已存在的同目标同码 `task.blocked`：命中时置 `planned_evs=()`、绑定原 `seq` 作为 `active_block_id` 复用已有唤醒包，零追加且不抛冲突。 |
| [supervisor_adhoc.py:208-225](../../../src/codist/supervisor_adhoc.py#L208-L225) · [supervisor_adhoc.py:241-335](../../../src/codist/supervisor_adhoc.py#L241-L335) | 399 / 400 | CRLF | `_finish` 在持锁事务内改用 `store.gate_view(...)` 同步确定门时、可见前缀与盖章；`_authorize`/`_deny` 接受惰性时钟回调，消除生效后 `auth`/`done` 锁外读钟；只读收尾移入 `_with_ledger_lock` 内经 `gate_time` 算时；保留生效前三时点契约、探测回拨 `/clock` 拒绝与仓外 `finalize.json` 防篡改绑定。 |
| [drawing.py:1147-1155](../../../src/codist/drawing.py#L1147-L1155) · [drawing.py:1248](../../../src/codist/drawing.py#L1248) | 1676 / 1676 | CRLF | B-2a：`close_drawing` 将 `close_at = at` 改为 `close_at = gate_at`（消除生效前 `at=None` 二次读钟与门时分裂）；B-2b：`record_evidence_waiver` 改 `gate_at = at or ...` 并用 `classify_suffix` 延后物理后缀中已存在的隐藏同键 `evidence.waived`（零重跑、零追加，同时保留可见篡改场景下的 `E_LEDGER_SCHEMA` 拒绝）。`main` 保持既有 252 行基线。 |
| [ledger_store.py:91](../../../src/codist/ledger_store.py#L91) | 417 / 423 | CRLF | `_approve_waiver` 的 `final_at` 直接取 `event["at"]`，消除生效前锁内二次调用 `utc_now_ms()`。 |
| [test_ledger_time_view.py](../../../tests/test_ledger_time_view.py) | 4871 / — | LF | 建成 8 族 23×4 真实矩阵与 4 项真实隐藏事实放行测试，同步 `_LEDGER_WRITE_SITES`（55 组 / 61 处）；`_LEDGER_TIME_SITES` 保持 99 组 / 100 处零变化。 |

- **未修改候选**：B-3（冷重启双派）按 r3/r4 裁决不在范围，未改 `worker.py` 或 `start_dispatch`；其余 16 个已绿写入口模块均零改动；未改 `tests/test_supervisor_resume.py` 或任何 D-3 迁移债测试文件。

## 四、注册门禁、架构、保护指纹与 D-3 核验说明

- **C-01–C-08**：C-01 沿用真实实施前红测退出 `1`；C-02–C-08 全部退出 `0`，0 skip / 0 expectedFailure。详见 `receipt.md` 与 [gate-results.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/gate-results.json)。
  - **客观基线漂移说明（C-06）**：本轮未触碰 `tests/test_supervisor_resume.py`；该文件在派发前（`2026-12-07 08:34`）已含 67 项测试，故 C-06 实际运行 `Ran 96 tests`（含既有全部 90 项 + 派发前已存在的 6 项），96/96 全绿，0 skip / 0 expectedFailure。
- **架构与行数门**：`codist.arch check arch/ARCH-0001.md` 退出 `0`（[arch-check.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/arch-check.out)）；5 个生产文件行数、行尾及函数上限全部达标（[r4-line-check.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-line-check.out)）。
- **保护对象指纹**：按 `worker._snapshot` 核对派发前 `denylist-before.json` 全部 **1385** 个保护对象（含 965+ 历史保护项），`errors=0`、`diff_count=0`（[protected-comparison.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/protected-comparison.json)）。
- **D-3 四组兼容归因**（[d3-compat-check.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/d3-compat-check.json)）：
  - `wake`：精确 **28** 项（`added=[]`、`missing=[]`）
  - `adhoc`：精确 **2** 项（`added=[]`、`missing=[]`）
  - `closure`：精确 **5** 项（`added=[]`、`missing=[]`；`test_archive_manifest_through_closure` 保持通过）
  - `focused`：**3 + 1** 项（原有 3 项零变化，新增 1 项 `test_orphan_with_envelope (tests.test_supervisor_loop.Reconcile.test_orphan_with_envelope)`）。经核查，该 1 项源于本轮派发前的提交 `7b47672d`（`2026-12-07 03:25`，"Legalize remediation V3 chain and dispatch DRW-0065 T01"）将 `src/codist/worker_runtime.py:20` 的 `_ROUND_LIMITS_S["code"]` 从 `120` 改为 `3600`，导致 `tests/test_supervisor_loop.py:689` 的 `(120.0005, True)` 断言返回 `(120.0005, False)`。两文件均在本轮 5 文件授权写集之外，本轮未改动，特此如实回报督导在重建 bundle 前核定。

本轮未请求宿主评审，未写 Git，未手改账本、注册表、图纸机器块或正式评审报告。
