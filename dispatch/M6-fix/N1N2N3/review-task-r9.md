# M6-fix / N1N2N3 自评审（第 9 轮，收口确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r8 指出：① pytest `@args.txt` 参数文件可绕过 minimal 形状；② report/receipt 证据计数
（104/105、r7 P2 数、PROGRESS 失败条数）与实际日志不符。本轮已修：

- `_declared_test_runner()` 拒绝以 `@` 开头的目标（pytest 参数文件会展开成任意参数）；
  两个入口都补 `{python} -m pytest @args.txt` 反例。
- `docs/DRAWING-CODES.md` 的 e2e 说明同步写“不接受 `@文件` 参数展开”。
- `report.md` / `receipt.md` 按最终日志校正：定向命令重跑并覆盖
  `.m6fix-targeted.log`（**107 tests OK**），全量日志 `.m6fix-full-final3.log`；
  r7 记为 **P2×2**（`[...]` 解析 + 交付记录不一致），PROGRESS 失败记为 **6 条**
  （`test_m5_progress`、`test_cli_exit`、`test_contract_e2e`、`test_install_clean_env`×2、
  `test_m5_gates`）。

## 当前证据

- 定向：`tests.test_drawing_checks tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_codes_have_fix` = **107 tests OK**
  （`.m6fix-targeted.log`）。
- `py -m codist.review_debt check` → 22 条，exit 0。
- `py -m codist.plan --check` → 一致，exit 0。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass；DRW-0019 同。
- 全量：`.m6fix-full-final3.log`（**2560 tests，OK**）。

## 请回答

1. r8 的 P1/P2 是否修掉；minimal 形状还有没有可静态绕过的空证据（`@`、引号、方括号、
   转义、空白、第二 token），有没有正常目标被误拒。
2. 9 条红灯的收口是否仍成立、有没有放宽断言语义。
3. report/receipt 的最终计数与日志是否一致。
4. 还剩哪些 P0/P1/P2。若只剩“静态判据无法保证运行时执行/真实模块覆盖”这类已知边界，
   明确写「可收口」并确认它已写进 `docs/DRAWING-CODES.md` 与 `report.md` 的残留项。

只输出评审结论，不要写代码，不要跑套件。
