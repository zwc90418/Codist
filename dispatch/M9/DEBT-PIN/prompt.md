<!-- preflight: task=M9-DEBT-PIN drawing=- stage=build write=tests/support.py,tests/test_review_debt.py,tests/test_review_debt_retro.py -->

# 小修：把两条评审债计数从「两处硬编码」收成「一处常量」

## 背景

督导刚完成 **ARCH rev36** 注册（`supervisor_loop` 转正，`arch.registered` seq 431），
`reviews/REVIEW-DEBT.json` 现在 **36 条、未清 10 条**（新增 `ARCH-0001 rev36` 占位债）。
于是两条真实仓库用例又红了（与上次同样的原因，只是又 +1）：

- `tests/test_review_debt.py::test_real_debt_enumerates_every_drawing`：`assertEqual(len(rows), 35)` → 36；
- `tests/test_review_debt_retro.py::test_historical_records_are_consumed_under_the_reviewed_semantics`：
  `outstanding` 期望 9 项 → 10 项（末尾再 +1 个 `ARCH-0001`）。

M9 收口前还会再有几次 ARCH 转正与图纸 rev2，这个 +1 会反复发生。**本轮的活是把它收成一处**，
不是把断言改宽。

## 要做的

1. 在 `tests/support.py` 里新增两个**模块级常量**（命名自定，建议 `EXPECTED_DEBT_TOTAL` 与
   `EXPECTED_DEBT_OUTSTANDING`），并写注释说明：每次注册新的图纸/PRD/ARCH revision 而产生占位债时，
   只要在**这一处**同步；两个常量都保留精确值（整数 / 有序元组 of `(id, rev, status)`）。
2. `tests/test_review_debt.py` 与 `tests/test_review_debt_retro.py` 改为引用这两个常量，
   **断言强度不变**（仍是精确相等，不许改成 `>=`、子集、或从 `REVIEW-DEBT.json` 自身推导——
   那会让断言变成同义反复）。
3. 常量取当前真实值：总数 **36**；`outstanding` 按**实际顺序**（先跑一遍打印出来，再照抄，
   顺序错了就照实调）。未清里应含 `("ARCH-0001", 36, "placeholder")`。

## 验收（落盘 `dispatch/M9/DEBT-PIN/run/`）

```
py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro
py -X utf8 -m codist.review_debt check
```

两条 `exit=0`。不碰 `src/**`、`reviews/**`、`arch/**`，不跑全量套件，不写 Git/账本。
落 `report.md`（`STATUS: done`）：常量定义位置、当前取值、以及「为什么这仍然是变更探测器」的一段话。
