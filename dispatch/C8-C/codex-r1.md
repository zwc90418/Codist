## P1-1 `closure → clock` 归层后仍会越层

7 条 `E_ARCH_LAYER_IMPORT_INPUT` 中，本次新增 4 条。`drawing`、`impact`、`portability` 都是 `cli`，但 `closure` 登记为 `service`，只允许依赖 `domain`。我在内存里把 `clock` 映射为 `io` 后重跑 `arch_layers.check_imports`，7 条中只剩 `closure → clock`，错误变为 `E_ARCH_LAYER_IMPORT`。把读钟放在 `closure.main` 里仍会形成这条模块依赖。`prd` 登记为 `cli`，其导入早于本次改动。[ARCH 层规则](F:/codist/arch/ARCH-0001.md:1047) · [closure 归属](F:/codist/arch/ARCH-0001.md:1252) · [新增导入](F:/codist/src/codist/closure.py:26)

**最小改法**：把 `closure` 的默认取时放进登记为 `cli` 的入口适配器，再向 `check`、`confirm` 传入必填 `now`。保留 `python -m codist.closure` 的调用方式，并用上述归层检查验收。

## P1-2 同一瞬间换一种 `--now` 写法，到期结论就会翻转

我在 UTC+08 主机上固定同一瞬间，捕获了 `drawing check` 实际传给 `check_file` 的日期。默认路径取钟一次，得到 **11 月 20 日**。显式传 `2026-11-20T00:30:00+08:00` 也是 **11 月 20 日**，传等价的 `2026-11-19T16:30:00Z` 却得到 **11 月 19 日**。因此 `due=2026-11-19` 的 RUN-DEBT 在前两种调用中已过期，在第三种仍有效。`closure check/confirm` 对 manual AC 有同样的问题。回执写明了显式路径取字符串里的日历日，但 CLI 帮助只承诺接受带时区的判定时刻。[drawing 入口](F:/codist/src/codist/drawing.py:2031) · [closure 判定](F:/codist/src/codist/closure.py:1008) · [到期边界](F:/codist/src/codist/run_debt.py:254) · [回执](F:/codist/dispatch/C8-C/report.md:16)

**最小改法**：沿用原有本地日历日语义，把默认和显式时刻都转换到本地时区后再取 `.date()`。保留入口只取一次的行为，这样即使一轮跨过午夜，也共用入口日期。用上面的 `Z`、`+08:00` 和默认路径断言相同的到期结果，并在帮助里写清日期口径。

## P2-1 图纸公开接口允许一次判定传入两个互相矛盾的日期

`drawing.check_file` 同时接受 `now` 和独立必填的 `today`，并将两者原样下传。Python 调用方可以令影响面授权按 11 月 20 日判定，同时令 RUN-DEBT 按 11 月 19 日放行。即使修正 CLI 的时区转换，这条调用路径仍然成立。[公开签名](F:/codist/src/codist/drawing.py:893) · [参数下传](F:/codist/src/codist/drawing.py:930)

**最小改法**：当调用方提供 `now` 时，从它派生唯一的判定日期。若需保留只传 `today` 的调用方式，就在公共边界拒绝两者不一致的输入，并补一个冲突用例。

**其余核对**

- 实际 diff 共 56 个文件，其中 `tests/` 下 45 个。逐文件比较后，41 个只补日期或时刻参数，3 个调整时钟夹具，1 个把仓库时钟债断言从 8 条改为 0 条。`test_prd_register*`、`test_drawing_audit`、`test_m5b_checks` 的原判据保留。RUN-DEBT 仍断言到期当天有效、次日过期，时钟扫描也保留了独立的过期例外反例。[RUN-DEBT 测试](F:/codist/tests/test_run_debt.py:162) · [时钟例外测试](F:/codist/tests/test_arch_clock_shape.py:221)
- 实跑 `arch check` 得到 9 条 error、6 条 warning。10 个改动的生产文件行数均持平或减少。空清单在 rev20、rev21、rev100 下均返回 `[]`，封印检查通过。
- 在 `docs/` 和仓内调用方中未找到需要同步的旧签名示例。其他主项目的 Python 消费者无法从本仓确认。迁移说明应点明 `prd.check_file`、`prd.register_file` 现在要求 `today: date`，以及 `closure.check/confirm` 的 `now` 改为必填关键字参数。

REVIEW: blocked