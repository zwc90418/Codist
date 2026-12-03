# DRW-0056/T02 · R44f 实施轮（按独立调查的 PATCH PLAN，只改测试一处）

本班职责：把 `dispatch/DRW-0056/T02/investigation-r44e.md` 的 **PATCH PLAN 原样落地**，
让 `tests/test_doc_review_run.py` 恢复到全绿，然后写 `report-r44.md`。

**先读**：`dispatch/DRW-0056/T02/investigation-r44e.md` 的 `## DECISION` 与 `## PATCH PLAN`（唯一权威）。
结论已经定死：**生产模块一字不改**，只把 3c 的单行混合断言拆成“执行入口锁唯一拒因 + 非执行重建锁逐项缺项”。

仓库根 `F:\codist`；图纸 `DRW-0056` rev5；ARCH rev70。你拥有完整文件权限（`-s danger-full-access` 等价）。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 唯一改动：`tests/test_doc_review_run.py` 第 5643 行（3c 段）

按调查 PATCH PLAN §2 的代码块替换这一行（调查给了完整代码，照抄；只允许两处微调：
① 若文件里没有 `patch` 的 import，按现有风格补 `from unittest.mock import patch`；
② 变量名与调查一致）。改动净增约 18 行。

要点（这段断言为什么更强，报告里要写）：

- 保留 5630–5642 原文不动（`E_RUBRIC_FACTS_UNREADABLE`、`delta_current == []`、
  `delta_missing[("tasks","T01")] == "prior_evidence_unverifiable"`、零派发、`E_REVIEW_RECORD_STALE`、
  `coverage["tasks"]` 不含 T01/T02）。
- 新断言 ①：`ares3_m.findings`（宿主诊断）**保留** `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`；
- 新断言 ②：`aver3_m["findings"]` **恰好一条**，且是 `E_REVIEW_RECORD_STALE` +
  `path == "/input/doc_receipt/independence/reviewers"`；
- 新断言 ③：对同一 `ares3_m` 走 `require_execution=False` 重建：`seal_prior_bytes` **零调用**
  （用 `patch.object(..., side_effect=AssertionError)` 证明）、`.raw` **零读取**、
  `items` 里 `tasks/T01` 为 `status="missing", reason="prior_evidence_unverifiable"`、
  重建产出 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`。

**禁止**：改任何 `src/codist/*.py`（调查已证明生产侧放宽会同时打红 3b 与 7 处 `skip_exec` 断言）、
改 3b 段、改其他断言、压行、删注释、expected-failure。

## 2. 收口判据（全落新证据，旧文件保留）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N ≥ 44） | `run/r44/51-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r44/52-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r44/53-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r44/54-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r44/55-diff-check.out` |
| C-6 | 八文件行数 | 全在硬顶内 | `run/r44/56-budgets.out` |

另出一条 **红证据**证明新断言确实咬住：把调查给的三条新断言先加进去、生产代码保持现状，
先跑一次 3c 应**仍红**（旧单行断言）或**已绿**（若替换即绿）——两种都记录，说明该断言不是恒真。

## 3. 报告（`dispatch/DRW-0056/T02/report-r44.md`，首行 `STATUS: done`）

结构（R43 §8 七节 + 四节）：
1. 结论一行：C-1…C-6 结果、各套件计数。
2. 步骤 1 的红绿矩阵（沿用 R44 已落地的表，不要重跑重写，如实引用 `run/r44/10`、`21`–`27`）。
3. 步骤 2 的核算接口与拒因分类（引用 `doc_receipt_binding.seal_prior_bytes`）。
4. 退役清单（旧工厂/`_prior_seal`/裸 reader 回灌）。
5. **`## astra-r44 的五条 P1`**：逐条旧行为 → 修法 → 新用例 → 目标 finding 路径。
6. **`## S4 3b 与 3c`**：说明两包**逐字节同构**、为什么必须统一成“执行入口锁唯一拒因 + 非执行重建锁逐项缺项”，
   以及新断言比旧单行断言强在哪。
7. **`## review_schema.py 的 3 行`**（pins 顺序，A11）。
8. **`## 上一轮 blocked 的归因`**（66/93 假红、`test_c4`）。
9. **`## 自评审状态`**：写明 **P0/P1 待评**——codex 官方额度用尽（B11，19:25 恢复），
   评审由督导在额度恢复后以 `gpt-6.2-astra` 只读发起，报告落 `astra-r44f.md`；你**不要**自己跑评审。

## 4. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不开宿主 Goal、不宣布“已通过评审”。
做完就停。
