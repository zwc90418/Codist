STATUS: done

# PR #3 回归修复草稿：activation 接线与 worker 契约夹具

- 工作树：`<repo>`（独立工作树，未触碰主工作树）
- **明确声明：未写 Git、未写督导运行时状态**（仅做只读 `git diff --check` 与 `git status --short` 检查）。
- 入库证据已脱敏并规范化：机器路径统一替换为 `<repo>`，行尾统一 LF 并清理行尾空白；原始控制台日志保留本地、不入库。
- 入库证据已脱敏：机器路径统一替换为 `<repo>`；原始控制台日志保留本地、不入库。

## 1. 红/绿与复验原始证据表

| 编号 | 阶段 | 命令 | 退出码 | 输出路径 | SHA-256 |
|---|---|---|---|---|---|
| 01 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_cli_activate_missing_required_flags` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/01-activation-cli-missing-flags-red.out` | `e29c0fe85bcaed6137503381dcbb9faf25b0bd8bc389c2477b8e39d51e0deb5b` |
| 02 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_validation_and_dry_run_do_not_write` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/02-activation-validation-no-write-red.out` | `f82a6f6a7f3621995bfc7061ad3dd720174fe7b037a7bf127b2b71a35804f584` |
| 03 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_lock_contention_keeps_one_activation` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/03-activation-lock-contention-red.out` | `38e670014aa8e9041c1e53488c33d95e1b97eb0847ab1fd55ca6372adb06ad22` |
| 04 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c2` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/04-budget-c2-red.out` | `edea91e7dc977fa4767a44cde672c5723cb97447e8459ee3cce6e0790a279ea4` |
| 05 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c3` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/05-budget-c3-red.out` | `89d430faf4dfa7c9f5b01351a01377840ea0a12cf238dc3bcd3dea85dc277f0c` |
| 06 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c4` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/06-budget-c4-red.out` | `a7df4c0674e02e0b732449a0af530cabb0ca921db006f3dfad2e8276e4785277` |
| 07 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Events.test_round_limit_defaults_cover_all_worker_types` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/07-events-round-limit-defaults-red.out` | `eddaf89d016b4cd3d0e90c2d554d1a7b18d124939df2d5bd98ae92f1236af109` |
| 08 | red | `python -X utf8 -m unittest -v tests.test_worker_contract.Lifecycle.test_c7` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/08-lifecycle-c7-red.out` | `cbafdf900cf599aaba7e1df49850568da825d0279944980264a073ac8f181409` |
| 09 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_cli_activate_missing_required_flags` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/09-activation-cli-missing-flags-green.out` | `8d16eba53940852b409200e51c3368c5d30487ef45bfb8f04b02368a47e256d9` |
| 10 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_validation_and_dry_run_do_not_write` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/10-activation-validation-no-write-green.out` | `6f0123597ab5fc56bbc576a6487b013fbd3eca4158180e730e601c9d912fb457` |
| 11 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_lock_contention_keeps_one_activation` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/11-activation-lock-contention-green.out` | `ef81df138fb4d0c56fb51ba9317c0c8291dd197f23492b60b7b8a8a6860d5cfe` |
| 12 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c2` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/12-budget-c2-green.out` | `cddd182ea80ac836b834e7f0d394a61563e12eaba4a31b632767263ac2610ee4` |
| 13 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c3` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/13-budget-c3-green.out` | `2c900045ae0e73b22172398e1dbca120c35077257484b0f94ab346e589959e83` |
| 14 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c4` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/14-budget-c4-green.out` | `97d8f5c0f48ce6e752be9c95cce4d20bf5a0aef7f7bf59b30d2b56565f6f5255` |
| 15 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Events.test_round_limit_defaults_cover_all_worker_types` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/15-events-round-limit-defaults-green.out` | `1a24171c82d266b78998c33e51e35b8983721b6c20727ca177be938b992297d2` |
| 16 | green | `python -X utf8 -m unittest -v tests.test_worker_contract.Lifecycle.test_c7` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/16-lifecycle-c7-green.out` | `874b142020522020f06d8565fe4b514b2d79a7a2b0afeeeb925a2a62d7045915` |
| 17 | full | `python -X utf8 -m unittest -v tests.test_worker_contract` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/17-worker-contract-full.out` | `1655227c14df3a4b23cf1b576905d0a778534ba2e395564a54677d6ef0584f9b` |

- `git diff --check`：退出码 0，无空白/格式问题。

## 2. 生产代码改动（`file:line` 与理由）

- `src/codist/activation.py:16`：从 `ledger_core` 导入 `LedgerBusy` 与 `validate_append_at`，供锁前时间戳语法/时区校验与可重试锁冲突透传使用。
- `src/codist/activation.py:73-79`：抽取 `_check_legacy_at(at, now)`，统一 DRW-0064 foundation 激活前的三项校验：
  1. `at` 缺失时抛 `ActivationError("E_FIELD_MISSING", "--at is required before DRW-0064 activation")`（包含 `--at` 标明缺失参数，满足 CLI 缺参诊断且不改 `dispatch.py`）；
  2. 调用 `validate_append_at(at)` 校验 ISO-8601 与时区偏移；
  3. 用可注入时钟 `now` / `clock.utc_now()` 检查 `ledger_time_view.within_future_tolerance`，超限抛 `ActivationError("E_FIELD_OUT_OF_RANGE", ...)`。
- `src/codist/activation.py:98-103`：在 `with store.locked():` 之前恢复锁前纯校验：先校验显式 `at` 语法/时区，再通过只读 `store.verified_events()`（不建 `ledger/` 目录）预判是否已有 DRW-0064 foundation；已有 foundation 却传入显式 `at` 时在锁前拒绝 `E_FIELD_OUT_OF_RANGE`；尚无 foundation 时对 `at`（或 `_planned_at.isoformat()`）执行 `_check_legacy_at`，杜绝参数校验失败时 `store.locked()` 提前创建 `ledger/` 目录。
- `src/codist/activation.py:104-109`：锁内保留 `store.check_explicit_at(at)`、`store.legacy_stamp(_planned_at.isoformat())` 与 `if not store.monotonic_writes(): _check_legacy_at(at, now)` 的重复校验，避免预检与加锁写入之间的并发竞态（TOCTOU）。
- `src/codist/activation.py:119-122`：先 `except LedgerBusy: raise`，再 `except LedgerError as exc: raise ActivationError(exc.code, exc.detail) from exc`，恢复 `LedgerBusy` 可重试锁冲突的类型语义（R6），且未触碰 `ledger_store.py` 全局锁语义。

## 3. 测试夹具改动及为何不削弱断言

- `tests/test_worker_contract.py:1133-1146`（`Events.test_round_limit_defaults_cover_all_worker_types`）：将 `requirements` / `arch` / `management` 保持精确断言 `(120, 0.5)`，将 `code` 更新为操作员已授权的 `(3600, 58.5)`（`(3600 - 90) / 60 = 58.5`）。四类 worker 全部保留精确 `(limit_s, remaining_minutes)` 断言，未放宽覆盖范围。
- `tests/fixtures/worker/budget/cases.json:1-38`：`complete`、`missing_started` 与 `retries` 三组 `code` 用例的 `limit_s` 同步为已授权的 `3600`，`retries` 的 `remaining_minutes` 按真实 `duration_s`（90s / 150s / 105s）重算为 `58.5` / `57.5` / `58.25`；`timeout` 保留显式小预算 `limit_s: 120, duration_s: 150` 供 `Budget.test_c2` 触发超时；`legacy` 保持历史 `120` 不变。
- `tests/test_worker_contract.py:1506-1523`（`Budget.test_c2`）：在当前测试作用域内用 `patch.object(self.runtime, "_ROUND_LIMITS_S", MappingProxyType({**self.runtime._ROUND_LIMITS_S, "code": case["limit_s"]}))` 覆写为显式小预算 `120`，继续以 `spec.timeout_s = 300` 运行 150 秒夹具。原有关于 `outcome == "timeout"`、`duration_s == 150`、`duration_minutes == 2.5`、`limit_s == 120`、`exhausted is True`、`remaining_minutes == 0` 以及 `ended["payload"]` 不含 `budget`/`duration_s` 的全部断言 100% 保留，未丢超时覆盖。
- `tests/test_worker_contract.py:1556-1558`（`Budget.test_c4`）：保留队列等待与 probe 耗时不计入执行时长的断言（`duration_minutes == 1.5`），按 `code` 3600 秒默认值将 `remaining_minutes` 更新为 `58.5`。
- `tests/test_worker_contract.py:2650-2664`（`Lifecycle.test_c7`）：将 `{"dispatch_id": "D-other"}` 与 `{"review_id": "code:D-other"}` 两条冲突 `review.requested` 夹具隔离到各自独立的 `tempfile.TemporaryDirectory()` 副本账本中运行：既避免污染主测试账本导致后续正常 `begin_code_review()` 失败，又分别独立验证两条不匹配记录被 `accept_code` 以 `E_STAGE_SKIP` 拒绝，且对 `{"dispatch_id": "D-other"}` 额外验证 `begin_code_review` 也以 `E_STAGE_SKIP` 严格拒绝。随后主账本上的完整正常评审与验收路径（`begin_code_review` -> 事件内容校验 -> 越权拒绝 -> 幂等重试 -> 多项 `accept_code` 拒绝 -> 最终 `accepted`）全部原样保留，未放宽 `submit.py`。

## 4. 全套 `tests.test_worker_contract` 精确剩余失败标签

运行 182 个用例（`Ran 182 tests in 8.344s`，`FAILED (failures=2, skipped=1)`），仅剩以下 2 条已知 base 既有失败，无新增失败或错误：

1. `tests.test_worker_contract.Activation.test_c5`
2. `tests.test_worker_contract.Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`

## 5. 实际写集与未触碰路径

### 实际写集（全部在允许范围内）
- `src/codist/activation.py`
- `tests/test_worker_contract.py`
- `tests/fixtures/worker/budget/cases.json`
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/01-activation-cli-missing-flags-red.out` .. `41-r3-worker-contract-full.out`（r1 共 17 个 + r2 共 11 个 + r3 共 13 个，合计 41 个原始输出文件）
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/repair-draft.md`

### 明确未触碰路径
- 主工作树（未触碰）
- Git 历史/暂存区/分支（未写 Git）
- `src/codist/submit.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`src/codist/worker_runtime.py`、`src/codist/dispatch.py`
- `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`**/REGISTRY.json`、`reviews/**`
- `run/supervisor/**`、`run/inbox/**`（未写督导运行时状态）
- `report.md`、`receipt.json`、`code-bundle.json`、`task.diff`、`review-*.json`、`blocked.md`

---

## 6. r2 追加修复：activation 锁前读取的轮转竞态（P1 finding）

### 6.1 r2 红/绿与复验原始证据表

| 编号 | 阶段 | 命令 | 退出码 | 输出路径 | SHA-256 |
|---|---|---|---|---|---|
| 18 | r2-red | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_prelock_rotation_transient_rechecks_under_lock` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/18-r2-activation-rotation-transient-red.out` | `a25e2c1a86ccf30628029bc5db7f3d4d30084a8d9f8a7c57342d63daeee1da2b` |
| 19 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_prelock_rotation_transient_rechecks_under_lock` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/19-r2-activation-rotation-transient-green.out` | `397a6cf8037e21310901fe5628b2791910df9af8b370ad2e973208d86f45f75d` |
| 20 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_cli_activate_missing_required_flags` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/20-r2-activation-cli-missing-flags-green.out` | `8d16eba53940852b409200e51c3368c5d30487ef45bfb8f04b02368a47e256d9` |
| 21 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_validation_and_dry_run_do_not_write` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/21-r2-activation-validation-no-write-green.out` | `6f0123597ab5fc56bbc576a6487b013fbd3eca4158180e730e601c9d912fb457` |
| 22 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_lock_contention_keeps_one_activation` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/22-r2-activation-lock-contention-green.out` | `9a65270c43e97991bc3e15d97bf5362898f66c4cba26c99620752b2255786df8` |
| 23 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c2` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/23-r2-budget-c2-green.out` | `c67f08bbd38120e7dacd4febe5eb1ddc1b54d32e7a47902bbc6cab389cd483ac` |
| 24 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c3` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/24-r2-budget-c3-green.out` | `f301d54ff865d3a7439af7096732c696f6616e96c0de21f979bf371b481bc4dd` |
| 25 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c4` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/25-r2-budget-c4-green.out` | `218f769a61215bf5bcfb3e214201eb0ceed60de0fd55a11c2d8ba4f2f273f91e` |
| 26 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Events.test_round_limit_defaults_cover_all_worker_types` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/26-r2-events-round-limit-defaults-green.out` | `ce8ab6950403378590b0f71e13cf693207e3e9cf9b4e3c9e80378c9b9a5e7475` |
| 27 | r2-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Lifecycle.test_c7` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/27-r2-lifecycle-c7-green.out` | `fbb223e4e3715ad3e1e0bb2cacfda83bd82fdf49838df8348d6b39edfad9a78c` |
| 28 | r2-full | `python -X utf8 -m unittest -v tests.test_worker_contract` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/28-r2-worker-contract-full.out` | `91ee787d2ae95f4f5c99cae53bcfb2566a83240a0240919b3e2cee008b643f40` |

- r2 `git diff --check`：退出码 0。

### 6.2 r2 改动明细（`file:line` 与理由）

- `src/codist/activation.py:99-110`：将锁前 `store.verified_events()` 包入局部 `try / except LedgerBusy: raise / except LedgerError: pre_events = None`。当锁前只读遇到 `Ledger.rotate()` 中间窗口抛出的 `LedgerError`（如 `current.jsonl` 暂时缺失报 `E_SEGMENT_TAMPERED`）时，不再于锁前直接冒泡为最终 `ActivationError`，而是降级跳过锁前 foundation 预判，进入 `with store.locked():`（`activation.py:111-125`）交由 `store.check_explicit_at()` / `store.monotonic_writes()` / `store.verified_events()` 的权威锁内路径复验：
  - 若是并发轮转瞬态，加锁后复读看到完整段并正常完成激活（或若写锁仍被占用，由外层 `except LedgerBusy: raise` 正确透传为可重试冲突而非误报篡改）；
  - 若是磁盘真实损坏，锁内 `store.monotonic_writes()` / `store.verified_events()` 仍稳定抛出 `LedgerError("E_SEGMENT_TAMPERED")` 并转成 `ActivationError("E_SEGMENT_TAMPERED")`，不吞掉真实损坏；
  - 若 `ledger/` 目录尚未创建，`store.verified_events()` 仍返回空列表 `[]`（不抛错），因此缺 `--at` / 无效 `at` / 超容差 `at` 仍在锁前纯校验阶段拒绝且不创建 `ledger/` 目录。
- `tests/test_worker_contract.py:1470-1514`：新增 `Activation.test_prelock_rotation_transient_rechecks_under_lock`，覆盖三条路径：(1) 首次锁前 `verified_events()` 抛 `E_SEGMENT_TAMPERED` 轮转瞬态后进入锁内复读并成功写入 `drawing.activated`；(2) 并发持锁期间遇锁前轮转瞬态进入加锁后返回可重试 `LedgerBusy` 而非误报 `E_SEGMENT_TAMPERED`；(3) 真实文件损坏仍由锁内权威读取以 `ActivationError("E_SEGMENT_TAMPERED")` 拒绝。

### 6.3 r2 全套 `tests.test_worker_contract` 精确剩余失败标签

运行 183 个用例（`Ran 183 tests in 9.657s`，`FAILED (failures=2, skipped=1)`），仍仅剩以下 2 条允许保留的已知 base 既有失败：

1. `tests.test_worker_contract.Activation.test_c5`
2. `tests.test_worker_contract.Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`

- **r2 再次确认：未写 Git、未写督导运行时状态、未改 `ledger_store.py` / `ratchet_inputs.py` / 预算夹具 / `submit.py` / `worker_runtime.py`。**

---

## 7. r3 追加修复：消除锁前 foundation 判断竞态（P1）与三项 P2 补强

### 7.1 r3 红/绿与复验原始证据表

| 编号 | 阶段 | 命令 | 退出码 | 输出路径 | SHA-256 |
|---|---|---|---|---|---|
| 29 | r3-red | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_omitted_at_uses_locked_foundation_history` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/29-r3-activation-stale-foundation-red.out` | `94f54093fd10337413e168642dd7d59f901d3029345b75eb29746a9c61bbabc4` |
| 30 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_omitted_at_uses_locked_foundation_history` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/30-r3-activation-stale-foundation-green.out` | `84615daf600aae2c01dd58b8963d699614e1c4506dce9ba4dd621fb17962d317` |
| 31 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_prelock_rotation_transient_rechecks_under_lock` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/31-r3-activation-rotation-transient-green.out` | `397a6cf8037e21310901fe5628b2791910df9af8b370ad2e973208d86f45f75d` |
| 32 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_cli_activate_missing_required_flags` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/32-r3-activation-cli-missing-flags-green.out` | `8d16eba53940852b409200e51c3368c5d30487ef45bfb8f04b02368a47e256d9` |
| 33 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_validation_and_dry_run_do_not_write` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/33-r3-activation-validation-no-write-green.out` | `6f0123597ab5fc56bbc576a6487b013fbd3eca4158180e730e601c9d912fb457` |
| 34 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Activation.test_lock_contention_keeps_one_activation` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/34-r3-activation-lock-contention-green.out` | `b3e194c72944dd87b97f0bcca4ac57af2134c67c364e0a0163198d8c1790deeb` |
| 35 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c2` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/35-r3-budget-c2-green.out` | `c3a37004273178d571a12597353907d766f958d2e0da5c3b82d862a239c5fb87` |
| 36 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c3` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/36-r3-budget-c3-green.out` | `973a74dcbb3aed3bbf5795876d73b44423b0ca8a79b50632ccce27d9fc4ce2f8` |
| 37 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Budget.test_c4` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/37-r3-budget-c4-green.out` | `be91f21aa88c5ee78394b1ea909bc2ccf178fb570f2083519b20172ef2b9c49e` |
| 38 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Events.test_round_limit_defaults_cover_all_worker_types` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/38-r3-events-round-limit-defaults-green.out` | `ce8ab6950403378590b0f71e13cf693207e3e9cf9b4e3c9e80378c9b9a5e7475` |
| 39 | r3-green | `python -X utf8 -m unittest -v tests.test_worker_contract.Lifecycle.test_c7` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/39-r3-lifecycle-c7-green.out` | `f52e1d3d43b40f341d0bc936ab879d1dca8980bc55a8226b3649a6f03ef84f94` |
| 40 | r3-green | `python -X utf8 -m unittest -v tests.test_m10_tolerance` | 0 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/40-r3-m10-tolerance-green.out` | `3e2ff66da8363e2271c2c74019e38354eef3c9358fb8fa2b17598ed712bec185` |
| 41 | r3-full | `python -X utf8 -m unittest -v tests.test_worker_contract` | 1 | `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/41-r3-worker-contract-full.out` | `c5490bf4ea9951a54c40907537939013a39191c50d0d3acf442b60db3b20fdcc` |

- r3 `git diff --check`：退出码 0。

### 7.2 r3 改动明细（`file:line` 与理由）

- **P1（消除锁前 foundation 读取/判断竞态）** — `src/codist/activation.py:98-108`：
  - 彻底删除锁前 `store.verified_events()` 与 `foundation_activated_seq(...)` 读取/判断；
  - 锁前仅保留纯输入校验：`validate_append_at(at)`；传入显式 `at` 时同步执行 `_check_legacy_at(at, now)`（零账本 I/O，保留 `tests/test_m10_tolerance.py` 的锁前超容差拒绝契约）；省略 `at` 且 `not store.dir.exists()` 时用 `_check_legacy_at(...)` 做无写入拒绝（不建 `ledger/` 目录）；
  - 只要 `store.dir` 已存在且省略 `at`，不再做任何锁前账本读，直接进入 `with store.locked():` 由 `store.check_explicit_at()`、`store.monotonic_writes()`、`_check_legacy_at()` 与 `store.verified_events()` 在持锁状态下权威判定。
- **P1 回归测试** — `tests/test_worker_contract.py:1529-1560`（`Activation.test_omitted_at_uses_locked_foundation_history`）：
  - 真实注册 `DRW-0021` rev 1 并追加真实 `DRW-0064` foundation 激活；模拟未持锁 `verified_events()` 返回缺失 foundation 的 `[registered]`，持锁时返回完整历史；省略 `--at` 调用 `activation.activate(...)`，红证据精确命中 `E_FIELD_MISSING`，修复后成功激活并断言所有 `verified_events()` 调用均在持锁下完成。
- **P2-1（真实损坏持锁读取 + current/HEAD 字节不变断言）** — `tests/test_worker_contract.py:1470-1527`（`Activation.test_prelock_rotation_transient_rechecks_under_lock`）：
  - 未持锁读取直接抛 `E_SEGMENT_TAMPERED` 并断言 `all(calls)` 为 `True`（确认零锁前读）；
  - 真实损坏分支记录 `corrupt_calls.append(self.store._owns_lock())`，断言坏字节严格在持锁状态下被读取（`corrupt_calls` 非空且全为 `True`），且拒绝前后 `self.store.path` 与 `self.store.head_path` 字节完全不变。
- **P2-2（`Budget.test_c3` 保留“正常轮 → 耗尽轮 → 下一轮恢复正余额”覆盖）** — `tests/fixtures/worker/budget/cases.json:16-32` 与 `tests/test_worker_contract.py:1617-1628`：
  - `D-retry-1`（正常轮，90s，余额 58.5m）→ `D-retry-2`（耗尽轮，`02:07:00Z`–`03:07:30Z`，3630s > 3600s，余额 0，超时）→ `D-retry-3`（时间顺延至 `03:15:00Z`–`03:20:45Z`，105s，余额恢复 58.25m）；
  - `Budget.test_c3` 同步显式断言 `budget.exhausted` 与 `result.outcome`（`"timeout"` / `"returned"`）。
- **P2-3（`Lifecycle.test_c7` 隔离账本拒绝快照对齐 `isolated_root`）** — `tests/test_worker_contract.py:2604-2619,2757-2761`：
  - `_SubmissionFixture._snapshot(root=None)` 与 `_reject(..., snapshot_root=None)` 支持按指定根路径生成前后快照；`Lifecycle.test_c7` 中两条隔离账本拒绝断言均传入 `snapshot_root=isolated_root`，确保前后快照读取同一个 `isolated_root`。

### 7.3 r3 全套 `tests.test_worker_contract` 精确剩余失败标签

运行 184 个用例（`Ran 184 tests in 11.883s`，`FAILED (failures=2, skipped=1)`），仍仅剩以下 2 条允许保留的已知 base 既有失败：

1. `tests.test_worker_contract.Activation.test_c5`
2. `tests.test_worker_contract.Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`

- **r3 最终确认：未写 Git、未写督导运行时状态、未触碰主工作树，未改 `ledger_store.py` / `ratchet_inputs.py` / `submit.py` / `worker_runtime.py`。**
