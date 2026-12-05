# M6-fix / N1N2N3 自评审（第 8 轮，收口确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r7 指出：① `pytest "--help"` 的引号目标绕过；② `_OPTIONAL_SEGMENT` 先删方括号导致
`tests.x [--help]` 放行、参数化节点被误拒；③ report/receipt 仍是旧结论。本轮已修：

- `_declared_test_runner()` 直接用 `command.strip().split()`，**不再剥 `[...]`**；
  目标里出现 `"`/`'`/反引号直接拒；仍只接受两种 minimal 形状：
  `{python} -m unittest tests.x[.Case[.method]]` 或
  `{python} -m pytest <一个非选项目标>`，恰好 4 个 token。
- 测试：普通入口 + 引用入口都补 `pytest "--help"`、`unittest tests.x [--help]` 反例；
  普通入口另加参数化节点 `tests/test_x.py::test_case[a[b]c]` 正例。
- `report.md` / `receipt.md` 已按最终状态重写：N2 白名单形状、9 条红灯收口
  （PROGRESS 重生成、REVIEW-DEBT 加 DRW-0019、两条测试改为派生/冻结）、
  全量 2559+ OK、r1–r8 评审计数、执行/覆盖边界残留项。

## 当前证据

- 定向：`tests.test_code_registry tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_drawing_codes_have_fix` = 105 tests OK。
- `py -m codist.review_debt check` → 22 条，exit 0。
- `py -m codist.plan --check` → 一致，exit 0。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass；DRW-0019 同。
- 全量：`.m6fix-full-final2.log`（预期 2560 tests，OK）。

## 请回答

1. r7 的三项是否修掉；minimal 形状还有没有可静态绕过的空证据（引号、方括号、转义、
   空白、第二个 token），有没有正常目标被误拒。
2. 9 条红灯的收口是否仍成立、有没有放宽断言语义。
3. 还剩哪些 P0/P1/P2。若只剩“静态判据无法保证运行时执行/真实模块覆盖”这类已知边界，
   明确写「可收口」并确认它已写进 `docs/DRAWING-CODES.md` 与 `report.md` 的残留项。

只输出评审结论，不要写代码，不要跑套件。
