# DRW-0057 / T18 独立代码评审委托（R1，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

## 评审范围（T18 写集，共 7 个文件）

请逐一阅读并严格审查以下文件及本轮具体改动点：

1. `src/codist/closure.py`（1496 行，棘轮上限 1500，余量 4）：
   - `_env`（L538-541）：为证据子进程环境注入 `GIT_OPTIONAL_LOCKS=0`。
   - `_is_close_unittest`（L652-657）、`_run_command`（L684-685）、`_run_evidence`（L746-763）：仅在 `_run_evidence` 置 `close_evidence=True`；仅当 `state.get("close_evidence")`、非 `waiver` 且命令为受支持选项的 `{python} -m unittest ...` 时跳过 `test_isolation.command`；普通 `_run_command`、写命令、unsupported Python 选项、`waiver` 路径、`drawing check --stage full` 均维持原隔离逻辑。
   - `_unprotect_git_view` / `_stage_git_view`（L1072-1134）与 `_collect`（L1135-1162）：在 staged 树构建只读 Git 视图（解析 `.git` 目录与 `gitdir:` 指针及 `commondir`，通过 `objects/info/alternates` 借用对象库而不复制对象、复制 `HEAD`/最小 `config`/过滤 `refs/replace/` 后的 `packed-refs`/跳过 `replace` 与 `*.lock` 及符号链接的 `refs/`，Windows 用 `chmod 0o444` + `icacls /deny *S-1-1-0:(OI)(CI)(WD,AD,WEA,WA,DC,DE)`，POSIX 用 `0o444`/`0o555`）；`.git` 不进入 `before_files` 与输入身份；`finally` 中调用 `_unprotect_git_view` 保障临时目录安全清理。
   - `_confirm_matches`（L1247-1250）与 `confirm`（L1445-1452）：历史 `legacy` 摘要幂等兼容；当当前存在 M10 豁免 / R1 棘轮例外 / 门禁裁决时，`legacy` 摘要只用于 `check` 解释而不误判 `confirm` 幂等（保留 `tests/test_m10_waiver.py:1132` 契约）；无这些 M10 新增决策面时，`legacy` 摘要判定 `confirm` 幂等、不追加第二条 `milestone.closed`、不重写旧投影（满足 `tests/test_m10_runtime.py:62-73`）。
   - `check`（L1363-1373）、`confirm`（L1416-1455）、`main`（L1462-1486）：保留显式 `--now` 的时区偏移日历日（`args.now.isoformat()` + `arch_impact.clock_arg(now).date()`），修复 `tests.test_gate_decoupling.DebtDue.test_c3` 在非 `+08:00` 主机时区下因 `verdict_day` 转本地时区而误判 `M8@2026-11-21` / `RUN-DEBT 2026-11-21` 未逾期（0 != 2）的跨时区确定性回归（R22）；同时 `check_debt_tables`（L783-795）仍保留 `arch_model.check_completeness(..., allow_planned_on_disk=False)` 进入 `findings`。
2. `src/codist/doctor.py`（1380 行，净增 0）：
   - `_review_check`（L174-182）：失败详情包含 `candidates=<去重保序候选通道名>`，保住 AC-218/c1 的可执行诊断。
3. `tests/test_closure_evidence_boundary.py`（新建，193 行，≤ 200）：
   - `ClosureEvidenceBoundary.test_close_evidence_unwrapped`
   - `ClosureEvidenceBoundary.test_staged_git_view_read_only`
   - `ClosureEvidenceBoundary.test_isolation_denial_still_enforced`
4. `tests/test_m10_runtime.py`（只新增接缝测试 `test_close_evidence_uses_staged_unwrapped_while_ordinary_stays_isolated`，未改既有断言）。
5. `tests/test_m10_debt.py`（只新增 `test_staged_git_view_reads_frozen_anchor_and_rejects_writes`，未改既有 T03 断言）。
6. `tests/test_gate_decoupling.py`（只新增 `test_closure_explicit_now_offset_and_arch_completeness_seam`，未改 `DebtDue.test_c3` 与 `LegacyAndPlanned.test_c3` 既有断言）。
7. `tests/test_m10_preflight.py`（只新增 `test_review_model_failure_lists_candidate_channels`，未改 `"codex"` hint）。

对照基准：
- `dispatch/DRW-0057/T17/investigation.md`（独立调查裁定）
- `drawings/DRW-0057.md`（T18 施工合同与 EP-15 / W-15）
- `src/codist/test_isolation.py`（未修改，供核对边界）

## 重点追问清单（必须逐条正面回答）

1. **隔离门有没有被整体放行？**
   - `_is_close_unittest` 是否严格限定为 `state.get("close_evidence")` 且非 `waiver` 且 `argv[0] == sys.executable` 且 `test_isolation._entrypoint` 无不支持选项且 `entry[:2] == ["-m", "unittest"]`？
   - 普通 `_run_command(..., state={})`、带不支持选项的 Python 命令、`waiver=True` 路径、写命令（`_needs_isolation_for_execution`）与 `drawing check --stage full`、以及 `check_align_retires` / `run_cases` 是否仍保持原有隔离语义？
   - 收口证据是否仍在 `staged` 副本上以 `cwd=staged` 执行，且 `check_identity()` 与 `_collect` 复扫漂移检查（`E_HEAD_MISMATCH`）未受削弱？是否存在真实工作树正本泄漏风险？
2. **staged Git 视图是否真的只读？**
   - `_stage_git_view` 是否真正避免复制 `.git/objects`（用 `objects/info/alternates`）且把 `.git` 排除在 `before_files` / 输入身份之外？
   - 是否能处理 `.git` 目录、`gitdir:` 指针、linked worktree 的 `commondir`？
   - 是否在 Windows（`chmod 0o444` + `icacls /deny`）和 POSIX（`0o444`/`0o555`）上均真正拒绝写入 `index`、`refs/`、`refs/replace/`、`objects/`？是否存在绕过（如 `alternates` 路径注入、`packed-refs` 里的 `refs/replace/`、符号链接逃逸、`gitdir:` 相对路径或异常退出时残留不可删目录）？
   - `GIT_OPTIONAL_LOCKS=0` 是否对所有证据命令生效且不影响临时夹具中的显式 `git init`/`add`/`commit-tree`？
3. **digest 幂等语义是否既保 AC-222/c1 又保 AC-211（T11）？**
   - `_confirm_matches` 在「纯历史无 M10 豁免/R1 例外/门禁裁决」与「含 M10 豁免/R1 例外/门禁裁决」两种场景下是否正确区分？是否存在输入已变却误判幂等、或未变却重复追加的风险？
4. **`DebtDue.test_c3` 真实根因与跨时区确定性修复是否完备？**
   - 本轮调查发现 `LegacyAndPlanned.test_c3`（ARCH 完备性）原本即绿、实际失败的是 `DebtDue.test_c3`（L493 `M8@2026-11-21` 与 L506 `RUN-DEBT 2026-11-21` 在 `-05:00` 主机上被 `arch_impact.now_iso`/`verdict_day` 折算为 `2026-11-21`）。`closure.py` 保留显式 `--now` 偏移日历日的改动是否与 `confirm` 锁内跨日检查、缺省 `--now` 行为、以及既有测试完全一致？是否存在隐藏回归？
5. **preflight 诊断文案（`doctor._review_check`）是否保住可执行 fix 且无敏感信息泄露？**
   - 失败与成功路径、`groups` 为空、多通道去重保序、`UnknownIssuer` / TLS 诊断后缀组合后是否均正确且不泄露凭据？
6. **测试真实性与契约遵守**：
   - `tests/test_closure_evidence_boundary.py` 的三条用例名是否与 EP-15 / W-15 逐字一致？是否均为真实执行（非空洞 mock）？
   - 是否严格遵守写集与禁区（未修改 `test_isolation.py`、`closure_debt.py`、`evidence_waiver.py`、`ledger/`、`prd/`、`drawings/`、`arch/` 等，未削弱任何既有断言）？

## 输出格式要求

请严格输出：
- 首段给出明确结论：`verdict: pass` 或 `verdict: fail`（仅在零 P0 且零 P1、且无阻断级 P2 时给 `pass`）。
- 逐条回答上述 6 个重点追问。
- 按 `P0` / `P1` / `P2` 列出所有发现（每条给精确 `file:line`、复现路径与修复建议；无则写 `无`）。
