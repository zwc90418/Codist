STATUS: done

## P1-1 注册时刻

`prd register` 从 `--now` 或默认时钟取得一个带时区的 `datetime`。`register_file` 用它派生契约债的本地日历日，并把同一时刻交给 `_review_gate` 判评审豁免。`confirmation.at` 仍记录签署时间。直接调用 `register_file` 可单传 `today` 判契约债，限时评审豁免需要 `now`。实现见 `src/codist/prd.py:407` 和 `src/codist/prd.py:460`。

真实 `codist/review@2` 夹具签署于 `15:59Z`，豁免于 `16:00Z` 到期。`16:30Z` 注册返回 `2` 和 `E_MILESTONE_NOT_READY`，账本没有新增注册事件。`15:30Z` 返回 `0`，新增一条注册事件。默认时钟用例在本机 `+08:00` 下把签署、到期和注册固定在 2026 年 11 月 19 日同一本地日，注册仍拒绝。显式时刻和默认时钟的判定取钟次数分别为零和一次。回归见 `tests/test_prd_register_review_gate.py:215`。

## P2-1 图纸公共边界

`check_file`、`validate_machine`、`run_checks` 和同样接收 `now`、`today` 的 `prd.register_file` 都调用 `verdict_day`。它从 `now` 派生本地日期并拒绝冲突。直接调用三个图纸入口时，冲突值抛 `ValueError`，一致值会继续校验并产生预期的 RUN-DEBT 豁免提示。`check_file` 的冲突用例用缺失文件验证先校验时间再读盘。实现见 `src/codist/arch_impact.py:81`，回归见 `tests/test_run_debt.py:282`。

## 验证

Python 3.12.9 下设置 `PYTHONPATH=.;src` 和 `PYTHONIOENCODING=utf-8`，运行以下定向套件，291 项通过、2 项跳过。

```powershell
& $py -B -m unittest tests.test_prd_register_review_gate tests.test_run_debt tests.test_drawing_checks tests.test_artifact_closure tests.test_prd_register tests.test_prd_register_baseline tests.test_prd_registration tests.test_prd_checks tests.test_artifact_review tests.test_arch_clock_shape tests.test_arch_unblock tests.test_arch_impact_gate
& $py -B -m codist.arch check arch/ARCH-0001.md --json
```

`arch check` 改前改后均退出 `2`，9 条 error 与 6 条 warning 逐项一致。9 条 error 分别是 7 条 `E_ARCH_LAYER_IMPORT_INPUT`、1 条 `E_ARCH_MODULE_UNMAPPED`，以及 1 条 PRD pin 的 `E_ARCH_PRD_NOT_LATEST`。原始 JSON 输出 SHA-256 均为 `28cf8c50c520bd4d7d3095695f71ab294022bc49a5fbfb897b76c0f887dd3ec7`。

四个源码文件和两个测试文件逐文件行数持平或减少，合计减少 17 行。限定文件的 `git diff --check` 通过。
