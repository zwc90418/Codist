**复评通过。** `carbon-r1` 的 P1 可以关闭。只追加 B 的 `started` 事件，生产选择器在两个时点返回完全相同的四元组。B 第 3 轮使用这份绑定时，提交侧连续性检查也通过。

| 判据 | 结论与证据 |
|---|---|
| P1-1 时点无关 | 通过。按 A、B、C 顺序请求，A 有两轮报告，C 有一轮。B 启动前后均返回 `("reviews/A-r2.json", "9d25a4c8ca69e4ab352de3ab54207c475061bcb79f877e0f9e4121086ad84244", "A", 2)`，摘要与 A 第 2 轮报告的原始字节相符。[选择入口:155](F:/codist/src/codist/cross_dispatch_prior.py:155) |
| P1-2 候选限已启动 | 通过。在 A 与 B 的请求之间加入未启动的 U，并为 U 放入有效的正式报告及候选副本，B 仍选 A 第 2 轮。[启动历史筛选:17](F:/codist/src/codist/cross_dispatch_prior.py:17) · [报告归属过滤:35](F:/codist/src/codist/cross_dispatch_prior.py:35) |
| P1-3 不越界 | 通过。C 晚于 B 请求，已有启动记录和正式报告。B 在两个时点都排除了 C，显式指定 C 也被拒绝。筛选条件要求候选请求序号严格小于 B 的请求序号。[严格上界:61](F:/codist/src/codist/cross_dispatch_prior.py:61) · [截点取值:157](F:/codist/src/codist/cross_dispatch_prior.py:157) |
| R1 · c1 | 通过。选择器绑定 A 第 2 轮，B 第 3 轮引用它后，`verify_prior_continuity` 返回空问题列表。选择和校验前后逐字节比较，全部内存报告及候选副本一致。[绑定返回:168](F:/codist/src/codist/cross_dispatch_prior.py:168) · [提交侧复核:190](F:/codist/src/codist/cross_dispatch_prior.py:190) |
| R1 · c2 | 通过。显式指定 A 第 1 轮，得到 `E_FIELD_OUT_OF_RANGE`，消息为 `latest report is reviews/A-r2.json`。[显式路径检查:158](F:/codist/src/codist/cross_dispatch_prior.py:158) |
| R1 · c3 | 通过。A 第 3 轮引用自身第 1 轮，以及 B 第 2 轮跨过 A 第 2 轮引用 A 第 1 轮，两例均得到 `E_REVIEW_RECORD_STALE`。[同派发相邻轮检查:81](F:/codist/src/codist/cross_dispatch_prior.py:81) · [跨派发最近前报检查:87](F:/codist/src/codist/cross_dispatch_prior.py:87) |
| R2 文件边界 | 通过。新模块实数 **197 行**，上限 400 行。对 `dispatch.py`、`submit.py` 和 14 个 `review*.py` 的当前原始字节重算 SHA-256，与施工前、后两份清单逐文件比较，**16/16 一致**。[模块末行:197](F:/codist/src/codist/cross_dispatch_prior.py:197) · [施工前清单:1095](F:/codist/dispatch/DRW-0058/T03/console-r2.log:1095) · [施工后清单:1406](F:/codist/dispatch/DRW-0058/T03/console-r2.log:1406) |
| R3 新增断言 | 通过。用例从前后两次结果各取四个字段，与 `(expected, expected)` 比较。`expected` 的摘要由 A 的报告字节计算，因此两次即使选中同一份错误报告也会失败。[四字段与期望值:147](F:/codist/tests/test_m10_cross_dispatch.py:147) · [相等断言:149](F:/codist/tests/test_m10_cross_dispatch.py:149) |

磁盘版 `unittest` 本次**未实跑**。上述行为结论来自纯内存调用生产选择器和提交侧连续性检查函数。P0、P1 均为 0。

VERDICT: pass