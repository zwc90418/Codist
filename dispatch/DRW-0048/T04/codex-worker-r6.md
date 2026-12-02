适配器套件恢复 **11/11**。两个测试夹具中的三个假 runner 只补了 `env=None`，原断言、重试行为和生产代码均未改动。

- 预检套件 **26/26**、worker 入口套件 **27/27**；图纸检查 `pass`。
- 实仓预检仅 `write-set-margin` 仍红：三个生产文件的行数超限与 run5 一致。
- 六条命令的输出已存入 `run/r6-*.out`，草稿回执已覆盖写入 `dispatch/DRW-0048/T04/draft.md:1`。未写 `report.md`，未建 Goal。