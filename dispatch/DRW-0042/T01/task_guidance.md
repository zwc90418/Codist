# DRW-0042/T01 第二轮要点（评审后修复，单任务）

## 本班职责

第一轮的六条修复已经完成：C-01 红证 + C-02/C-03/C-04 绿证都在盘上，独立评审结论是 `pass-with-notes`。
现在只剩 3 条要收：2 条 P2（F-01、F-02）和 1 条 P3（F-03）。**只修这 3 条，不要重做已经通过的六条判据**。

上一轮为什么停：worker 沙箱里起不来第二个 codex（无网络、`CODEX_HOME` 在被拒的目录），评审只能由督导代跑。
所以本轮请务必**自己跑评审**，评审通道已经调好；评审记录落盘后再写报告。

## 具体要做的事

1. **F-01（`src/codist/supervisor.py:271`）**：现在只要 `active_block_id` 非空，就跳过轮键比较，直接把盘上包当成
   本次已投递。同一任务解除阻塞后再次以同一阻塞码停机时，盘上还是上一轮的包，调用方却拿到成功的 `wake_path`。
   修法：无论 `active_block_id` 是否为空，都必须要求盘上包的 `trigger`、`reason`、`round_keys` 与本决定要发的包
   完全一致才算已投递；不一致时按「写新包、槽位冲突」的既有路径走。
2. **F-02（`src/codist/supervisor.py:242`）**：pending 里的 `wake_packet` 可能含可被 JSON 读入、但不能编码成
   规范 UTF-8 的字符串（转义未配对代理码位），`canonical_bytes` 会抛裸编码异常。修法：比较前先做可编码性检查，
   不可编码时按统一的 journal conflict 错误 拒绝，不许让编码异常逃出。
3. **F-03（`tests/test_supervisor_p2_042.py:133`）**：错码回归现在「缓存键不同」，删掉包体核码也照样通过。
   改成保留同一外层键，分别只改包体 `target`、只改包体 `blocked_code`，两条各自断言被拒。
4. **先红后绿**：为 F-01、F-02 各补一个能复现现状缺陷的用例，先跑出失败并落红证（新文件名，例如
   `run/R02-C-01.out`，不要覆盖上一轮的 `C-01.out`）；再改实现转绿，落 `run/R02-C-02.out`；最后跑
   `tests.test_supervisor_amend_budget`、`tests.test_supervisor_authority`、`tests.test_supervisor_converge`、
   `tests.test_supervisor_loop` 四条回归跑道，落 `run/R02-C-04.out`。
5. **评审**：按 worker 提示里的 `review run` 命令跑本轮评审（本轮 dispatch id、self-review-round 1），
   评审记录按工具约定落盘，`codist.review check` 要 `records=ok`；P0、P1、P2 全清后才写 `report.md`。

## 硬约束

- `supervisor.py` 现在 400 行、`supervisor_converge.py` 400 行、`supervisor_authority.py` 399 行：先腾再增，
  不许为腾行删判据，行数不许超过 400。
- 只修上面 3 条；已经通过的六条判据与四份既有回归文件一行不动。
- `supervisor_wake.py`（保护路径）、judge、adhoc、lease 一行不动。
- 不放宽四禁区、冻结字段与预算拦截；不加任何「无效授权也放行」的例外。
- 红证在首次改实现之前采集，mtime 早于实现文件，原样保留；上一轮的 `C-01.out` 至 `C-04.out` 不要动。
- 评审必须带当前时刻的时区时间戳（`review run` 的 `--at` 参数），缺了会写成 unspecified 而被验收拒绝。
- 报告只能在评审落盘后写；不执行任何 Git 写操作；不改账本、图纸与队列。
- 同一份发现最多两轮；仍过不去就停下并在报告里写清卡在哪条判据，不要自行豁免或改判。

## 只读引用

- src/codist/supervisor.py
- src/codist/supervisor_converge.py
- src/codist/supervisor_authority.py
- tests/test_supervisor_p2_042.py
- tests/test_supervisor_loop.py
- reviews/D-7c4699f8cbf44d11bc34b42a892a1497.json
- dispatch/DRW-0042/T01/code-bundle.json
- dispatch/DRW-0042/T01/run/C-01.out
