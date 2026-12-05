# M6-fix / N1N2N3 自评审（第 3 轮，确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

前两轮的结论：r1 给了 P1（N2 未验 `-m`）与 P2×2（N1 漏 sources/milestones 码表、N2 边界测试）；
r2 确认前一轮修复，又给 P1（covers 出口接受 `--help` / `--version` / `--collect-only`
这类“退出 0 但不执行任何用例”的模式）。本轮只改了这一点，请做**最终确认**。

## 本轮改动（r2 P1）

- `src/codist/drawing_selfproof.py`：新增 `TEST_INFO_ONLY_FLAGS =
  {"-h", "--help", "--version", "--collect-only", "--co"}`；`_declared_test_runner()`
  在确认 `{python} -m unittest|pytest` 形状后，再拒绝这些旗标（出现在运行器之后的任何
  位置都拒）。旧的同签名比较不走该函数，行为不变；covers 新出口对真实测试命令仍放行。
- 测试：`tests/test_drawing_selfproof.py` 与 `tests/test_entrypoint_reference.py` 各加
  `--help` / `--version` / `--collect-only` 反例（普通入口 + 引用入口）。

## 当前证据

- 定向：`tests.test_drawing_checks tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_codes_have_fix` = 104 tests OK（`.m6fix-targeted.log`）。
- 全量：**2557 tests, 9 failures**（2530 基线 + 27 条本轮新测试；9 条失败与改动前
  `.baseline-m6fix.log` 逐条相同：PROGRESS 过期 ×5、DRW-0019 未进 REVIEW-DEBT、
  `test_next_stage`/`test_arch_unblock` 的硬编码期望；不是本轮引入；日志 `.m6fix-full-r2.log`）。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass，exit 0。
- `py -m codist.drawing check drawings/DRW-0019.md --stage list` → pass，exit 0。

## 请回答

1. r2 的 P1 是否真的修掉；`TEST_INFO_ONLY_FLAGS` 是否有漏（还有哪些“退出 0 但不跑用例”的
   unittest/pytest 模式），修法有没有误伤真实测试命令或把旧同签名路径改严。
2. 三轮下来还有没有 P0/P1/P2；若有，给出文件:行号、证据与可执行的修法。
3. 若没有 P0/P1/P2，明确写「可收口」并列出你核对过的关键点（严格放宽、union 来源、
   covers 绕过面、两向测试）。

只输出评审结论，不要写代码，不要跑套件。
