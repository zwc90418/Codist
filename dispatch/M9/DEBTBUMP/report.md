STATUS: done

# M9-DEBTBUMP 施工报告

## 1. 结论摘要

已将两条评审债真实仓库断言的期望一次性更新为 M9 立项新增两条占位债（`PRD-0001 rev39`、`ARCH-0001 rev33`）后的实测值（总数 `30 → 32`，未清 `4 → 6`），保留精确 `assertEqual` 顺序护栏，三条验收命令全部通过（`exit=0`）。

## 2. 改动明细

1. `tests/test_review_debt.py`（`L55-L71`，`test_real_debt_enumerates_every_drawing`）：
   - `self.assertEqual(len(rows), 30)` → `self.assertEqual(len(rows), 32)`；
   - `outstanding(ROOT)` 期望列表末尾按实测顺序追加 `("PRD-0001", 39, "placeholder")`、`("ARCH-0001", 33, "placeholder")`；
   - 注释补写：`rev39 PRD 与 rev33 ARCH 各一条占位债（M9 立项：REQ-172…181 / supervisor 组件与 12 个 planned 模块）`。
2. `tests/test_review_debt_retro.py`（`L1098-L1105`，`test_historical_records_are_consumed_under_the_reviewed_semantics`）：
   - `[row["artifact"]["id"] for row in review_debt.outstanding(ROOT)]` 期望更新为实测 6 项：`["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001", "PRD-0001", "ARCH-0001"]`；
   - 注释补写：`重复的 PRD-0001/ARCH-0001 是不同 revision（rev38/rev32 与 rev39/rev33），不是笔误。`

## 3. 验收结果（真实运行输出）

全部记录由执行命令直接追加到 `dispatch/M9/DEBTBUMP/gates.log`：

```text
M9-DEBTBUMP | 2026-11-25T02:41:20+08:00 | py -X utf8 -m unittest tests.test_review_debt -v | exit=0 | out=run/01-unittest-review-debt.out | sha256=65d0632d8a953593a06c2180e80214475a3ece3802abd0bf57024bfe648bb1e6
M9-DEBTBUMP | 2026-11-25T02:41:24+08:00 | py -X utf8 -m unittest tests.test_review_debt_retro -v | exit=0 | out=run/02-unittest-review-debt-retro.out | sha256=4116d84a97a88fc26e9e0e7a17ef8c8fa48ab2885d7dec693696db0b368edc35
M9-DEBTBUMP | 2026-11-25T02:41:25+08:00 | py -X utf8 -m codist.review_debt check | exit=0 | out=run/03-review-debt-check.out | sha256=e2173b2641f7893c862dea68aac13d7e4b948fe2d062012eb3157fdec5cf0b2d
```

### 3.1 `py -X utf8 -m unittest tests.test_review_debt -v`
- **Exit code**：`0`（`run/01-unittest-review-debt.out`）
- 实测摘要：
  ```text
  test_real_debt_document_is_valid (tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_document_is_valid) ... ok
  test_real_debt_enumerates_every_drawing (tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing) ... ok

  ----------------------------------------------------------------------
  Ran 11 tests in 0.415s

  OK
  ```

### 3.2 `py -X utf8 -m unittest tests.test_review_debt_retro -v`
- **Exit code**：`0`（`run/02-unittest-review-debt-retro.out`）
- 实测摘要：
  ```text
  test_historical_records_are_consumed_under_the_reviewed_semantics (tests.test_review_debt_retro.RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics)
  2026-11-16 的 12 条历史补审记录：绑工作稿、pin 指向已注册上游、结论可 fail。 ... ok
  ...
  ----------------------------------------------------------------------
  Ran 41 tests in 3.672s

  OK
  ```

### 3.3 `py -X utf8 -m codist.review_debt check`
- **Exit code**：`0`（`run/03-review-debt-check.out`）
- 完整原始输出：
  ```text
  评审债务清单可用：32 条，未清 6 条
  补审绑定：verified 1 条、superseded 12 条、unconsumed 0 条
  ```

## 4. 禁区、评审与工作区核对

- **未触碰目录**：`reviews/`、`ledger/`、`src/`、`prd/`、`arch/`、`docs/`、`reqdiscuss/` 及只读合同 `dispatch/M9/DEBTBUMP/prompt.md`。
- **未执行操作**：未跑全量测试套件、未运行 `codex exec`（按本轮合同收束期纪律，留待督导统一 astra 复核）、未执行任何 Git 写操作。
- **本轮改动范围**：仅修改 `tests/test_review_debt.py` 与 `tests/test_review_debt_retro.py`，并写入 `dispatch/M9/DEBTBUMP/{gates.log, receipt.md, report.md}` 及 `dispatch/M9/DEBTBUMP/run/01..03-*.out`。（注：本轮启动前工作区已有 M9 前序立项/ARCH33 改动与历史未跟踪文件，本轮未碰其中任何文件。）
- 详细行号清单见 `dispatch/M9/DEBTBUMP/receipt.md`。
