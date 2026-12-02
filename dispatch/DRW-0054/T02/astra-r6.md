**accept** — r5 唯一剩余的 P2 已闭合；指定回归项未见退化。

1. **pass｜守卫闭合。** `src/codist/channel_adapter.py:59` 登记原对象和固定字符串快照；`src/codist/channel_adapter.py:267` 先验对象身份、再验两个字段均为内置 `str`，最后比较值。五条同时成立时，没有不同于签发值的反例；同内容的新 `str` 仍是原值。拒绝直接返回 `E_FIELD_OUT_OF_RANGE`，早于 `src/codist/channel_adapter.py:302` 创建执行目录和 `src/codist/channel_adapter.py:312` 调用 runner。三条新增用例共用 `tests/test_channel_adapter.py:206` 的错误码、零 `mkdtemp`、零 runner 断言。
2. **pass｜无回归。** 活动表保留强引用，正常退出、异常及提前关闭均经 `finally` 撤表（`src/codist/channel_adapter.py:59`、`src/codist/channel_adapter.py:61`）。`_invoke_transport` 的真实探测经 adapter 进入 `execute`，`channel_probe` 默认分支只返状态、不创建目录，`review_once` 的实际执行仍调 `execute`（`src/codist/review_channel.py:210`、`src/codist/channel_adapter.py:253`、`src/codist/channel_probe.py:124`、`src/codist/review_channel.py:706`）。两固定前缀、仓内父路径拒绝、父层级选择及 `xb` 补日志均保留（`src/codist/channel_adapter.py:28`、`:289`、`:292`、`:293`、`:318`）；内存／文件限界对照与 C-06 真 `def` 仍在（`tests/test_channel_adapter.py:225`、`tests/test_m10_dispatch_wiring.py:1191`）。

行数经 `rg` 与 PowerShell 独立复算：adapter **475/475**，adapter 测试 **841**，与 r6 回执一致，不是 474／833。90 项通过取自 `dispatch/DRW-0054/T02/report-r6.md:42`；本次只读，未重跑测试、未改文件。

**P0/P1/P2 全清零。**