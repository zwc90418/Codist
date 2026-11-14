```text
P0: 0
P1: 1
P2: 3
P3: 0
verdict: fail
```

- **P1 — [review_channel.py:676](/F:/codist/src/codist/review_channel.py:676)：失败记录写入可越界覆盖文件。** 固定名称的 `.tmp` 使用 `write_text`，会跟随已有符号链接或截断硬链接目标；父目录也未拒绝 junction。全失败路径在 `review.py` 的报告写入防护之前执行，可因此覆盖制品或真实账本，违反 T02 写入边界与 R20。**最小修法：**验证并绑定 reviews 目录，以独占方式创建临时文件，拒绝链接及目录替换后再发布。

- **P2 — [review_channel.py:648](/F:/codist/src/codist/review_channel.py:648)：缺失时钟会写出自身无法读取的失败记录。** `_clock` 在文件缺失时返回 `("", None, None)`，这里仅检查 `clock_problem`，首次全失败因此落下 `at=""`。之后 `probe/backoff` 都会拒绝该记录，补上时钟也无法恢复；扫描还会阻断同根下其他制品。违反第 4 问的 fail-closed 要求及 AC-28 的可重试合同。**最小修法：**探针前验证注入时钟，缺失时返回登记码且不写记录；补缺失、损坏时钟的回归断言。

- **P2 — [review_channel.py:496](/F:/codist/src/codist/review_channel.py:496)：失败记录文件名未包含完整幂等键。** `a/drawing.md` 与 `b/drawing.md` 内容相同、配置相同时生成同一个文件名，但匹配逻辑又按完整 `artifact` 区分。后者会覆盖前者，交替调用可反复重置 `attempt=1`、绕过冷却。违反 `(config, artifact, artifact_hash)` 幂等合同及 AC-28/c2。**最小修法：**用完整三元组的规范化摘要生成记录标识，并补同名同内容、不同路径的隔离测试。

- **P2 — [review_channel.py:557](/F:/codist/src/codist/review_channel.py:557)：记录中的退避秒数可绕过固定三段间隔。** 校验仅要求三段非负整数，`[0,0,0]` 会通过；`_next_due` 随后直接使用这些值，使刚失败的记录立即进入 `due`，而返回摘要仍显示 `[900,3600,10800]`。违反 REQ-19、§11.3 与 AC-28 的 15m/1h/3h 合同。**最小修法：**严格校验记录值等于 `RETRY_AFTER`，偏离时拒绝，并覆盖零值及其他错误间隔。