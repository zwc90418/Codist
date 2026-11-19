STATUS: done

## 时间注入

| 文件:行（原位置） | 新签名 | 谁传进来 | 传的是什么 |
|---|---|---|---|
| `checklist.py:1209` | `check_manual(..., *, today: date)` | 调用方和离线测试 | 固定的判定日期 |
| `checklist.py:1228` | `manual_status(..., *, today: date)` | `closure._l1_inputs`、`pending_manual` | 收口从同一个 `now` 解析出的日期，用于整轮 manual AC |
| `drawing_task.py:61` | `check_task_contracts(..., *, today: date)` | `drawing_checks.run_checks` | `drawing check/amend/audit` 入口确定的 RUN-DEBT 判定日期 |
| `drawing_task.py:379` | `_check_expected(..., *, today: date)` | `check_task_contracts` | 与任务扫描、豁免到期检查共用的日期 |
| `portability.py:119` | `load_exemptions(root=".", *, today: date)` | `portability.main → check` | 单次 `clock.utc_now()` 转换得到的本地日期 |
| `prd.py:210` | `_verdict(..., *, today: date)` | `check_file`、`register_file` | 入口提供的契约债到期判定日期 |
| `prd.py:777` | `check_file(..., *, today: date)` / `register_file(..., *, today: date)` | `prd.main` 的对应子命令 | 单次 `clock.utc_now()` 转换得到的本地日期 |
| `arch_impact.py:88` | `now_iso(at: datetime) -> str` | `closure.main`、`drawing.main`、`impact.main` | 未传 `--now` 时由入口获取的带时区时刻，仍按带时区 ISO-8601 字符串传给影响面判定 |

默认判定日期沿用本地日历日。显式 `--now` 时，图纸检查和收口使用该时间串中的日历日，影响面继续使用同一时间串。

## 架构检查

`& $py -m codist.arch check arch/ARCH-0001.md` 前后均退出 2。原有 5 条错误及 6 条警告均仍存在。当前修订下 `E_ARCH_CLOCK_READ` 为 0 → 0，修前由 8 条 `due: 20` 例外覆盖。原测试证实 rev21 会报 8 处到期，修后 rev20、rev21、rev100 的时钟扫描均返回 `[]`。行数棘轮没有新增 finding。

新增 4 条 `E_ARCH_LAYER_IMPORT_INPUT`，分别来自 `closure`、`drawing`、`impact`、`portability` 对 `clock` 的直接依赖。`propose(repair)` 建议由 ARCH 维护方给 `clock.py` 归层并核验这四条入口依赖。

<details>
<summary>修后 arch check 输出</summary>

```text
E_ARCH_PRD_NOT_LATEST /prd/rev: PRD-0001 已登记到 rev34；pin 必须钉最新（当前 pin rev33）
E_ARCH_MODULE_UNMAPPED /modules: src/codist/clock.py 未映射为 existing
E_ARCH_LAYER_IMPORT_INPUT closure → clock: src/codist/closure.py:26：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT drawing → clock: src/codist/drawing.py:27：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT dsh_bridge → clock: src/codist/dsh_bridge.py:20：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT impact → clock: src/codist/impact.py:22：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT ledger_store → clock: src/codist/ledger_store.py:14：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT portability → clock: src/codist/portability.py:25：模块未在 ARCH 归层：clock
E_ARCH_LAYER_IMPORT_INPUT prd → clock: src/codist/prd.py:45：模块未在 ARCH 归层：clock
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/arch_register.py: src/codist/arch_register.py 从 470 增到 477，审批上限 493。复核审批依据与行数上限
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/arch_schema.py: src/codist/arch_schema.py 从 482 增到 489，审批上限 489。复核审批依据与行数上限
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_arch_pin.py: src/codist/drawing_arch_pin.py 从 723 增到 727，审批上限 727。复核审批依据与行数上限
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_codes.py: src/codist/drawing_codes.py 从 768 增到 808，审批上限 808。复核审批依据与行数上限
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/milestones.py: src/codist/milestones.py 从 947 增到 948，审批上限 948。复核审批依据与行数上限
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

</details>

`arch/clock-allowlist.json` 的全部内容

```json
[]
```

## 验证

沿用派工给定的 `$py` 与 `$env:PYTHONPATH = '.;src'`。

```powershell
& $py -B -m unittest tests.test_arch_clock_shape tests.test_arch_unblock tests.test_contract_checklist tests.test_manual_milestone tests.test_run_debt tests.test_machine_run_assert tests.test_portability tests.test_prd_contract_baseline tests.test_prd_register_baseline tests.test_prd_checks tests.test_prd_register tests.test_prd_registration tests.prd.check_file.negative.probe
```

运行 328 条，326 通过，2 跳过。覆盖空允许清单、CLI 默认时间只取一次、显式时间直传，以及到期前后判定。

```powershell
$modules = @(git --no-optional-locks diff --name-only -- tests |
    Where-Object { $_ -match '^tests/(test_.*|prd/.*/probe)\.py$' } |
    ForEach-Object { ($_ -replace '\.py$','') -replace '/','.' })
$modules += @('tests.test_manual_milestone','tests.test_prd_contract_baseline','tests.test_milestone_hold')
& $py -B -m unittest $modules
```

扩大回归运行 1,051 条，1,047 通过，2 跳过，2 失败。两条失败均通过 `git show HEAD:<path>` 在内存中加载修改前的模块重新复现。

- `tests.test_audit_fixes.UpstreamPin.test_c3_historical_drawing_pin`，DRW-0015 钉 rev33，账本最新 PRD 为 rev34。
- `tests.test_scaffold_gate.ScaffoldTest.test_registered_m2_is_read_only_and_deterministic`，账本缺当前 PRD 修订与现有计划摘要匹配的 `milestones.confirmed` 事件。

`git diff --check` 通过。所有修改的生产文件行数均未增长，受棘轮约束的文件均在基线内。封印校验随时钟扫描通过。

<details>
<summary>git diff --stat</summary>

```text
 arch/clock-allowlist.json              | 59 +------------------------------
 src/codist/arch_impact.py              |  9 ++---
 src/codist/checklist.py                | 13 ++++---
 src/codist/closure.py                  | 23 ++++++-------
 src/codist/drawing.py                  | 50 +++++++++++++--------------
 src/codist/drawing_audit.py            | 18 +++++-----
 src/codist/drawing_checks.py           | 12 +++----
 src/codist/drawing_task.py             | 22 ++++--------
 src/codist/impact.py                   |  6 ++--
 src/codist/portability.py              | 20 +++++------
 src/codist/prd.py                      | 25 ++++----------
 tests/change_support.py                |  3 +-
 tests/prd/check_file/negative/probe.py |  3 +-
 tests/test_arch_clock_shape.py         | 15 +++-----
 tests/test_arch_unblock.py             | 43 ++++++++++++++---------
 tests/test_artifact_closure.py         |  5 +--
 tests/test_audit_fixes.py              |  5 +--
 tests/test_change_dependency_e2e.py    | 11 +++---
 tests/test_check_registry.py           | 13 +++----
 tests/test_contract_checklist.py       |  6 ++--
 tests/test_decision_record.py          |  5 +--
 tests/test_declaration_at2.py          |  7 ++--
 tests/test_declaration_model.py        |  3 +-
 tests/test_deliverable_trace.py        |  4 ++-
 tests/test_drawing_amend.py            | 17 ++++-----
 tests/test_drawing_arch_pin.py         |  7 +++-
 tests/test_drawing_audit.py            | 37 +++++++++++---------
 tests/test_drawing_checks.py           |  2 ++
 tests/test_drawing_contract.py         |  8 +++--
 tests/test_drawing_selfproof.py        |  5 +--
 tests/test_entry_relabel.py            |  2 ++
 tests/test_entrypoint_owner.py         |  5 +--
 tests/test_entrypoint_reference.py     | 10 ++++--
 tests/test_impact_matrix.py            |  9 +++--
 tests/test_ledger_read.py              |  9 ++---
 tests/test_m2_closure.py               |  3 +-
 tests/test_m5b_checks.py               | 34 ++++++++++--------
 tests/test_m5c_rules.py                |  8 +++--
 tests/test_machine_run_assert.py       |  5 +--
 tests/test_milestone_frozen.py         |  7 ++--
 tests/test_multi_drawing.py            |  3 +-
 tests/test_portability.py              | 12 ++++---
 tests/test_prd_checks.py               | 17 ++++-----
 tests/test_prd_register.py             | 63 +++++++++++++++++-----------------
 tests/test_prd_register_baseline.py    | 11 +++---
 tests/test_prd_register_review_gate.py |  3 +-
 tests/test_prd_registration.py         |  3 +-
 tests/test_registration_idempotent.py  |  5 +--
 tests/test_resolution_chain.py         |  3 +-
 tests/test_review_closure.py           |  3 +-
 tests/test_run_debt.py                 | 15 ++++----
 tests/test_scaffold_gate.py            |  5 +--
 tests/test_scope_change_log.py         | 11 +++---
 tests/test_skip_resume.py              |  3 +-
 tests/test_strict_gate.py              |  2 ++
 tests/test_task_freeze.py              | 13 ++++---
 56 files changed, 352 insertions(+), 368 deletions(-)
```

</details>
