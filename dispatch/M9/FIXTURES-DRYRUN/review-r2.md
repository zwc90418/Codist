**R1-P2、R1-P3 均已关闭，10 条预存红未见残留。** 二轮另发现 1 条回执归档问题，不影响测试结论。

**P0: 0, P1: 0, P2: 0, P3: 1**

- **R1-P2 已关闭。** 5 份回执均记录了展开的 `COMMAND`、`EXIT_CODE: 0` 和分开的 `STDOUT` / `STDERR`，参数与 `dispatch/M9/FIXTURES-DRYRUN/ruling-1.md:29` 起列出的最终命令一致。C-01～C-03 分别为 `47 / 4.341s`、`25 / 39.364s`、`22 / 30.307s`，均为 `OK`；C-04 的 13 项均为 `exit=0`，标准输出以 `ALL GREEN` 结束；C-05 记录 `Ran 3750 tests in 1479.574s`、`OK (skipped=3)`。
- **R1-P3 已关闭。** `tests/test_plan_segments.py:81` 的工作树文件为 12,351 字节，255 个 LF、0 个 CR。移除新增的 8 行后与 `HEAD` **逐字节相同**；其中 5 条登记均与目标注释精确匹配。
- **其余 6 份文件符合授权。** 3 处干跑夹具各只改 1 行时间，均与相应确认时刻相等；2 份 BOM 文件均逐字节等于 `HEAD` 去掉开头 `EF BB BF`；`tests/test_ledger_query.py:247`、`tests/test_ledger_query.py:618` 均在安装文件访问补丁前取模块引用，断言未变。除已知的 `ledger/current.jsonl:474` 外，未见其他已跟踪文件差异。
- **新增 P3｜回执写入机器路径。** `dispatch/M9/FIXTURES-DRYRUN/run/01-c01.out:1` 等 5 份回执的命令行均含用户目录下的解释器绝对路径；`dispatch/M9/FIXTURES-DRYRUN/run/05-c05-full-suite.out:40` 的原始输出也含本机临时路径。根因是将机器专属路径随原始证据直接落入仓库，不符合 `AGENTS.md:108`。建议保留未经改写的原件于仓库外，仓内归档原件哈希及明确标为路径脱敏的副本，保留完整参数、退出码和结果，不把脱敏件冒充原件。

本轮仅做只读核验，未修改文件，未运行测试或门禁。