# DRW-0016 / T01 收据（rev4 / AC-141：command 与 manual 边界）

> 本文件是 `drawings/DRW-0016.md` T01 D-07 要求的收据。所有命令都在 `F:\codist`、
> `PYTHONPATH=src`、`PYTHONIOENCODING=utf-8` 下实跑；原始输出与退出码在
> `run/01…10` 与 `run/gates.log`（最终行 `01i–10i`）。旧 11-08 收据是历史，已被本文件取代。

## 1. 逐条改动 → file:line → 依据

| # | 改动 | file:line | 依据 |
|---|---|---|---|
| 1 | 新增 AC-141 纯判定 `case_and_manual_policy`（c1…c5） | `src/codist/closure_model.py:614` | REQ-115 最后一句、AC-141 c1…c5、D-02 |
| 2 | c1：一条 command 两个判据（2+ 测试目标 / 正反措辞；cases 同 cmd 不同退出码） | `src/codist/closure_model.py:501` | AC-141/c1 |
| 3 | c2–c3：manual 缺 `why` / `judge` / `due` 逐项拒 | `src/codist/closure_model.py:576` | AC-141/c2、c3、D-02 |
| 4 | c4：`command` 只读能力表（allow-list）+ argparse 缩写拒绝 + `{python} -m` 前缀 | `src/codist/closure_model.py:52`、`:439`、`:595` | AC-141/c4、REQ-115 |
| 5 | 正/反措辞判定（先移除否定词组，避免“不通过”误命中“通过”） | `src/codist/closure_model.py:72` | AC-141/c1、评审 r2 P2-1 |
| 6 | `VERIFY_OPTIONAL["manual"] = why/judge/due` | `src/codist/prd_checks.py:25` | REQ-115、AC-141/c2–c5 |
| 7 | 把判定接进 `prd check` 的每条 acceptance 遍历 | `src/codist/prd_checks.py:357` | REQ-115、D-03、评审 ② |
| 8 | `prd_schema.check_cases_contract`（只委托 closure_model，不另造判据） | `src/codist/prd_schema.py:189` | D-03、AC-141 |
| 9 | `E_AC_UNVERIFIABLE` 的 fix 文案补 manual 三字段/cases | `src/codist/codes.py:43` | R4 码表、AC-141 |
| 10 | 新增 `ManualPolicy` 5 个方法（名称逐字） | `tests/test_m5b_checks.py:1749` | AC-141 `cases[*].cmd`、D-08 |
| 11 | live-path helper：`prd.validate_machine(stage="list")` | `tests/test_m5b_checks.py:1725` | 评审 ②（不能只在测试里调） |
| 12 | `sample_block(compliant=True)` 补 manual 三字段/只读命令；黄金向量用 `compliant=False` | `tests/support.py:22`、`:52`、`:83` | REQ-115、评审 r1 P2 |
| 13 | 已知红测试适配（真实 PRD 断言 exit 2 + 具体码/消息） | `tests/test_cli_exit.py:98`、`tests/test_contract_e2e.py:378`、`tests/test_ledger_busy_real.py:107`、`tests/test_m5_gates.py:33`、`tests/test_prd_fail_on.py:138` | 已知冲突（见 §4） |
| 14 | 夹具补 manual 字段 / 换只读命令 / 修 pin | `tests/fixtures/executability/prd.json`、`tests/fixtures/audit/identity/{,delegated/}PRD-0001.md`、`tests/fixtures/audit/resign/PRD-0001.md`、`tests/test_artifact_closure.py:445,490` | 已知冲突、夹具合规 |
| 15 | `cases-nonportable` 说明 + 运行时构造器 | `tests/fixtures/audit/cases-nonportable/README.md`、`build_case.py:17` | rev4 `declarations.created`、AC-139/c4 |
| 16 | 计划分段夹具的 `plan --check` 已知冲突单列断言 | `tests/test_plan_segments.py:147` | 评审 r6 P2（plan 取锁） |

## 2. ManualPolicy 五个方法名与各自断言

| 方法（逐字） | 断言 |
|---|---|
| `test_two_criteria_rejected` | ① 单条 command 的 criterion 点名两个测试目标 → `E_AC_UNVERIFIABLE`、路径 `/acceptance/0/verify/cmd`、点名两个目标；② 只点名一个入口但 criterion 同时写“合法输入通过；非法输入被拒” → 同样拒；③ 单一否定/单一肯定（“输入校验不通过时拒绝”“合法输入通过”“非法输入被拒”）→ 通过；④ `cases` 中同一条 `cmd` 同时 expect 0 与非 0 → 拒并点名 c1/c2 |
| `test_missing_why_rejected` | manual 有 judge/due、缺 why → 唯一 finding 路径 `/acceptance/0/verify/why`，消息点名 AC-141 与 why；live path 同码同路径 |
| `test_missing_judge_or_due_rejected` | 缺 judge → 仅 `/judge`；缺 judge+due → 两条路径各自点名；live path 同集合 |
| `test_single_readonly_command_accepted` | `codist.ledger verify --full` 通过；`codist.ledger rotate --force` 拒并点名 rotate/只读；另拒 `codist plan`、`codist.plan --check`、`--stage list --stage=full`、`--stage=full`、`--sta=full`、`--stage list --sta=full`、`registry rebuild`、`registry bogus`、`arch rebuild`、`arch diff`、`flow inbox`、`{python} -c … -m codist.doctor`、`review check`、`findings`、`rules`、`sources baseline --wr`、`review_placeholder wake`、`dsh_bridge new`；正例 `registry rebuild --check`、`arch rebuild --dry-run`、`--stage=full --stage list`、统一入口 `--stage list` 通过；arch 拒绝消息断言“缺 --dry-run” |
| `test_complete_manual_accepted` | why/judge/due + steps 齐全 → 纯判定与 live path 都无 finding（证明三字段是 manual 可选字段，不被 `E_FIELD_UNKNOWN` 拒） |

> 既有 8 个类（`StepIntent`、`ComponentReqRefs`、`DeliverableIndex`、`CreatedCoverage`、
> `TechSubset`、`WiringReachability`、`Triggers`、`Legacy`）未改断言；`ManualPolicy`
> 追加在文件末尾，import 只加 `case_and_manual_policy`。

## 3. 证据命令、退出码与原始输出

最终行在 `run/gates.log` 的 `01i–10i`（每条带 `exit=`、`out=`、64 位 `sha256=`、`cmd=`）。

| # | 命令 | 退出码 | 原始输出 |
|---|---|---|---|
| 01 | `py -m unittest tests.test_m5b_checks.ManualPolicy -v` | 0 | `run/01-manual-policy.out`（Ran 5 tests, OK） |
| 02 | `py -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v` | 0 | `run/02-cases.out`（Ran 13 tests, OK） |
| 03 | `py -m codist.prd check prd/PRD-0001.md` | **2（预期）** | `run/03-prd-check.out`（前 40 行）、`run/03-prd-check.full.out`（完整；117 block + 73 warn） |
| 04 | `py -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list` | 0 | `run/04-cases-static.out`（pass） |
| 05 | `py -m unittest discover -s tests -t .` | 0 | `run/05-unittest-all.out`（Ran 2592 tests, OK） |
| 06 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | `run/06-drawing.out`（pass） |
| 07 | `py -m codist.plan --check` | 0 | `run/07-plan.out`（与派生结果一致） |
| 08 | `py -m codist.claims check` | 0 | `run/08-claims.out`（空文件；sha256=e3b0…b855） |
| 09 | `py -m codist.drawing registry rebuild --check` | 0 | `run/09-registry.out`（与账本一致：108 条） |
| 10 | `py -m codist.review_debt check` | 0 | `run/10-review-debt.out`（22 条，未清 22 条） |

## 4. 已知冲突（PRD rev31 自身缺口，留给督导下一轮）

`prd check` 的真实结果是 **117 条 block / 56 条 AC**（不是派工书预期的 4 条）：

- **30 条 manual AC** 缺 `why`/`judge`/`due` → 90 条；
- **26 条 command AC** 不能证明“单条只读判据” → 27 条（AC-64 同时命中“写操作”和
  “两个判据”）；
- 其余 73 条是既有 `E_AC_UNREACHABLE` warning。

4 条 M6 manual AC 是 AC-40 / AC-43 / AC-46 / AC-47；其余 26 条 manual 与 26 条
command 的完整清单、建议值/迁移法见 `propose.md`。生产代码**没有**按 AC 编号、
PRD 版本、注册状态开豁免或降级。

## 5. 没碰的目录 / 没 Git

- 未改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/`、
  `dispatch/` 其它目录。
- 未执行 `git add` / `git commit` / reset / checkout / clean。
- 工作区里 `dispatch/DRW-0016/T01/prompt.md` 的修改是派工方写入，不是本轮 worker 改的。
