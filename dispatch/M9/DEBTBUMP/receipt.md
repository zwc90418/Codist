# M9-DEBTBUMP 施工收据（Receipt）

- 任务：`M9-DEBTBUMP`（两条评审债测试期望更新：`30 → 32`、未清 `4 → 6`）
- 实测仓库状态：`reviews/REVIEW-DEBT.json` 共 **32 条**，未清 **6 条**（`verified 1 条、superseded 12 条、unconsumed 0 条`）
- 评审方式：按本轮合同收束期纪律，未运行 `codex exec`（由督导最后统一 astra 复核）

## 改动清单（file:line）

| 文件 | 测试方法 | 变更摘要 | 行号定位 |
|---|---|---|---|
| `tests/test_review_debt.py` | `RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` | 注释补充 `rev39 PRD 与 rev33 ARCH 各一条占位债（M9 立项：REQ-172…181 / supervisor 组件与 12 个 planned 模块）`；`self.assertEqual(len(rows), 30)` → `32`；`outstanding()` 期望元组列表末尾追加 `("PRD-0001", 39, "placeholder")` 与 `("ARCH-0001", 33, "placeholder")`（保持实测顺序与精确 `assertEqual`） | L55-L71 |
| `tests/test_review_debt_retro.py` | `RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics` | 注释补充 M9 立项占位债及 `重复的 PRD-0001/ARCH-0001 是不同 revision（rev38/rev32 与 rev39/rev33），不是笔误。`；`outstanding(ROOT)` id 列表期望由 4 项更新为实测 6 项 `["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001", "PRD-0001", "ARCH-0001"]`（保持实测顺序与精确 `assertEqual`） | L1098-L1105 |

## 门禁与测试日志（`dispatch/M9/DEBTBUMP/gates.log`）

| 序号 | 命令 | Exit | 原始输出文件 | SHA-256 |
|---|---|---:|---|---|
| 01 | `py -X utf8 -m unittest tests.test_review_debt -v` | 0 | `run/01-unittest-review-debt.out` | `65d0632d8a953593a06c2180e80214475a3ece3802abd0bf57024bfe648bb1e6` |
| 02 | `py -X utf8 -m unittest tests.test_review_debt_retro -v` | 0 | `run/02-unittest-review-debt-retro.out` | `4116d84a97a88fc26e9e0e7a17ef8c8fa48ab2885d7dec693696db0b368edc35` |
| 03 | `py -X utf8 -m codist.review_debt check` | 0 | `run/03-review-debt-check.out` | `e2173b2641f7893c862dea68aac13d7e4b948fe2d062012eb3157fdec5cf0b2d` |

## 禁区与纪律自检

- 未削弱任何护栏断言：未使用 `assertGreaterEqual`、排序后比较或从文件动态推导期望值。
- 未触碰：`reviews/`、`ledger/`、`src/`、`prd/`、`arch/`、`docs/`、`reqdiscuss/`、`.git`、`dispatch/M9/DEBTBUMP/prompt.md`。
- 未跑全量测试套件；未调用 `codex exec`；未执行任何 Git 写操作。
- `gates.log` 全部 3 条记录均由命令执行脚本直接追加生成，未手工改写。
