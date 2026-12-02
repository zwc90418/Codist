STATUS: done

# DRW-0057 / T18 施工回执：收口证据链修复（41 条隔离门 + 3 条真回归）

- **任务**：`DRW-0057 / T18`（repair，遵循 `dispatch/DRW-0057/T17/investigation.md` 路线 A + staged 只读 Git 视图）
- **独立评审结论**：`dispatch/DRW-0057/T18/astra-r3.md` → `verdict: pass`（`P0: 无 / P1: 无 / P2: 无`；模型 `gpt-6.2-astra`，`effort=high`）
  - R1：`dispatch/DRW-0057/T18/astra-r1.md` → `fail`（P0=0 / P1=1：`_env` 未剥离父进程 Git 路由变量 / P2=2：Git 视图未拒符号链接与 alternates 校验、工作区既有未提交前序任务说明）
  - R2：`dispatch/DRW-0057/T18/astra-r2.md` → `fail`（P0=0 / P1=1：黑名单漏 `GIT_CONFIG`/`GIT_TRACE`/`GIT_TRACE2_*` / P2=1：一刀切拒绝所有嵌套 alternates 误伤合法 shared clone）
  - R3：`dispatch/DRW-0057/T18/astra-r3.md` → `pass`（P0=0 / P1=0 / P2=0）
- **写集遵守**：仅改动合同声明的 7 个文件及 `dispatch/DRW-0057/T18/`；未触碰 `ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/`、`test_isolation.py`、`evidence_waiver.py`、`waiver_*.py`、`closure_debt.py` 与 T04 写集；未执行任何 Git 写操作。

---

## 一、逐条改动与反例映射（改在哪 → 满足哪条 C → 反例杀死哪个变异）

| # | 改在哪 | 满足哪条 C / AC | 反例杀死哪个变异 |
|---|---|---|---|
| 1 | `src/codist/closure.py`：`_run_evidence`（L748）置 `close_evidence=True`；新增 `_is_close_unittest`（L654-659）并在 `_run_command`（L684-685）仅对 `close_evidence=True`、非 `waiver`、`argv[0]==sys.executable`、无 unsupported 选项且入口为 `-m unittest` 跳过 `test_isolation.command`；`_env`（L538-543）全量剥离 `GIT_*` 后仅注入 `GIT_OPTIONAL_LOCKS=0`、`GIT_CONFIG_NOSYSTEM=1`、`GIT_CEILING_DIRECTORIES`。 | C-44（AC-222/c2）、C-47（EP-15 / W-15）、41 条 `E_TEST_ISOLATION` 收口证据路径 | `tests/test_closure_evidence_boundary.py`：`test_close_evidence_unwrapped` 杀死“收口证据仍被二次包进 `test_isolation`”、“普通 `state={}` 也被放行”、“unsupported Python 选项绕过隔离”、“staged 漂移检查失效”；`test_isolation_denial_still_enforced`（W-15 negative）杀死“隔离门被整体放行（读真实 `ledger/current.jsonl` 与非 Python 子进程 `git` 仍报 exit 42 `E_TEST_ISOLATION`）”；`tests/test_m10_runtime.py::test_close_evidence_uses_staged_unwrapped_while_ordinary_stays_isolated` 锁定同命令在普通路径与收口路径的边界差异。 |
| 2 | `src/codist/closure.py`：新增 `_unprotect_git_view`（L1077-1082）、`_real_git_path`（L1083-1088）、`_valid_alternates`（L1089-1102）、`_stage_git_view`（L1103-1157），并在 `_collect`（L1167-1185）建 staged 后调用、于 `finally` 解锁清理。通过 `objects/info/alternates` 借用对象库（不复制 `.git` 对象）、支持 `.git` 目录 / `gitdir:` / `commondir`、过滤 loose 与 packed `refs/replace/`、Windows 用 `0o444` + `icacls /deny *S-1-1-0:(OI)(CI)(WD,AD,WEA,WA,DC,DE)`、POSIX 用 `0o444`/`0o555`、不进 `before_files` 输入身份。 | C-47、C-48（`tests.test_m10_debt` / AC-223/c1..c4 / T03 C-10..C-13） | `tests/test_closure_evidence_boundary.py::test_staged_git_view_read_only` 杀死“复制整个 `.git/objects`”、“`.git` 混入 `before_files` 快照”、“packed/loose `refs/replace/` 篡改冻结对象”、“linked worktree `gitdir:+commondir` 失效”、“向 staged `.git` 写 `index`/`refs`/`replace`/`objects` 可成功”、“父进程 `GIT_DIR`/`GIT_INDEX_FILE`/`GIT_WORK_TREE`/`GIT_CONFIG`/`GIT_TRACE`/`GIT_TRACE2_EVENT` 绕过 staged 写入真实仓库”；`tests/test_m10_debt.py::test_staged_git_view_reads_frozen_anchor_and_rejects_writes` 与 `test_staged_git_view_validates_alternates_and_rejects_links` 杀死“缺冻结对象回退 live 表”、“缺失/引号/多级级联 alternates 或 `.git/objects` junction 被放行”、“合法单跳 shared-clone alternates 被误拒”。 |
| 3 | `src/codist/closure.py`：新增 `_confirm_matches`（L1264-1267）并用于 `confirm`（L1443）已有 `milestone.closed` 判重：当前 `decision@2` digest 精确匹配直接幂等；仅当无 M10 豁免（`waived`）/ R1 例外（`ratchet_exceptions`）/ 门禁裁决（`adjudicated`）时兼容历史 `legacy` digest 幂等，含 M10 新增决策面时仍追加 `decision@2` 事件，旧事件永不改写。 | C-43（AC-222/c1）、回归 `tests.test_m10_waiver`（AC-211） | `tests/test_m10_runtime.py::test_digest_reproducible` 杀死“历史 `legacy` digest 重放追加第二条事件或改写旧投影”以及“输入真变更时不追加新事件”；`tests/test_m10_waiver.py::test_report_has_three_columns` 杀死“存在豁免/R1 例外时 `legacy` digest 误报幂等而不落 `decision@2` 事件”。 |
| 4 | `src/codist/closure.py`：`main`（L1479）、`check`（L1364）、`confirm`（L1422, L1437）对显式传入的 `--now` 保留其声明偏移日历日（`args.now.isoformat()` + `arch_impact.clock_arg(now).date()`），缺省 `--now` 仍用 `arch_impact.now_iso`/`verdict_day`；核实 `check_debt_tables`（L783-795）已将 `arch_model.check_completeness(..., allow_planned_on_disk=False)` 的 `block` 结果直接写入 `findings`。 | C-49（`tests.test_gate_decoupling` / T05 C-19 / T08 C-32） | **实测根因记录**：原调查将 `DebtDue.test_c3`（L444，失败于 L493/L506）误看成 `LegacyAndPlanned.test_c3`（L751，原本即绿）；真实故障为 `-05:00` 主机上 `arch_impact.now_iso`/`verdict_day` 把 `--now 2026-11-22T12:00:00+08:00` 折算为 `2026-11-21`，导致 `M8@2026-11-21` 与 `RUN-DEBT 2026-11-21` 误退 0。修复后未改任何既有断言，`DebtDue.test_c3` 与 `LegacyAndPlanned.test_c3` 全绿；新增 `tests/test_gate_decoupling.py::test_closure_explicit_now_offset_and_arch_completeness_seam` 同时锁定跨时区显式 `--now` 逾期判定与 `E_ARCH_MODULE_UNMAPPED` 进 `findings` 接缝。 |
| 5 | `src/codist/doctor.py`：`_review_check`（L179）在诊断详情中加入 `candidates=<去重保序候选通道名或 none>`，保留既有 `fix` 与 TLS 诊断后缀。 | C-50（AC-218/c1 / DRW-0048 T04 C-01 / DRW-0054 T02 C-02）、C-46（AC-222/c4） | `tests/test_m10_preflight.py::test_preflight_reports_each_item`（保留原 `"codex"` hint 未改）与新增 `test_review_model_failure_lists_candidate_channels` 杀死“失败详情丢失候选通道名”；`tests/test_m10_runtime.py::test_tls_diagnosed_not_fixed` 验证 TLS 诊断与零凭据泄露不受影响。 |

---

## 二、12 项自证命令与实测结果（最终代码 R2 修复后实跑）

环境：`PYTHONPATH=src`（与本仓入口一致）。

| # | 编号 | 命令 | 退出码 | 关键输出 |
|---|---|---|---:|---|
| 1 | C-43 | `py -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible` | 0 | `OK` |
| 2 | C-44 | `py -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_test_isolation_gate` | 0 | `OK` |
| 3 | C-45 | `py -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_close_packet_not_hardcoded` | 0 | `OK` |
| 4 | C-46 | `py -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_tls_diagnosed_not_fixed` | 0 | `OK` |
| 5 | C-47 | `py -X utf8 -m unittest tests.test_closure_evidence_boundary` | 0 | `OK`（3 tests：unwrapped / staged git read-only + env strip / isolation denial） |
| 6 | C-48 | `py -X utf8 -m unittest tests.test_m10_debt` | 0 | `Ran 25 tests in 43.151s` / `OK` |
| 7 | C-49 | `py -X utf8 -m unittest tests.test_gate_decoupling` | 0 | `OK`（含 `DebtDue.test_c3`、`LegacyAndPlanned.test_c3` 与新增接缝用例） |
| 8 | C-50 | `py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item` | 0 | `OK`（全量 `tests.test_m10_preflight` 29 tests 亦已跑绿） |
| 9 | 回归 | `py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_adjudication` | 0 | `Ran 15 tests in 73.975s` / `OK` |
| 10 | 图纸门 | `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | 0 | `pass` |
| 11 | 架构门 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | `arch.line_limit: 400` / `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准` |
| 12 | 棘轮余量 | `py -X utf8 -m codist.arch headroom` | 0 | `src/codist/closure.py: 1499 (remaining: 1, default_remaining: 200)`；`src/codist/doctor.py: 1380 (remaining: 0, default_remaining: 200)`；写集内无负剩余 |

---

## 三、写集行数表

| 文件 | 变更前 | 变更后 | 净变化 | 合同上限 / 棘轮余量 |
|---|---:|---:|---:|---|
| `src/codist/closure.py` | 1500 | 1499 | -1 | 合同 ≤ 1560；棘轮 1500（`remaining: 1`） |
| `src/codist/doctor.py` | 1380 | 1380 | 0 | 合同净增 ≤ 8；棘轮 1380（`remaining: 0`） |
| `tests/test_closure_evidence_boundary.py` | 新建 | 187 | +187 | ≤ 200 |
| `tests/test_m10_runtime.py` | 379 | 397 | +18 | 仅增接缝用例，未改既有断言 |
| `tests/test_m10_debt.py` | 649 | 711 | +62 | 仅增 staged Git 视图正反例，未改既有断言 |
| `tests/test_gate_decoupling.py` | 916 | 958 | +42 | 仅增接缝用例，未改 `DebtDue.test_c3` 期望 |
| `tests/test_m10_preflight.py` | 618 | 632 | +14 | 仅增接缝断言，未改 `"codex"` hint |
