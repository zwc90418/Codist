# M6-fix / N1N2N3 自评审（第 10 轮，最终形状确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

督导 steer-4 已把 covers 出口定为“字符串相等、零命令解析”。本轮已按它改完：

- `e2e_covers_invoke()` 只做四件事：
  1. `e2e.covers` 非空且命中 invoke 模块（等于或以 `模块.` 开头）；
  2. `e2e.target` 形如 `tests.x[.Case[.method]]`（只允许字母数字下划线点；不许空白、
     引号、方括号、`::`、`-` 开头）；
  3. `e2e.cmd.strip()` **逐字节等于** `{python} -m unittest <target>`；
  4. 运行器只支持 unittest（covers 出口不承诺支持其它 runner）。
- **删掉**了 covers 分支里所有解析：`split()`、`_OPTIONAL_SEGMENT`、方括号/引号处理、
  pytest 分支、选项/别名表（`grep -n pytest src/codist/drawing_selfproof.py` = 0）。
- 测试改成 steer-4 的两向：合法 target+cmd → `W_E2E_COVERS_DECLARED`；`-v`、`[--help]`、
  `--help`、`-V`、第二个目标、pytest 命令、target 带空格/引号/`::`/方括号/`-` 开头 → 全拒；
  旧同签名路径不变。普通入口 + 引用入口 + 多跳最终 invoke 都覆盖。
- 文档/文案同步：`E_E2E_MISMATCH` / `W_E2E_COVERS_DECLARED` 两处置为 target + 逐字节
  规范 unittest 命令；`SKILL.md` 示例同步；执行/覆盖边界保留。
- report/receipt 将按本轮最终日志重写。

## 当前证据

- 定向：`tests.test_code_registry tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_drawing_codes_have_fix` = 105 tests OK。
- `py -m codist.review_debt check` → 22 条，exit 0。
- `py -m codist.plan --check` → 一致，exit 0。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass；DRW-0019 同。
- 全量：`.m6fix-full-final4.log`（预期 2560 tests，OK）。

## 请回答

1. covers 出口是否已严格等于“target + 逐字节规范 unittest 命令”，有没有残留解析或
   可静态绕过的空证据（引号、方括号、`::`、`@文件`、选项、第二 token、pytest）。
2. 两条及既有同签名路径是否仍然严格放宽（旧同签名不变、covers 只放行这一种形状）。
3. 9 条红灯收口是否仍成立。
4. report/receipt 计数与日志是否一致。若只剩“运行时不保证执行/覆盖”的已知边界，
   明确写「可收口」并确认它已写进文档与 report 残留项。

只输出评审结论，不要写代码，不要跑套件。
