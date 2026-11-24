已完成 **M9-DEBTBUMP**，仅更新 2 个测试文件的 2 处评审债断言及注释，三条验收命令全部通过（`exit=0`），已落盘 `dispatch/M9/DEBTBUMP/{receipt.md, report.md, gates.log}`。

### 改动清单

| 文件 | 变更摘要 |
|---|---|
| [test_review_debt.py](file:///F:/codist/tests/test_review_debt.py#L55-L71) | `len(rows)` 断言 `30 → 32`；`outstanding(ROOT)` 末尾追加 `("PRD-0001", 39, "placeholder")`、`("ARCH-0001", 33, "placeholder")`；补充 M9 立项占位债注释 |
| [test_review_debt_retro.py](file:///F:/codist/tests/test_review_debt_retro.py#L1098-L1105) | `outstanding(ROOT)` id 列表更新为实测 6 项 `["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001", "PRD-0001", "ARCH-0001"]`；补充不同 revision 注释说明 |

### 验收结果

- `py -X utf8 -m unittest tests.test_review_debt -v`：`exit=0`（11 tests OK, 0.415s）
- `py -X utf8 -m unittest tests.test_review_debt_retro -v`：`exit=0`（41 tests OK, 3.672s）
- `py -X utf8 -m codist.review_debt check`：`exit=0`（`评审债务清单可用：32 条，未清 6 条` / `补审绑定：verified 1 条、superseded 12 条、unconsumed 0 条`）

### 产物与纪律核对

- 产物：[report.md](file:///F:/codist/dispatch/M9/DEBTBUMP/report.md)（首行 `STATUS: done`）、[receipt.md](file:///F:/codist/dispatch/M9/DEBTBUMP/receipt.md)、[gates.log](file:///F:/codist/dispatch/M9/DEBTBUMP/gates.log)（全部由命令直接追加并附 SHA-256 与原始输出）。
- 未触碰 `reviews/`、`ledger/`、`src/`、`prd/`、`arch/`、`docs/`、`reqdiscuss/` 及只读合同 [prompt.md](file:///F:/codist/dispatch/M9/DEBTBUMP/prompt.md)；未跑全量套件、未跑 `codex exec`、未执行 Git 写操作。
