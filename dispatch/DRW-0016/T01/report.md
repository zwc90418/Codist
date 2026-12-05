STATUS: done

# DRW-0016 / T01（rev4）施工报告：AC-141 的 command/manual 边界

## 1. 结论

AC-141 的 c1…c5 已落地并有真断言：`closure_model.case_and_manual_policy` 做纯判定，
`prd_schema.check_cases_contract` 接进 `prd check` 的每条 acceptance 遍历，
`tests.test_m5b_checks.ManualPolicy` 五个方法逐字实现 AC-141 `cases[*].cmd` 的方法名。
C-02 / C-03 / C-04 / C-05 全绿；全量套件 **Ran 2592 tests, OK**（exit 0）。

`py -m codist.prd check prd/PRD-0001.md` **按预期红**（exit 2）：真实结果是
**117 条 block / 56 条 AC**，不是派工书预期的 4 条。生产代码没有给存量 PRD 开任何
豁免/降级；最小 PRD 补丁建议见 `propose.md`，留给督导下一轮用新 revision 落实。

独立评审 r1…r7 的 P0/P1/P2 已全部清零，r7 结论 `CONCLUSION: pass`。

## 2. 改了什么

- `src/codist/closure_model.py`
  - `case_and_manual_policy`（`:614`）：c1…c5 纯判定，不读盘。
  - `_two_criteria_findings`（`:501`）：一条 command 两个判据的三种机器可证形式：
    2+ 测试目标、criterion 同时写正反措辞、cases 同 cmd 不同退出码。
  - `_criterion_markers`（`:72`）：先移除否定词组，避免“不通过”误命中“通过”。
  - `_manual_policy_findings`（`:576`）：缺 `why`/`judge`/`due` 逐项拒。
  - `_readonly_violation`（`:439`）+ `_READONLY_CLI`（`:52`）+ `_readonly_findings`
    （`:595`）：只读能力表（allow-list；未登记即拒），强制 `{python} -m` 前缀，
    `--stage` 取最后值并拒绝 argparse 缩写，`drawing registry` 只允许
    `rebuild --check`，`arch rebuild` 只允许 `--dry-run`，`review render` 只允许
    `--check`。
- `src/codist/prd_checks.py`
  - `VERIFY_OPTIONAL["manual"] = ("why","judge","due")`（`:25`）。
  - 在 `_check_acceptance_refs` 每次遍历里调用 `check_cases_contract`（`:357`），
    list/full 都走同一条路径。
- `src/codist/prd_schema.py`
  - `check_cases_contract`（`:189`）：只委托 `closure_model.case_and_manual_policy`，
    没有第二套判据。
- `src/codist/codes.py`
  - `E_AC_UNVERIFIABLE` 的 fix 文案补 manual 三字段与 cases（`:43`）。
- `tests/test_m5b_checks.py`
  - 末尾新增 `class ManualPolicy`（`:1749`），5 个方法名与 AC-141 逐字一致；
    live-path helper 调 `prd.validate_machine`（`:1725`）。既有 8 个类未改断言。
- `tests/support.py`
  - `sample_block(compliant=True)` 给样例 manual 补三字段、把会写仓库/未登记只读的
    command 换成只读命令；黄金向量用 `compliant=False`（`:22`、`:52`、`:83`）。
- 测试夹具与已知红适配：
  - `tests/fixtures/executability/prd.json`、`tests/fixtures/audit/identity/{,delegated/}PRD-0001.md`、
    `tests/fixtures/audit/resign/PRD-0001.md` 补 manual 字段/换只读命令；
  - `tests/test_artifact_closure.py:445,490` 重算确认摘要与 PRD pin；
  - `tests/test_cli_exit.py:98`、`tests/test_contract_e2e.py:378`、
    `tests/test_ledger_busy_real.py:107`、`tests/test_m5_gates.py:33`、
    `tests/test_prd_fail_on.py:138`、`tests/test_plan_segments.py:147` 把“真实 PRD 必绿”
    的断言改成“已知红 + 具体码/点名”，不是任意失败都放行。
- `tests/fixtures/audit/cases-nonportable/`
  - 新增 `README.md` 与 `build_case.py`：反例在运行时用 `drive + ":" + chr(92)` 拼接，
    落盘文件本身可移植（理由见 README；`tests/` 有 portability 扫描）。
- `dispatch/DRW-0016/T01/run/`
  - `01…10` 原始输出与 `gates.log`；最终证据行 `01i–10i` 带退出码/out/sha256。

## 3. 证据表（最终行 `run/gates.log` 的 `01i–10i`）

| # | 命令 | 退出码 | 输出 |
|---|---|---|---|
| 01 | `py -m unittest tests.test_m5b_checks.ManualPolicy -v` | 0 | `run/01-manual-policy.out`（5 tests OK） |
| 02 | `py -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v` | 0 | `run/02-cases.out`（13 tests OK） |
| 03 | `py -m codist.prd check prd/PRD-0001.md` | **2（预期）** | `run/03-prd-check.out`（前 40 行）、`run/03-prd-check.full.out`（完整） |
| 04 | `py -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list` | 0 | `run/04-cases-static.out`（pass） |
| 05 | `py -m unittest discover -s tests -t .` | 0 | `run/05-unittest-all.out`（**Ran 2592 tests, OK**） |
| 06 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | `run/06-drawing.out`（pass） |
| 07 | `py -m codist.plan --check` | 0 | `run/07-plan.out`（与派生结果一致） |
| 08 | `py -m codist.claims check` | 0 | `run/08-claims.out`（空文件，sha256=e3b0…b855） |
| 09 | `py -m codist.drawing registry rebuild --check` | 0 | `run/09-registry.out`（108 条） |
| 10 | `py -m codist.review_debt check` | 0 | `run/10-review-debt.out`（22 条，未清 22 条） |

`gates.log` 里保留了历史行（`01–10`、`03b`、`01f–10f`、`01g–10g`、`01h–10h`）；
代码在每轮评审后又改过，因此旧行的 sha256 不再对应当前 `run/` 文件。最终以
`01i–10i` 为准；每次追加都有 `ANNOTATION` 说明，没有改写旧行。

## 4. 全量套件

```
Ran 2592 tests in 394.652s

OK
```

（`run/05-unittest-all.out`；exit 0。基线 2586，新增 `ManualPolicy` 5 个方法 +
1 个 `test_clean_copy_prd_check_reports_manual_conflict`，总 2592。）

## 5. 评审计数（逐份引用落盘文件）

| 轮次 | 评审文件 | P0 | P1 | P2 | P3 | 结论 |
|---|---|---:|---:|---:|---:|---|
| r1 | `dispatch/DRW-0016/T01/codex-r1.md` | 0 | 3 | 1 | 0 | fail |
| r2 | `dispatch/DRW-0016/T01/codex-r2.md` | 0 | 1 | 3 | 1 | fail |
| r3 | `dispatch/DRW-0016/T01/codex-r3.md` | 0 | 1 | 0 | 0 | fail |
| r4 | `dispatch/DRW-0016/T01/codex-r4.md` | 0 | 1 | 1 | 0 | fail |
| r5 | `dispatch/DRW-0016/T01/codex-r5.md` | 0 | 1 | 1 | 0 | fail |
| r6 | `dispatch/DRW-0016/T01/codex-r6.md` | 0 | 0 | 1 | 0 | fail |
| r7 | `dispatch/DRW-0016/T01/codex-r7.md` | 0 | 0 | 0 | 0 | **pass** |

每轮评审任务书：`review-task-r1.md` … `review-task-r7.md`。评审者均只读、
未跑测试套件。r7 明确写 `CONCLUSION: pass`，P0/P1/P2 全 0。

## 6. 已知冲突（PRD rev31 自身缺口，不是本轮代码失败）

`py -m codist.prd check prd/PRD-0001.md` 真实结果：**117 条 block / 56 条 AC**：

- **30 条 manual AC** 缺 `why`/`judge`/`due` → 90 条 `E_AC_UNVERIFIABLE`；
  派工书点名的 4 条 M6 AC 是 **AC-40 / AC-43 / AC-46 / AC-47**，但实际不止这 4 条。
- **26 条 command AC** 不能证明“单条只读判据” → 27 条：15 条写操作/未登记只读
  （含 AC-42/65 的 `plan --check` 取账本锁、AC-18/21/23 的 `codist.review`、
  AC-26 的 `codist.findings`、AC-41 的 `codist.rules`、AC-13 的
  `codist.supervisor`、AC-06/66 的 rotate、AC-64 的 recover、AC-127 的 init、
  AC-129 的 confirm、AC-130 的 claims init），12 条一条 criterion 同时写正反两面
  （AC-64 同时命中两类）。
- 其余 73 条是既有 `E_AC_UNREACHABLE` warning。

生产门禁没有按 AC/版本/注册状态豁免或降级。`propose.md` 给出 4 条 M6 manual AC
的具体 `why`/`judge`/`due` 建议、其余 26 条 manual 的建议值与“应迁 cases/command”
标注，以及 26 条 command AC 的修法；其中 AC-42/65 建议先把 `plan --check` 改成
不取账本锁的只读读取面。

## 7. 没做 / 留给督导

- **没有改 `prd/`**：117 条 block 需要 PRD 新 revision（rev32）补字段/改 cases，
  由督导落实并重签。补丁建议在 `propose.md`，不是生产代码的豁免。
- **没有改 `drawings/`**：rev4 的 `declarations.created` 已声明
  `tests/fixtures/audit/cases-nonportable/`，本轮只落盘目录；图纸机器块未动。
- **没有做 Git**：未 add/commit/reset/checkout/clean。
- `tests/fixtures/audit/cases-nonportable/build_case.py` 是可独立使用的运行时构造器；
  目前测试没有 import 它（`CasesContract.c4` 自行构造同类反例）。这是“说明性夹具”
  而不是“已消费的 helper”，如督导要它被消费，需要另开任务并补测试。
- 旧 `dispatch/DRW-0016/T01/prompt.md` 的修改是派工方写入，不是本轮 worker 改的；
  旧 `result.md`/`demo_receipt.*` 是 11-08 历史，未改。

## 8. 收尾通知

`report.md` 写完后按派工要求给督导发通知（仅通知，验收依据仍是本文件）。
