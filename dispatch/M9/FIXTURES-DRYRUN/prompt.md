# 本班职责：修掉 4 个模块里 10 条「预存红」——它们不是我引入的，但挡住 M9 收口

`HEAD 8e3f011`（未打任何补丁）上实测：

```
Ran 4 tests in 9.2s
FAILED (failures=4, errors=2)
```

全量套件口径是 `Ran 3750 tests / FAILED (failures=8, errors=2, skipped=3)`。这 10 条来自更早的两次提交
（`f016902` 的干跑时序门、以及两次 PowerShell 写文件带出的 BOM），与 D-CH32 的投影修复无关（已有同环境 HEAD 差分收据：
`dispatch/M9/QUEUE-PROJECTION/run/05b-c05-head-baseline-diff.out`）。

## 十条红的准确清单

| # | 模块 / 用例 | 现象 | 归因 |
|---|---|---|---|
| 1 | `tests.test_artifact_closure.FullStageCliTest.test_01_missing_producer_full_stage` | 期望 `['E_CONSUME_OUTSIDE_DEPENDENCY']`，实得 `[..., 'E_DRY_RUN_OPEN']` | 夹具的 `dispatch/DRW-*/dry-run.md` 里 `at` 晚于注册时刻 |
| 2 | `...test_03_unused_deliverable_full_stage` | 同上 | 同上 |
| 3 | `...test_exemption_is_a_warning_and_still_registers` | 同上 | 同上 |
| 4 | `...test_unreachable_ac_non_json_is_coded` | 同上 | 同上 |
| 5 | `tests.test_change_dependency_e2e.EntryE2ETest.test_amend_repair_e2e` | `E_DRY_RUN_OPEN: 干跑记录 at 晚于注册时刻` | 同上（e2e 夹具） |
| 6 | `...test_amend_scope_e2e` | 同上 | 同上 |
| 7-8 | `tests.test_layers.LayersTest.test_no_module_imports_ledger_cli` | `SyntaxError: invalid non-printable character U+FEFF` | `tests/test_capability_claim_binding.py` 开头有 UTF-8 BOM |
| 9 | 同上（第二份） | 同上 | `tests/test_code_capability_trace.py` 也带 BOM（这道测试会遍历遍历清单里的文件） |
| 10 | `tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist` | 未登记的 `current.jsonl` 引用：`tests/test_ledger_query.py:1886` 等 5 处 | `tests/test_ledger_query.py` 新增注释里出现 `current.jsonl` 字面量，需登记进允许清单 |

## 允许的修法（只许这几种，越界即停手 propose）

1. **干跑夹具**：把夹具里 `dry-run.md` 的 `at` 改成**不晚于**该图注册时刻（或直接用注册事件的时间），
   并把「处置」列里命中 `open/TODO/待定/未处置` 的字样换成有落点的中文处置。**不许**放宽 `E_DRY_RUN_OPEN` 这条门禁本身，
   **不许**跳过/删除这 4+2 个用例，**不许**改它们的断言语义。
2. **BOM**：把 `tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py` 两个文件的
   开头 `EF BB BF` 去掉（只去 BOM，其它字节一字不动；`FROZEN_BASELINE_DIGEST` 是对内容算的，不受影响——改完必须复跑
   `tests.test_code_capability_trace` 与 `tests.test_capability_claim_binding` 证明还是绿的）。
3. **允许清单**：在 `tests/test_plan_segments.py` 指引的那份清单里，为 `tests/test_ledger_query.py` 登记
   `current.jsonl` 引用（按现有条目的写法加，不加通配、不放宽匹配规则）。

## 写集

只许动：`tests/test_artifact_closure.py`、`tests/test_change_dependency_e2e.py`、`tests/test_plan_segments.py`、
`tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py`，以及它们引用的**测试夹具文件**
（`tests/fixtures/**` 之类；若夹具是代码内联生成，则只改生成函数）。

**禁改**：`src/**` 任何文件、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`run/**`。
如果你判断必须改 `src/**` 才能修好，**停手 propose(repair)** 并说明是哪条产品规则错了。

## 证据命令

| id | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_artifact_closure tests.test_change_dependency_e2e` | 退出 0（原来 6 条红） |
| C-02 | `{python} -m unittest tests.test_layers tests.test_plan_segments` | 退出 0（原来 2 error + 1 fail） |
| C-03 | `{python} -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_ledger_query` | 退出 0 |
| C-04 | `{python} dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` |
| C-05 | `{python} -m unittest discover -s tests -t .` | **只剩 2 条 `EXPECTED_DEBT_TOTAL` 造成的既有失败**（`tests/support.py` 的常量口径），其余全绿；把这个「Ran N tests / FAILED (failures=2...)」原样贴进 report，并说明这 2 条是哪两条、为什么属于已登记债 |

## 硬约束

- 一个事实一个权威：门禁是权威，夹具向门禁看齐，**不是**门禁向夹具让步。
- 每个用例改完都要能解释「它原来为什么红、改了什么、为什么改完就绿且没有变弱」。
- 不许动 `tests/support.py` 的 `EXPECTED_DEBT_TOTAL` / `EXPECTED_DEBT_OUTSTANDING`（除非 C-05 证明必须，且必须在 report 里单列理由）。
- 施工期间不写 Git。
- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/M9/FIXTURES-DRYRUN/review-task.md --out dispatch/M9/FIXTURES-DRYRUN/review-r1.md --model gpt-6.2-astra --timeout 1800`，P0/P1/P2 清零才写 `report.md`。

## 报告

`dispatch/M9/FIXTURES-DRYRUN/report.md`：

```
STATUS: done | partial | blocked
CHANGED: <逐文件 + 行数>
EVIDENCE: C-01..C-05 退出码 + 关键输出（C-05 必须贴完整 "Ran ... / FAILED (...)" 两行）
RULING: <十条红逐条对应：原因为什么红、改了什么>
REVIEW: <最终轮 P0/P1/P2/P3>
NEXT: <残留>
```
