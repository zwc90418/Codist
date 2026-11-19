## P1-1 `prd register --now` 仍可能放行已过期的评审豁免

注册入口从 `--now` 派生本地日期交给契约债检查，但评审门另取 PRD 的 `confirmation.at` 判断豁免。只读探针固定签署于 `15:59Z`、豁免到期于 `16:00Z`、注册于 `16:30Z`。同一条豁免用评审门实际收到的时刻判为有效，用注册时刻判为过期。签署和注册即使在同一个本地日也会出现这个差异。[注册入口](F:/codist/src/codist/prd.py:799) · [评审门取时](F:/codist/src/codist/prd.py:439) · [豁免到期判据](F:/codist/src/codist/review_debt.py:1399)

**最小改法**：注册入口保留一次取得的完整时刻，从它派生 `today`，并将同一时刻传到评审门。补一例“签署时有效、注册时已过期”的 `@2` 注册拒绝测试。

## P2-1 图纸公共校验接口仍接受冲突的 `now` 和 `today`

`drawing.check_file` 已修好。只传 `today` 可用，只传 `now` 会派生本地日期，两者冲突会在读文件前抛出 `ValueError("today 与 now 的本地日历日不一致")`。但直接调用 `drawing.validate_machine` 或已导出的 `drawing_checks.run_checks` 可绕过这道检查。用真实图纸做只读探针，传入同一瞬时及其本地日期的前一天，RUN-DEBT 检查收到了前一天，影响面门收到了原时刻。[文件边界](F:/codist/src/codist/drawing.py:899) · [机器块边界](F:/codist/src/codist/drawing.py:674) · [两个消费点](F:/codist/src/codist/drawing_checks.py:148)

**最小改法**：复用同一处日期派生与冲突校验，覆盖直接调用的公共入口。补一例直接调用机器块校验的冲突测试。`closure.check/confirm` 只收 `now`，`prd.check_file` 和 `portability.check` 只收 `today`，这几个签名没有同类双参数问题。

**其余核验**

- **本地日历日**：本轮八个子命令均做了同机三路探针。`Z`、`+08:00` 和冻结的默认时钟传给各入口消费者的值一致，默认读钟一次，显式读钟零次。六个涉及按日判定的入口都先转本地时区再取日。`impact status/check` 保留完整时刻，`expires_at <= now` 即到期。八处帮助的“本地日历日”与按日判定一致，`docs/` 中未发现要求按 UTC 日或输入字面日期裁决的说明。[时刻归一化](F:/codist/src/codist/arch_impact.py:83) · [授权到期比较](F:/codist/src/codist/arch_impact.py:1027)
- **架构归层**：上轮 P1-1 的内存层图论证成立。只把 `clock` 归入 `io` 时，`closure → clock` 仍报越层。再给 `service.depends_on` 补 `io` 后，该边 finding 消失，符合 §3。七个直接导入方均属于 `cli`、`service` 或 `io`，没有 `domain` 模块直接导入 `clock`。当前注册版仍是 rev20。[允许方向](F:/codist/arch/ARCH-0001.md:342) · [closure 取钟点](F:/codist/src/codist/closure.py:1171)
- **回归与棘轮**：实际 diff 是 **45 个测试文件、10 个源码文件**，另有一份时钟清单。逐项比较测试断言，未发现放宽。十个源码文件行数均持平或减少。实跑 `arch check` 仍为 9 条阻断、6 条警告，输出哈希与 r2 报告一致。阻断为 7 条 `clock` 导入未归层、1 条 `clock` 未映射、1 条 PRD pin。空清单在 rev20、21、100 均实测返回 `[]`。[回归断言](F:/codist/tests/test_arch_clock_shape.py:247) · [r2 基线](F:/codist/dispatch/C8-C/report-r2.md:37)

REVIEW: blocked