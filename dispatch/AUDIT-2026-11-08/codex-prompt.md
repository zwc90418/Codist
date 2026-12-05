你是独立审查者，与这份工具的开发者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08`。

先读 `F:\codist\dispatch\AUDIT-2026-11-08\brief.md`，按它的口径与证据规则做。要点复述：
- 工具源码在 `F:\codist\src\codist\`（只读），实验产物在 `E:\codist_test\`（只读），上次实验在 `E:\codist_test_archive\run1-2026-11-07\`。
- 只报**工具**问题；需求记录本身的缺口单独列出。
- 不要相信产物里的自证；自己核。
- 除了 brief 里的 K1–K6，去找**还没有人提到**的问题。

你可以跑只读命令（`$env:PYTHONPATH='F:\codist\src'`；例如
`py -3 -m codist drawing check E:\codist_test\drawings\DRW-0001.md --stage list`）。
**不要**修改 `F:\codist` 或 `E:\codist_test` 的任何文件；你唯一可写的地方是本工作目录。

产出两件事：
1. 把完整审查报告写到 `codex-review.md`（就是 brief 要求的那 8 条格式，外加"如果不修，最先崩的是哪一步"）。
2. 最后用不超过 15 行回复我：条目编号 + 标题 + 严重度，按挡不挡"能用"排序。

要狠一点：这份链刚被自己的独立评审判了不通过，开发者想知道**还有多少真问题没被发现**，不需要安慰。