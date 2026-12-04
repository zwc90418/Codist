pass

上轮 P1 关闭（四种时点均 stale）；`applies` 改动未引入误杀或新放行；E1/E2/E4 与 code 段回归成立；预算与禁写集无问题。

**本轮清单：P0 = 0，P1 = 0，P2 = 0。** 注册端已知 P0 仍归 `toolfix-b9`。

K1、K2、E2、E4 已通过正式注册门做纯内存重放。E1 和 code 段核对了测试断言及已有运行日志。本次未跑整包，未写文件、Git 或账本。

| 判据 | 结果 | 核验依据 |
|---|---|---|
| K1 | ✓ | 仅有 10:00 生效事件、缺宿主绑定时，省略 `now`、`"bad"`、无时区 12:00、带 `+08:00` 的 12:00 均只返回 `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`。F1–F4 均在进程内替换生产函数 `resolve_document_policy`，四份日志各自记录目标用例因 `pass != fail` 失败，执行错误为 0。日志 F4 使用 2030 时点，本次另测了题定的同日 12:00。[生产判定](F:/codist/src/codist/review_inputs.py:121) · [变异脚本](F:/codist/run/t03-r5/mutations.py:16) · [四项结果](F:/codist/run/t03-r5/c4.out) |
| K2 | ✓ | 无生效事件时，四种时点均 `applies=False`，缺 `receipt_hash` 的历史收据均通过。12:00 对象遇 13:00 生效点时，正确调用方绑定通过，错误绑定仍 stale。生效后缺绑定也 stale。`doc_review_effective@1` 沿用四类文档统一生效的设计，`code` 不适用；宿主绑定仍逐对象匹配，PRD 绑定不能用于 ARCH。[策略范围与时点](F:/codist/src/codist/review_inputs.py:23) · [宿主绑定匹配](F:/codist/src/codist/review_inputs.py:71) |
| K3 | ✓ | E1 的自动发现与两条显式路径均报 stale 于 `/input/doc_receipt/exits/0`，各调用 loader 一次、读取前版原文零次。E2 历史收据通过；E4 在 13:30 绑定齐备后，14:00 对象通过且 findings 为空。code 统一入口仍逐项比较三个摘要，并断言 `len(adapter.calls) == 1`。[E1 断言](F:/codist/tests/test_doc_review_run.py:477) · [E1/E2/E4 日志](F:/codist/run/t03-r5/regression-positive.out) · [code 断言](F:/codist/tests/test_review_channel.py:735) |
| K4 | ✓ | 未发现吞掉 stale 的新增异常处理。3b/3c、唯一 `SealedBytes` 构造点、唯一快照 `.raw` 读取点、`attempt_count`、pins 顺序及字节冻结断言均保留。实测行数为 `review_checks` 1804/1817、`review.py` 2089/2105、`review_inputs` 377/400、`doc_review` 386/400。`git diff --check` 返回 0，禁写集状态输出为空，证据清单哈希全部匹配。[封存与次数校验](F:/codist/src/codist/doc_receipt_binding.py:374) · [快照读取与冻结](F:/codist/src/codist/review_checks.py:789) · [禁写集记录](F:/codist/run/t03-r5/c9.out) |