STATUS: done

## P1-1 层图证据

`closure` 归 `service`。ARCH §3 明文允许 `service → domain / io`。r1 的复现和本轮实跑均使用 rev20 的机器块，它只声明 `service.depends_on = ["domain"]`。对同一份源码调用 `arch_layers.check_imports`，过滤 `closure → clock`，得到以下结果。

| 探针层图 | `clock` 归层 | `service.depends_on` | 该边 finding |
|---|---|---|---|
| 工作区 rev20 | 未归层 | `["domain"]` | `E_ARCH_LAYER_IMPORT_INPUT` |
| rev20 内存副本补归层 | `io` | `["domain"]` | `E_ARCH_LAYER_IMPORT`，复现 r1 |
| 内存应用 rev21 两项层图变更 | `io` | `["domain", "io"]` | `[]` |

探针用 `arch_schema.parse` 读取 `arch/ARCH-0001.md` 并断言 `revision == 20`，再用 `deepcopy` 分别补 `clock` 的 `ledger/io/existing` 映射和 rev21 的 `service → io` 许可。rev21 以这份层图注册后，该边合法。`closure` 顶层导入 `clock`，唯一取钟调用在 `main`。新 Python 进程中将 `clock.utc_now`、`now_ms` 和 `now_epoch` 替换为抛错函数，首次导入 `closure` 成功。

## P1-2 本地日历日

- `drawing check` 和 `closure check/confirm` 从同一个注入时刻经 `astimezone().date()` 得到整轮日期，用于 RUN-DEBT 和 manual AC。`drawing audit/amend` 已在入口按同一口径取日。
- `prd check/register` 和 `portability check` 也接受 `--now`，契约债与豁免使用该时刻或默认时钟对应的本地日期。
- `impact status/check` 统一传入本地时区 ISO 时刻。授权的 `expires_at` 仍按带时区时刻比较，保留日内到期精度。所有八个 `--now` 子命令的帮助均注明本地日历日。

## P2-1 图纸调用边界

`drawing.check_file` 接受 `now` 单传、`today` 单传或一致的两项。给定 `now` 时从它派生唯一 `today`。若两项冲突，在读取图纸前抛出 `ValueError("today 与 now 的本地日历日不一致")`。

## 验证

在 Python 3.12.9 下运行，设置 `$env:PYTHONPATH='.;src'` 和 `$env:PYTHONIOENCODING='utf-8'`，`$py` 指向该解释器。

```powershell
& $py -B -m unittest tests.test_run_debt tests.test_arch_unblock
& $py -B -m unittest tests.test_arch_clock_shape tests.test_arch_unblock tests.test_contract_checklist tests.test_manual_milestone tests.test_run_debt tests.test_machine_run_assert tests.test_portability tests.test_prd_contract_baseline tests.test_prd_register_baseline tests.test_prd_checks tests.test_prd_register tests.test_prd_registration tests.prd.check_file.negative.probe tests.test_impact_matrix tests.test_review_closure tests.test_drawing_audit tests.test_arch_impact_gate
& $py -B -m codist.arch check arch/ARCH-0001.md --json
```

- 首条 53 项通过。第二条运行 386 项，384 项通过、2 项跳过。RUN-DEBT 用 `Z`、`+08:00` 和冻结的默认时钟验证同一到期结论。收口单独断言三种形式交给 `_collect` 的日期一致。测试按机器本地时区计算预期，默认取钟一次，显式时刻零次。
- 另用 `& $py -B -` 对 `prd check/register`、`portability check` 和 `impact status/check` 的 CLI 消费边界做探针。三种时钟形式传给每个消费者的本地日期或时刻完全相同，八个帮助页检查通过。
- `arch check` 改前改后均退出 `2`，9 条阻断和 6 条警告逐项一致，`E_ARCH_CLOCK_READ` 均为 0。阻断是 1 条 PRD pin、1 条 `clock` 未映射、7 条 `clock` 未归层。JSON 输出 SHA-256 均为 `28cf8c50c520bd4d7d3095695f71ab294022bc49a5fbfb897b76c0f887dd3ec7`。
- 本轮六个源码文件共减少 3 行，两个测试文件共减少 10 行。每个文件的行数均持平或减少。
