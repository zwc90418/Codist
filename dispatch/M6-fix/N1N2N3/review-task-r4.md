# M6-fix / N1N2N3 自评审（第 4 轮，最终确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r1：P1（N2 未验 `-m`）+ P2×2；r2：P1（`--help/--version/--collect-only` 空证据）；
r3：P1（pytest `--fixtures/--setup-plan/--setup-only`、unittest `--he`/`-vh` 空证据）。
本轮把 r3 的 P1 改成**按参数语义判**而不是逐个 token 匹配：

- `src/codist/drawing_selfproof.py`：
  - `TEST_INFO_ONLY_LONG` 收 `--help/--version/--collect-only/--co/--fixtures/
    --funcargs/--fixtures-per-test/--setup-plan/--setup-only/--markers/--trace-config/
    --cache-show`；
  - `_info_only_flag()`：长选项按 argparse 的**无歧义前缀**判（`--he`、`--fixtures-p`、
    `--collect-onl` 都拒），短选项簇里出现 `h` 即拒（`-vh`）；`--durations -1` 这类
    取值不受影响；
  - `_declared_test_runner()` 对运行器之后的参数逐个过这条判定；显式 `{python} -m`
    形状与旧同签名分支均未改。
- 测试：普通入口 + 引用入口各补 `--he`、`-vh`、`--fixtures`、`--fixtures-per-test`、
  `--setup-plan`、`--setup-only`、`--markers`、`--cache-show`、`--version`、
  `--collect-only` 反例；另加 `-v` / `-q -k` 正例证明正常选项不被误伤。

## 当前证据

- 定向：`tests.test_drawing_selfproof tests.test_entrypoint_reference` = 83 tests OK；
  另有 `tests.test_code_registry` / `tests.test_drawing_codes_have_fix` 全绿。
- 全量日志 `.m6fix-full-r3.log`（2557+ tests；9 条失败与 `.baseline-m6fix.log` 相同，
  均为仓库状态漂移：PROGRESS 过期 ×5、DRW-0019 未进 REVIEW-DEBT、两条硬编码期望）。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass，exit 0。
- `py -m codist.drawing check drawings/DRW-0019.md --stage list` → pass，exit 0。

## 请回答

1. r3 的 P1 是否真的修掉；`_info_only_flag` 的前缀/短簇规则有没有漏掉“退出 0 但不跑
   用例”的 unittest/pytest 模式，有没有误伤正常测试命令。
2. 四轮后还有没有 P0/P1/P2。若没有，明确写「可收口」并列出核对点（严格放宽、union
   来源、covers 绕过面、两向测试、旧同签名路径）。
3. 若有 P1，请只给**可执行**修法（不要继续无限枚举；若属于“静态无法完全证明”的边界，
   说明它为什么只能留给收口执行/人工，并给出应写进文档的限制）。

只输出评审结论，不要写代码，不要跑套件。
