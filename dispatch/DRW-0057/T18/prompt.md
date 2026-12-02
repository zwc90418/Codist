# DRW-0057 / T18 施工合同：收口证据链修复（41 条隔离门 + 3 条真回归）

你是本仓施工 worker。本轮只做 **收口证据路径与三条回归**；写集见 §1，不碰 PRD/图纸/ARCH/账本，不 Git。
裁定来源：`dispatch/DRW-0057/T17/investigation.md`（独立调查，逐条照做，不要另起方案）。

## 0. 先读

1. `dispatch/DRW-0057/T17/investigation.md` —— **本轮施工清单**，五条任务与"不要选 B/C"的理由都在里面。
2. 现行实现：`src/codist/closure.py` 的 `_run_command`(`:654`)、`_run_evidence`(`:741`)、`_collect`(`:1060` 附近)、`confirm`(`:1393` 附近)、`check_debt_tables`(`:767` 附近)；`src/codist/test_isolation.py`；`src/codist/doctor.py:174-182`；`src/codist/closure_debt.py:51-59`（`git --no-replace-objects show`）。
3. 失败清单：`run/m11/close-check-m10a-1.log`（63 缺口；41 条 `E_TEST_ISOLATION`）。

## 1. 写集与行数

| 文件 | 现状 | 上限 |
|---|---:|---:|
| `src/codist/closure.py` | 1500 | ≤ 1560（净增 ≤ 60） |
| `src/codist/doctor.py` | 见实测 | 净增 ≤ 8 |
| `tests/test_closure_evidence_boundary.py` | 新建 | ≤ 200 |
| `tests/test_m10_runtime.py` | 见实测 | 只加接缝断言 |
| `tests/test_m10_debt.py` | 649 | 只加 staged Git 视图正反例 |
| `tests/test_gate_decoupling.py` | 见实测 | **只许新增**接缝测试 |
| `tests/test_m10_preflight.py` | 见实测 | **只许新增**接缝断言 |

**不许动**：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/`、`src/codist/test_isolation.py`、`src/codist/evidence_waiver.py`、`src/codist/waiver_*.py`、`src/codist/closure_debt.py`、T04 的写集（`LICENSE`/`CHANGELOG`/`README.md`/`docs/teaching/**`/`docs/PROGRESS.md`/`docs/TODO.md`/`.gitignore`/`manager plan_*`/`tests/support.py`/`tests/test_plan_segments.py`/`tests/test_m10_hygiene.py`）。

## 2. 五件事（按顺序做）

### 2.1 收口证据不套隔离 bootstrap（路线 A）

- `_run_evidence()` 的 `state` 加 `close_evidence=True`。
- `_run_command` 里：**仅当** `state.get("close_evidence")` 且命令是 `{python} -m unittest ...` 时，不调用 `test_isolation.command()`；其余（普通 `_run_command`、会写树的命令、`drawing check` 的写隔离）**一律保持现状**。
- 仍然 `cwd=staged`，仍然调用 `check_identity()` 与 `_collect` 的输入漂移检查。
- 理由写进注释：收口证据跑在 staged 副本上，再把证据命令二次包进隔离 bootstrap 是接线遗漏；AC-222/c2 由显式隔离测试自证。

### 2.2 staged 只读 Git 视图

- 在 `_collect` 建 staged 之后调用 `_stage_git_view(root, staged)`：解析 `.git`（含 `gitdir:` 指针），在 staged 下建**只读视图**（`objects` / `packed-refs` / `refs` / `HEAD` / 必要 `config`），
- 证据环境加 `GIT_OPTIONAL_LOCKS=0`；
- **不把 `.git` 计入 `before_files`/输入身份**，**不复制整个 `.git`**，禁止写 refs/index/replace（用测试证明写不进去）。

### 2.3 digest 幂等（AC-222/c1）

`confirm` 里"已有 close 事件"的判据从 `existing.payload.evidence_digest == digest` 改为 `_matches(data, existing.payload.evidence_digest)`（复用 `historical_digest_basis` 的 legacy 兼容）；旧事件不重写。

### 2.4 ARCH 完备性负例接缝（T05/C-19、T08/C-32）

`tests.test_gate_decoupling.DebtDue.test_c3` 现在 `0 != 2`：closure 必须重新让「已登记 ARCH 但源码落盘未映射」进入 findings（`arch_model.check_completeness(..., allow_planned_on_disk=False)` 的结果进 `findings`，而不是只被 `closure_debt` 消费）。**不许把期望 2 改成 0。**

### 2.5 preflight 诊断文案（AC-218/c1）

`doctor` 的 review-model 失败详情要带候选通道名（例如 `candidates=codex`），保住"可执行 fix"；**不许把测试里的 `codex` hint 改成 `code`**。

## 3. 必须写的新测试

`tests/test_closure_evidence_boundary.py`，类 `ClosureEvidenceBoundary`，至少三条：
1. `test_close_evidence_unwrapped`：`_run_command({"cmd": "{python} -m unittest ..."}, root, {"close_evidence": True})` 的 argv 未被 `test_isolation.command` 改写；同一命令在 `state={}` 下仍被改写（普通路径不变）。
2. `test_staged_git_view_read_only`：staged 根能从只读视图读到冻结对象（模拟 `git --no-replace-objects show <rev>:<path>`），且写 refs/index 被拒。
3. `test_isolation_denial_still_enforced`：普通 `_run_command`（无 close_evidence）对"读 `ledger/` 正本"或非 Python 子进程仍报 `E_TEST_ISOLATION`（exit 42）。

（EP-15 的 invoke 就是 `{python} -m unittest tests.test_closure_evidence_boundary`，W-15 的 negative 指向第 3 条方法名，逐字别改。）

## 4. 必须自证（命令 + 退出码 + 关键输出贴进 report）

1. C-43 `tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible` → 0
2. C-44 `tests.test_m10_runtime.RuntimeDefects.test_test_isolation_gate` → 0
3. C-45 `tests.test_m10_runtime.RuntimeDefects.test_close_packet_not_hardcoded` → 0
4. C-46 `tests.test_m10_runtime.RuntimeDefects.test_tls_diagnosed_not_fixed` → 0
5. C-47 `tests.test_closure_evidence_boundary` → 0
6. C-48 `tests.test_m10_debt` → 0
7. C-49 `tests.test_gate_decoupling` → 0
8. C-50 `tests.test_m10_preflight.Preflight.test_preflight_reports_each_item` → 0
9. 回归 `tests.test_m10_waiver tests.test_m10_adjudication` → 0
10. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
11. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 0
12. `py -X utf8 -m codist.arch headroom` → 写集内无负剩余

## 5. 停止线

- 需要改隔离门本身的 deny 规则、或复制整个 `.git` 进快照 → 停手（那是路线 B，已被调查否掉）。
- 需要改既有断言（`test_gate_decoupling` 的 2、`test_m10_runtime` 的旧事件断言、`test_m10_preflight` 的 codex hint）→ 停手。
- 写集外文件 → 停手。
- 其余不许停：红了就修实现，直到 12 条命令全绿再写回执。

## 6. 评审与回执

- `dispatch/DRW-0057/T18/review-task-r1.md`（只读、不跑测试套件、重点问"隔离门有没有被整体放行"与"git 视图是否真的只读"），自己发起：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T18/review-task-r1.md --out dispatch/DRW-0057/T18/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `blocked.md`；P0/P1 修完再复审到 pass。
- 回执 `dispatch/DRW-0057/T18/report.md`：首行 `STATUS: done`；逐条"改在哪 → 满足哪条 C → 反例杀死哪个变异"；贴 12 条命令与行数表。
