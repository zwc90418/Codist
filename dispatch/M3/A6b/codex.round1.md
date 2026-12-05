P0=1 / P1=0 / P2=0

[P0] `ledger/current.jsonl:153-158`、`drawings/DRW-0001.md:120`、`drawings/DRW-0002.md:436`、`drawings/DRW-0003.md:64`、`drawings/REGISTRY.json:1`、`drawings/DRW-0001.rev28.json:1` 等：当前工作区已出现三图注册产物及 seq153–158 的 `operator.override`/`drawing.validated` 写入；另有 `dispatch/DRW-0001/T03/receipt.md:39`、`tests/fixtures/close-cycle/ledger/HEAD.json:1` 和其 `current.jsonl:2-5` 被改写。与只读要求及报告 `dispatch/M3/A6b/report.md:8,65` 的“未写 drawings/ledger”声明冲突，也超出允许落盘范围 → 丢弃这些评审期间产生的写入，恢复评审开始时的干净快照后再重做注册验证；评审者不回滚。

候选本身的 `@6`/ARCH pin、入口 ref、T03/expected、结构 diff 和 dry-run 未发现另一个未处置 P1/P2。

阻断项：上述 P0；当前工作区不能作为 A6b 注册评审的可信证据。