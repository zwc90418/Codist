# M6-fix / N1N2N3 自评审（第 6 轮，最终确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r5 给了 P2：长选项仍跨运行器匹配——`unittest --ver`（--verbose 缩写）和
`unittest --c`（--catch 缩写）被 pytest 的 `--version`/`--collect-only` 误伤。
本轮把长选项也按运行器分表：

- `TEST_INFO_ONLY_LONG = {"unittest": {"--help"}, "pytest": {--help/--version/
  --collect-only/--co/--fixtures/--funcargs/--fixtures-per-test/--setup-plan/
  --setup-only/--markers/--cache-show}}`；
- `_info_only_args(runner, args)` 用本运行器的表做缩写匹配；短选项规则不变；
- 测试补 `unittest --ver`、`unittest --c` 正例（普通入口 + 引用入口），引用入口也补了
  `--durations -1` 正例。

## 当前证据

- 定向：`tests.test_code_registry tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_drawing_codes_have_fix` = 104 tests OK。
- 全量：`.m6fix-full-r5.log`（2559 tests；9 条失败与 `.baseline-m6fix.log` 逐条相同）。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass，exit 0。
- `py -m codist.drawing check drawings/DRW-0019.md --stage list` → pass，exit 0。
- 边界文档 `docs/DRAWING-CODES.md` 已写明“门禁只校验受支持的显式命令形状与运行模式，
  收口必须核对实际执行记录”。

## 请回答

1. r5 的 P2 是否修掉；按运行器分表后还有没有正常 unittest/pytest 命令被误拒，或
   “退出 0 但不跑用例”的可静态识别模式。
2. 六轮后还有没有 P0/P1/P2。若没有，明确写「可收口」并列出核对点（严格放宽、union
   来源、covers 绕过面、两向测试、旧同签名路径、静态边界文档）。
3. 若仍有，请区分**可静态修复的判据缺陷**（文件:行号 + 可执行修法）与**静态无法证明、
   只能留给收口/人工的边界**（文档已写明即可）。

只输出评审结论，不要写代码，不要跑套件。
